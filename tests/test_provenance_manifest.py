import tempfile
import unittest
from pathlib import Path

import tool


class ProvenanceManifestTests(unittest.TestCase):
    def test_manifest_reports_source_line_and_byte_provenance(self):
        text = '{"id":"a","label":"yes"}\n\n{"id":"b","label":"no"}\n'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "eval.jsonl"
            path.write_text(text, encoding="utf-8")

            manifest = tool.build_manifest(path, seed=3, train=0.5, valid=0.0)

        self.assertEqual(manifest["record_count"], 2)
        self.assertEqual(manifest["provenance"], {
            "format": "jsonl",
            "content_bytes": len(text.encode("utf-8")),
            "total_lines": 3,
            "blank_lines": 1,
            "nonempty_lines": 2,
        })
        self.assertEqual(sum(manifest["split_counts"].values()), 2)


if __name__ == "__main__":
    unittest.main()
