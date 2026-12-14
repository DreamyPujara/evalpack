import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tool.py"


class SplitManifestCliTest(unittest.TestCase):
    def write_jsonl(self, directory, name, rows):
        path = Path(directory) / name
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return path

    def test_seeded_manifest_is_deterministic_and_complete(self):
        rows = [
            {"id": "b", "label": "yes"},
            {"id": "a", "label": "no"},
            {"id": "d", "label": "yes"},
            {"id": "c", "label": "no"},
        ]
        with tempfile.TemporaryDirectory() as td:
            data = self.write_jsonl(td, "data.jsonl", rows)
            cmd = [sys.executable, str(TOOL), str(data), "--seed", "42", "--train", "0.5", "--validation", "0.25"]
            first = subprocess.run(cmd, text=True, capture_output=True, check=True)
            second = subprocess.run(cmd, text=True, capture_output=True, check=True)
        manifest = json.loads(first.stdout)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(manifest["record_count"], 4)
        self.assertEqual(manifest["label_counts"], {"no": 2, "yes": 2})
        self.assertEqual(manifest["split_counts"], {"test": 1, "train": 2, "validation": 1})
        all_ids = sum((manifest["splits"][k] for k in ("train", "validation", "test")), [])
        self.assertEqual(sorted(all_ids), ["a", "b", "c", "d"])

    def test_duplicate_id_fails_with_message(self):
        rows = [{"id": "same", "label": "x"}, {"id": "same", "label": "y"}]
        with tempfile.TemporaryDirectory() as td:
            data = self.write_jsonl(td, "bad.jsonl", rows)
            result = subprocess.run([sys.executable, str(TOOL), str(data)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate id", result.stderr)

    def test_missing_label_fails_with_message(self):
        with tempfile.TemporaryDirectory() as td:
            data = self.write_jsonl(td, "bad.jsonl", [{"id": "one"}])
            result = subprocess.run([sys.executable, str(TOOL), str(data)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing label", result.stderr)


if __name__ == "__main__":
    unittest.main()
