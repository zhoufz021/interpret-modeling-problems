from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


inventory = load_module("inventory_problem", SKILL_ROOT / "scripts" / "inventory_problem.py")
validator = load_module(
    "validate_interpretation", SKILL_ROOT / "scripts" / "validate_interpretation.py"
)


class ScriptTests(unittest.TestCase):
    def test_inventory_reports_files_and_structure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "records.csv").write_text("id,value\n1,2\n", encoding="utf-8")
            (root / "metadata.json").write_text('{"unit": "kg"}', encoding="utf-8")

            report = inventory.build_inventory(root)

            self.assertIn("records.csv", report)
            self.assertIn("表头=id, value", report)
            self.assertIn("metadata.json", report)
            self.assertIn("keys=unit", report)

    def test_validator_accepts_synthetic_report(self):
        report = SKILL_ROOT / "tests" / "fixtures" / "minimal_report.md"

        result = validator.inspect(report, expected_subproblems=1)

        self.assertTrue(result["pass"], result["errors"])
        self.assertEqual(result["detected_subproblems"], [1])
        self.assertEqual(result["placeholder_count"], 0)

    def test_anonymized_example_runs_end_to_end(self):
        example = SKILL_ROOT / "examples" / "anonymized-problem"
        report = example / "interpretation_report.md"

        result = validator.inspect(report, expected_subproblems=3)

        self.assertTrue(result["pass"], result["errors"])
        self.assertEqual(result["detected_subproblems"], [1, 2, 3])
        self.assertEqual(result["placeholder_count"], 0)
        self.assertEqual(len(result["evidence_tags"]), 7)

        inventory_report = inventory.build_inventory(example)
        self.assertIn("observations.csv", inventory_report)
        self.assertIn("zones.csv", inventory_report)
        self.assertIn("result_template.csv", inventory_report)

        audit = json.loads((example / "attachment_audit.json").read_text(encoding="utf-8"))
        self.assertEqual(audit["status"], "complete")
        self.assertEqual(len(audit["files"]), 3)
        self.assertTrue(all(item["audit_status"] == "verified" for item in audit["files"]))
        for item in audit["files"]:
            self.assertEqual((example / item["path"]).stat().st_size, item["size_bytes"])

        acceptance = (example / "acceptance_report.md").read_text(encoding="utf-8")
        self.assertIn("总分：20/20", acceptance)


if __name__ == "__main__":
    unittest.main()
