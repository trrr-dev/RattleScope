import json
import unittest
from copy import deepcopy

from rattlescope.antt import load_report, parse_report
from rattlescope.compare import METRICS, compare_reports, selected_steps, summarize

from test_antt import REAL, SYNTHETIC


class RealComparisonTests(unittest.TestCase):
    def test_variant_deltas_and_ranking_for_all_metrics(self):
        base = load_report(REAL / "archivo-base.json")
        candidate = load_report(REAL / "archivo-variante.json")
        for metric, delta, increases in (
            ("kernel", 593, [("same4kE", 396), ("same2kE", 183), ("addE", 14)]),
            ("elaboration", 83, [("addE", 83)]),
            ("generated", 0, []),
        ):
            with self.subTest(metric=metric):
                result = compare_reports(base, candidate, metric)
                self.assertEqual(result.incompatibilities, ())
                self.assertEqual(result.total.delta, delta)
                self.assertEqual(
                    [(row.identity[1], row.delta) for row in result.entries if row.classification == "increased"],
                    increases,
                )
                self.assertEqual(summarize(result.entries)["compared"], 11)

    def test_repetition_steps_and_internal_memory_match_but_times_do_not(self):
        base = load_report(REAL / "archivo-base.json")
        candidate = load_report(REAL / "archivo-repeticion.json")
        for metric in METRICS:
            with self.subTest(metric=metric):
                result = compare_reports(base, candidate, metric)
                self.assertEqual(result.total.delta, 0)
                for entry in result.entries:
                    self.assertEqual((entry.classification, entry.delta), ("unchanged", 0))
                    self.assertEqual(entry.base[0].steps, entry.candidate[0].steps)
                    self.assertEqual(entry.base[0].memory, entry.candidate[0].memory)
        self.assertEqual(base.counters.value.memory, candidate.counters.value.memory)
        self.assertNotEqual(base.counters.value.time, candidate.counters.value.time)

    def test_warm_cache_is_not_a_saving(self):
        result = compare_reports(
            load_report(REAL / "proyecto-cache-vacia.json"), load_report(REAL / "proyecto-cache-poblada.json")
        )
        self.assertEqual(result.incompatibilities, ())
        self.assertIsNone(result.total)
        self.assertEqual(summarize(result.entries)["cached"], 3)
        for entry in result.entries:
            self.assertEqual(entry.candidate[0].provenance, "reused")
            self.assertEqual((entry.classification, entry.delta), ("not-comparable", None))

    def test_step_limit_blocks_all_costs_for_failed_rows_and_totals(self):
        base = load_report(REAL / "archivo-base.json")
        candidate = load_report(REAL / "archivo-limite.json")
        for metric in METRICS:
            with self.subTest(metric=metric):
                result = compare_reports(base, candidate, metric)
                self.assertIsNone(result.total.delta)
                for entry in result.entries[:4]:
                    self.assertEqual((entry.classification, entry.delta), ("new-step-limit", None))
                    self.assertIsNone(entry.delta_percent)
                    self.assertEqual(entry.candidate[0].steps.value.largest_task.value.kernel.value, 1000)
                for entry in result.entries[4:]:
                    self.assertEqual((entry.classification, entry.delta), ("unchanged", 0))
                same4ke = result.entries[3]
                self.assertEqual(same4ke.identity[1], "same4kE")
                self.assertEqual(same4ke.candidate[0].steps.value.elaboration.value, 218)


