import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class MarkdownReportCliTest(unittest.TestCase):
    def test_writes_deterministic_json_and_markdown_reports(self):
        with tempfile.TemporaryDirectory() as td:
            out_json = Path(td) / "manifest.json"
            out_md = Path(td) / "report.md"
            cmd = [
                sys.executable,
                str(ROOT / "tool.py"),
                str(ROOT / "examples" / "tiny_eval.jsonl"),
                "--seed",
                "7",
                "--train",
                "0.5",
                "--validation",
                "0.25",
                "--out",
                str(out_json),
                "--markdown-out",
                str(out_md),
            ]
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)

            manifest = json.loads(out_json.read_text(encoding="utf-8"))
            report = out_md.read_text(encoding="utf-8")
            self.assertEqual(manifest["split_counts"], {"train": 2, "validation": 1, "test": 1})
            self.assertIn("# evalpack split report\n", report)
            self.assertIn(f"SHA-256: `{manifest['source_sha256']}`", report)
            self.assertIn("| split | ratio | count | ids |", report)
            self.assertIn("Assumptions: JSONL rows are independent records", report)
            self.assertIn("Limitations: splits are deterministic but not stratified", report)

            second = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(report, out_md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
