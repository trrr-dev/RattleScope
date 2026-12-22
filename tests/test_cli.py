import json
import os
import subprocess
import sys
import unittest

from test_antt import REAL, ROOT, SYNTHETIC


class CLITests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "rattlescope", *args],
            cwd=ROOT,
            env={**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True,
            encoding="utf-8",
            check=False,
        )

    def test_file_text_output_and_read_only(self):
        path = REAL / "archivo-base.json"
        original = path.read_bytes()
        result = self.run_cli("import", str(path))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertIn("AnTT FILE — accepted", result.stdout)
        self.assertIn("ℕ | admitted | actual | 208 | 0 | 239", result.stdout)
        self.assertIn("Pasos totales: elaboración 920; núcleo 21535; generados 239", result.stdout)
        self.assertEqual(path.read_bytes(), original)

    def test_limit_json_output_is_a_successful_import(self):
        path = REAL / "archivo-limite.json"
        result = self.run_cli("import", str(path), "--format", "json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        document = json.loads(result.stdout)
        self.assertEqual(document["schema_version"], 1)
        self.assertEqual(document["command"], "import")
        report = document["report"]
        self.assertEqual(report["verdict"], "step-limit")
        self.assertNotIn("exit_status", report)
        row = next(row for row in report["declarations"] if row["name"] == "same4kE")
        self.assertEqual(row["provenance"], "unknown")
        self.assertEqual(row["steps"]["value"]["kernel"], {"state": "value", "value": 1000})
        self.assertEqual(row["errors"]["value"][0]["kind"], "ResourceLimit")
        text_result = self.run_cli("import", str(path))
        self.assertEqual(text_result.returncode, 0)
        self.assertIn("Pasos parciales:", text_result.stdout)
        self.assertIn("same4kE | rejected | no reutilizada (incompleta) |", text_result.stdout)

    def test_warm_dir_json_keeps_explicit_null_and_origin(self):
        result = self.run_cli("import", str(REAL / "proyecto-cache-poblada.json"), "--format", "json")
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)["report"]
        self.assertEqual(report["kind"], "dir")
        self.assertNotIn("declarations", report)
        self.assertEqual(report["exit_status"], {"state": "value", "value": 0})
        row = next(row for row in report["modules"] if row["name"] == "bench.add-steps")
        self.assertEqual(row["steps"], {"state": "null", "value": None})
        self.assertEqual(row["origin"]["value"], "loaded from the cache")
        self.assertEqual(row["provenance"], "reused")

    def test_synthetic_json_output_preserves_missing_null_and_zero(self):
        path = SYNTHETIC / "synthetic_presence_and_unknown_error.json"
        result = self.run_cli("import", str(path), "--format", "json")
        self.assertEqual(result.returncode, 0)
        row = json.loads(result.stdout)["report"]["declarations"][0]
        steps = row["steps"]["value"]
        self.assertEqual(steps["kernel"], {"state": "value", "value": 0})
        self.assertEqual(steps["elaboration"], {"state": "null", "value": None})
        self.assertEqual(steps["generated"], {"state": "missing", "value": None})
        self.assertEqual(row["errors"]["value"][1], {"message": "Synthetic diagnostic without a kind"})

    def test_synthetic_bad_inputs_return_2_and_only_stderr(self):
        for filename, message in (
            ("synthetic_invalid.json", "JSON inválido"),
            ("synthetic_unrecognized.json", "no identifica"),
            ("synthetic_missing.json", "archivo inexistente"),
        ):
            with self.subTest(filename=filename):
                result = self.run_cli("import", str(SYNTHETIC / filename), "--format", "json")
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn(filename, result.stderr)
                self.assertIn(message, result.stderr)

    def test_usage_error_returns_2(self):
        for args in (
            ("import",), ("compare",), ("compare", "a", "b", "--metric", "unknown"),
            ("compare", "a", "b", "--format", "unknown"),
        ):
            with self.subTest(args=args):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("usage: rattlescope", result.stderr)

    def test_compare_variant_cli_all_metrics_and_read_only(self):
        base, candidate = [REAL / f"archivo-{name}.json" for name in ("base", "variante")]
        originals = [path.read_bytes() for path in (base, candidate)]
        for metric, delta in (("kernel", 593), ("elaboration", 83), ("generated", 0)):
            with self.subTest(metric=metric):
                result = self.run_cli("compare", str(base), str(candidate), "--metric", metric, "--format", "json")
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, "")
                document = json.loads(result.stdout)
                self.assertEqual(document["schema_version"], 1)
                self.assertEqual(document["command"], "compare")
                self.assertEqual(document["metric"], metric)
                self.assertEqual(document["compatibility"]["status"], "compatible")
                self.assertEqual(document["summary"]["total"]["delta"], delta)
                self.assertEqual(document["base"]["version"], "0.0.0")
                self.assertEqual(document["base"]["build"], document["candidate"]["build"])
                self.assertNotIn("exit_code", document["base"])
        self.assertEqual([path.read_bytes() for path in (base, candidate)], originals)

    def test_compare_different_kinds_is_a_successful_incompatible_result(self):
        base = str(REAL / "archivo-base.json")
        candidate = str(REAL / "proyecto-cache-vacia.json")
        result = self.run_cli("compare", base, candidate, "--format", "json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        document = json.loads(result.stdout)
        self.assertEqual(document["metric"], "kernel")
        self.assertEqual(document["compatibility"]["status"], "incompatible")
        self.assertTrue(document["compatibility"]["reasons"])
        self.assertEqual(document["entries"], [])
        self.assertIsNone(document["summary"]["total"])
        self.assertEqual(document["candidate"]["exit_code"], 0)
        text = self.run_cli("compare", base, candidate)
        self.assertEqual(text.returncode, 0)
        self.assertIn("Compatibilidad: incompatible", text.stdout)

    def test_compare_bad_inputs_in_either_position_have_no_stdout(self):
        good = str(REAL / "archivo-base.json")
        for filename, message in (
            ("synthetic_invalid.json", "JSON inválido"),
            ("synthetic_unrecognized.json", "no identifica"),
            ("synthetic_missing.json", "archivo inexistente"),
        ):
            bad = str(SYNTHETIC / filename)
            for arguments in ((bad, good), (good, bad)):
                with self.subTest(arguments=arguments):
                    result = self.run_cli("compare", *arguments, "--format", "json")
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(filename, result.stderr)
                    self.assertIn(message, result.stderr)

    def test_compare_limit_text_and_json_show_no_partial_delta(self):
        base = str(REAL / "archivo-base.json")
        candidate = str(REAL / "archivo-limite.json")
        result = self.run_cli("compare", base, candidate, "--metric", "elaboration")
        self.assertEqual(result.returncode, 0)
        self.assertIn("same4kE | 78 | 218 | — | — | new-step-limit", result.stdout)
        self.assertIn("Total FILE: 920 → 1486; Δ —", result.stdout)
        result = self.run_cli("compare", base, candidate, "--format", "json")
        self.assertEqual(result.returncode, 0)
        document = json.loads(result.stdout)
        self.assertEqual(document["summary"]["compared"], 7)
        self.assertEqual(document["summary"]["counts"], {"new-step-limit": 4, "unchanged": 7})
        self.assertIsNone(document["summary"]["total"]["delta"])
        self.assertNotIn("exit_code", document["candidate"])

    def test_compare_warm_cache_is_only_context(self):
        result = self.run_cli(
            "compare", str(REAL / "proyecto-cache-vacia.json"), str(REAL / "proyecto-cache-poblada.json"),
            "--format", "json",
        )
        self.assertEqual(result.returncode, 0)
        document = json.loads(result.stdout)
        self.assertEqual(document["summary"]["cached"], 3)
        self.assertEqual(document["summary"]["compared"], 0)
        self.assertEqual(document["candidate"]["seconds"], {"state": "value", "value": 0.010566014})
        self.assertEqual(document["candidate"]["exit_code"], 0)
        self.assertTrue(all(entry["delta"] is None for entry in document["entries"]))