class SyntheticComparisonTests(unittest.TestCase):
    def setUp(self):
        self.base = json.loads((SYNTHETIC / "synthetic_compare_base.json").read_bytes())
        self.candidate = json.loads((SYNTHETIC / "synthetic_compare_candidate.json").read_bytes())

    def compare(self):
        return compare_reports(parse_report(self.base), parse_report(self.candidate))

    def test_producer_and_file_identity_are_required(self):
        for field in ("version", "kernel_build"):
            for value in ("synthetic-other", None):
                with self.subTest(field=field, value=value):
                    self.candidate["antt"] = {**self.base["antt"], field: value}
                    result = self.compare()
                    self.assertTrue(result.incompatibilities)
                    self.assertEqual(result.entries, ())
                    self.assertIsNone(result.total)
        self.candidate["antt"] = self.base["antt"].copy()
        self.candidate["module"] = "synthetic.other"
        self.assertIn("módulo principal distinto", self.compare().incompatibilities)

    def test_zero_null_missing_and_identity_across_file_moves(self):
        result = self.compare()
        rows = {entry.identity[1]: entry for entry in result.entries}
        self.assertEqual(result.incompatibilities, ())
        self.assertEqual((rows["zero"].classification, rows["zero"].delta), ("increased", 4))
        self.assertIsNone(rows["zero"].delta_percent)
        for name, state in (("null", "null"), ("missing", "missing")):
            with self.subTest(name=name):
                row = rows[name]
                self.assertEqual(selected_steps(row.candidate[0].steps, "kernel").state, state)
                self.assertIsNone(row.delta)
                self.assertEqual(row.classification, "not-comparable")
        self.assertEqual((rows["new"].classification, rows["new"].delta), ("added", None))
        self.assertEqual((rows["old"].classification, rows["old"].delta), ("removed", None))

    def test_same_step_budget_is_required_for_limit_regression(self):
        self.candidate["verdict"] = "step-limit"
        row = self.candidate["declarations"][3]
        row.update(
            status="rejected", kernel_checked=False, steps={"kernel": 100},
            errors=[{"kind": "ResourceLimit", "limit": "steps"}],
        )
        for budget, expected in ((100, "limit-regression"), (120, "new-step-limit"), (None, "new-step-limit")):
            with self.subTest(budget=budget):
                self.candidate["trust"]["limits"]["steps"] = budget
                entry = self.compare().entries[0]
                self.assertEqual(entry.identity[1], "budget")
                self.assertEqual((entry.classification, entry.delta), (expected, None))
        self.base["declarations"][3].update(row)
        self.base["verdict"] = "step-limit"
        self.assertEqual(self.compare().entries[0].classification, "step-limit")

    def test_differing_known_budget_blocks_deltas_even_when_accepted(self):
        self.candidate["trust"]["limits"]["steps"] = 120
        result = self.compare()
        self.assertIsNone(result.total.delta)
        self.assertTrue(all(entry.delta is None for entry in result.entries))

    def test_partial_report_does_not_rank_changes_in_otherwise_admitted_rows(self):
        self.candidate["verdict"] = "step-limit"
        result = self.compare()
        rows = {entry.identity[1]: entry for entry in result.entries}
        self.assertIsNone(result.total.delta)
        self.assertIsNone(rows["zero"].delta)
        self.assertEqual(rows["budget"].delta, 0)
        self.assertEqual(rows["old"].classification, "not-comparable")

    def test_duplicate_identity_is_not_paired_arbitrarily(self):
        self.candidate["declarations"].append(deepcopy(self.candidate["declarations"][0]))
        result = self.compare()
        ambiguous = next(entry for entry in result.entries if entry.identity[1] == "zero")
        self.assertEqual((ambiguous.classification, ambiguous.delta), ("not-comparable", None))
        self.assertEqual(len(ambiguous.candidate), 2)
        self.assertIsNone(result.total.delta)

    def test_unknown_diagnostic_or_verdict_does_not_invent_deltas(self):
        self.candidate["declarations"][3]["errors"] = [{"kind": "SyntheticFutureError"}]
        result = self.compare()
        self.assertEqual(result.entries[0].identity[1], "budget")
        self.assertEqual((result.entries[0].classification, result.entries[0].delta), ("error", None))
        self.assertIsNone(result.total.delta)
        self.candidate["verdict"] = "SyntheticFutureVerdict"
        result = self.compare()
        self.assertEqual(result.incompatibilities, ())
        self.assertTrue(all(entry.delta is None for entry in result.entries))

    def test_file_reuse_is_historical_even_with_numeric_steps(self):
        self.candidate["declarations"][0]["reused"] = True
        result = self.compare()
        row = next(entry for entry in result.entries if entry.identity[1] == "zero")
        self.assertEqual((row.candidate[0].provenance, row.delta), ("reused", None))
        self.assertIsNone(result.total.delta)

    def test_directory_scope_ignores_checkout_root_but_not_project_or_folder(self):
        base = json.loads((SYNTHETIC / "synthetic_compare_dir.json").read_bytes())
        candidate = deepcopy(base)
        candidate.update(project="/new/antt-project.json", folder="/new/src/chapter")
        candidate["modules"][0]["steps"]["kernel"] = 17
        result = compare_reports(parse_report(base), parse_report(candidate))
        self.assertEqual(result.entries[0].delta, 1)
        for field, value in (
            ("project", "/new/other-project.json"), ("folder", "/new/src/other"),
            ("only", "synthetic-other"), ("libraries", [{"name": "synthetic-other"}]),
        ):
            with self.subTest(field=field):
                changed = {**candidate, field: value}
                result = compare_reports(parse_report(base), parse_report(changed))
                self.assertTrue(result.incompatibilities)
                self.assertEqual(result.entries, ())

    def test_null_steps_with_contradictory_origin_are_not_cache(self):
        base = json.loads((SYNTHETIC / "synthetic_compare_dir.json").read_bytes())
        candidate = deepcopy(base)
        candidate["modules"][0].update(steps=None, origin="loaded from the cache")
        result = compare_reports(parse_report(base), parse_report(candidate))
        entry = result.entries[0]
        self.assertEqual(entry.candidate[0].provenance, "unknown")
        self.assertEqual((entry.classification, entry.reason), ("not-comparable", "medida nula o ausente"))
        self.assertIsNone(entry.delta)
        self.assertEqual(summarize(result.entries)["cached"], 0)
