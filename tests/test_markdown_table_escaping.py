import unittest

from tool import markdown_report


class MarkdownTableEscapingTest(unittest.TestCase):
    def test_pipe_characters_do_not_split_label_or_id_cells(self):
        manifest = {
            "source": "synthetic.jsonl",
            "source_sha256": "0" * 64,
            "provenance": {
                "content_bytes": 10,
                "total_lines": 3,
                "blank_lines": 0,
                "nonempty_lines": 3,
            },
            "record_count": 3,
            "label_counts": {"needs|review": 1},
            "seed": 5,
            "ratios": {"train": 0.34, "validation": 0.33, "test": 0.33},
            "split_counts": {"train": 1, "validation": 1, "test": 1},
            "splits": {
                "train": ["q|1"],
                "validation": ["q2"],
                "test": ["q3"],
            },
        }

        report = markdown_report(manifest)

        self.assertIn("| needs\\|review | 1 |", report)
        self.assertIn("| train | 0.34 | 1 | q\\|1 |", report)
        self.assertNotIn("| needs|review |", report)


if __name__ == "__main__":
    unittest.main()
