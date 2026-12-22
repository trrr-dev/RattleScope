import unittest
from pathlib import Path

from rattlescope.antt import ReportError, load_report, parse_report
from rattlescope.model import MISSING, DirectoryReport, FileReport

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "examples" / "antt"
SYNTHETIC = ROOT / "tests" / "fixtures" / "synthetic"


class AnTTReportTests(unittest.TestCase):
    def test_all_six_real_reports_are_detected_and_counted(self):
        examples = {
            "archivo-base.json": (FileReport, 11),
            "archivo-repeticion.json": (FileReport, 11),
            "archivo-variante.json": (FileReport, 11),
            "archivo-limite.json": (FileReport, 11),
            "proyecto-cache-vacia.json": (DirectoryReport, 3),
            "proyecto-cache-poblada.json": (DirectoryReport, 3),
        }
        for filename, (report_type, count) in examples.items():
            with self.subTest(filename=filename):
                report = load_report(REAL / filename)
                self.assertIsInstance(report, report_type)
                if isinstance(report, FileReport):
                    self.assertEqual(report.kind, "file")
                    self.assertEqual(report.module, "bench.add-steps")
                    self.assertEqual(len(report.declarations), count)
                else:
                    self.assertEqual(report.kind, "dir")
                    self.assertEqual(len(report.modules), count)

    def test_base_counters_and_context_are_read_from_source_fields(self):
        report = load_report(REAL / "archivo-base.json")
        counters = report.counters.value
        self.assertEqual(report.verdict, "accepted")
        self.assertEqual(report.reused_declarations.value, 0)
        self.assertTrue(report.trust.value["clean"])
        self.assertEqual(counters.steps.kernel.value, 21535)
        self.assertEqual(counters.steps.elaboration.value, 920)
        self.assertEqual(counters.steps.generated.value, 239)
        self.assertIs(counters.steps.largest_task.value, MISSING)
        self.assertEqual(counters.time.elab_micros.value, 1057)
        self.assertEqual(counters.time.kernel_micros.value, 3289)
        self.assertEqual(counters.memory.elaboration_peak_bytes.value, 27680)
        self.assertEqual(counters.memory.elaboration_peak_charged_bytes.value, 27680)
        self.assertEqual(counters.memory.kernel_peak_bytes.value, 648672)
        self.assertEqual(counters.memory.kernel_peak_charged_bytes.value, 648672)

    def test_repetition_preserves_steps_and_memory_but_not_time(self):
        base = load_report(REAL / "archivo-base.json")
        repeat = load_report(REAL / "archivo-repeticion.json")
        self.assertEqual([row.steps for row in base.declarations], [row.steps for row in repeat.declarations])
        self.assertEqual([row.memory for row in base.declarations], [row.memory for row in repeat.declarations])
        self.assertNotEqual(base.counters.value.time, repeat.counters.value.time)

    def test_variant_same4ke(self):
        report = load_report(REAL / "archivo-variante.json")
        row = next(item for item in report.declarations if item.name == "same4kE")
        self.assertEqual(row.status.value, "admitted")
        self.assertIs(row.reused.value, False)
        self.assertIs(row.kernel_checked.value, True)
        self.assertEqual(row.provenance, "fresh")
        self.assertEqual(row.steps.value.kernel.value, 7306)
        self.assertEqual(row.steps.value.largest_task.value.kernel.value, 7293)
        self.assertEqual(report.counters.value.steps.kernel.value, 22128)

    def test_cold_project_preserves_sums_and_module_steps(self):
        report = load_report(REAL / "proyecto-cache-vacia.json")
        row = next(item for item in report.modules if item.name == "bench.add-steps")
        self.assertEqual(report.sums.value["admitted"], 33)
        self.assertEqual(report.sums.value["modules"], 3)
        self.assertEqual(report.seconds.value, 0.042723597)
        self.assertEqual(report.exit_status.value, 0)
        self.assertEqual(row.counts.value["admitted"], 11)
        self.assertEqual(row.declaration_reports.value, [])
        self.assertIs(row.opened.value, True)
        self.assertEqual(row.provenance, "fresh")
        self.assertEqual(row.steps.value.kernel.value, 21535)
        self.assertEqual(row.steps.value.elaboration.value, 920)
        self.assertEqual(row.steps.value.generated.value, 239)
        self.assertEqual(row.steps.value.largest_task.value.kernel.value, 7276)
        self.assertFalse(hasattr(row, "seconds"))

    def test_warm_project_has_explicit_null_steps_and_cache_provenance(self):
        report = load_report(REAL / "proyecto-cache-poblada.json")
        self.assertEqual(report.verdict, "accepted")
        self.assertEqual(report.sums.value["admitted"], 33)
        for row in report.modules:
            with self.subTest(module=row.name):
                self.assertEqual(row.steps.state, "null")
                self.assertIsNone(row.steps.value)
                self.assertEqual(row.came.value, "loaded")
                self.assertEqual(row.origin.value, "loaded from the cache")
                self.assertEqual(row.provenance, "reused")
                self.assertIs(row.kernel_checked.value, False)
                self.assertIs(row.opened.value, False)
                self.assertIsNone(row.stopped.value)

    def test_step_limit_is_a_valid_report_with_partial_steps(self):
        report = load_report(REAL / "archivo-limite.json")
        self.assertEqual(report.verdict, "step-limit")
        self.assertEqual(report.trust.value["limits"]["steps"], 1000)
        self.assertFalse(hasattr(report, "exit_status"))
        rejected = [row for row in report.declarations if row.status.value == "rejected"]
        self.assertEqual(len(rejected), 4)
        for row in rejected:
            with self.subTest(declaration=row.name):
                self.assertIs(row.kernel_checked.value, False)
                self.assertEqual(row.steps.value.kernel.value, 1000)
                self.assertEqual(row.steps.value.largest_task.value.kernel.value, 1000)
                self.assertEqual(row.errors.value[0]["kind"], "ResourceLimit")
                self.assertEqual(row.errors.value[0]["limit"], "steps")

    def test_synthetic_zero_null_and_missing_are_distinct(self):
        report = load_report(SYNTHETIC / "synthetic_presence_and_unknown_error.json")
        row = report.declarations[0]
        self.assertEqual(row.steps.value.kernel.state, "value")
        self.assertEqual(row.steps.value.kernel.value, 0)
        self.assertEqual(row.steps.value.elaboration.state, "null")
        self.assertIsNone(row.steps.value.elaboration.value)
        self.assertEqual(row.steps.value.generated.state, "missing")
        self.assertIs(row.steps.value.generated.value, MISSING)
        self.assertEqual(row.counters.value.elab_micros.value, 0)
        self.assertEqual(row.memory.value.kernel_peak_bytes.value, 0)
        self.assertIsNone(row.memory.value.kernel_peak_charged_bytes.value)

    def test_synthetic_unknown_status_and_diagnostics_are_preserved(self):
        report = load_report(SYNTHETIC / "synthetic_presence_and_unknown_error.json")
        row = report.declarations[0]
        self.assertEqual(report.verdict, "SyntheticFutureVerdict")
        self.assertEqual(row.status.value, "SyntheticFutureStatus")
        self.assertEqual(
            row.errors.value,
            [
                {"kind": "SyntheticFutureError", "payload": {"unrecognized": True}},
                {"message": "Synthetic diagnostic without a kind"},
            ],
        )

    def test_synthetic_null_steps_do_not_prove_reuse(self):
        report = parse_report({
            "project": "synthetic",
            "verdict": "accepted",
            "modules": [{"name": "synthetic.demo", "steps": None, "came": "loaded"}],
        })
        self.assertEqual(report.modules[0].steps.state, "null")
        self.assertEqual(report.modules[0].provenance, "unknown")
        self.assertIs(report.exit_status.value, MISSING)
        self.assertIs(report.seconds.value, MISSING)

    def test_synthetic_non_integer_steps_are_rejected(self):
        for value in (True, -1, 1.5, "1"):
            with self.subTest(value=value), self.assertRaisesRegex(ReportError, r"steps\.kernel"):
                parse_report({
                    "module": "synthetic.demo",
                    "verdict": "accepted",
                    "declarations": [{"name": "demo", "steps": {"kernel": value}}],
                })

    def test_synthetic_unrecognized_and_corrupt_json_fail(self):
        for filename, message in (
            ("synthetic_invalid.json", "JSON inválido"),
            ("synthetic_unrecognized.json", "la raíz no identifica"),
        ):
            with self.subTest(filename=filename), self.assertRaisesRegex(ReportError, message):
                load_report(SYNTHETIC / filename)
