# evalpack

`evalpack` is a tiny offline CLI for dataset owners who keep evaluation data as JSONL and need a reproducible split manifest before running experiments.

## User problem

You have one JSONL file with records like `{"id":"q1","label":"yes"}`. You want to catch duplicate IDs or missing labels and produce the same train/validation/test assignment every time from a seed, without copying data or calling any service.

## Run the demo

```bash
python tool.py examples/tiny_eval.jsonl --seed 7 --train 0.5 --validation 0.25
```

Write deterministic JSON and Markdown reports instead:

```bash
python tool.py examples/tiny_eval.jsonl --seed 7 --out manifest.json --markdown-out report.md
```

## What it checks and emits

- Requires each non-empty JSONL line to be a JSON object.
- Requires unique non-empty `id` values.
- Requires non-empty `label` values.
- Emits source SHA-256, byte count, line counts, record count, label counts, seed, ratios, split counts, and split ID lists.
- Optionally writes a Markdown report with the same deterministic metrics for review.

## Metrics

The manifest gives reviewable metrics: `record_count`, `label_counts`, `split_counts`, and `provenance` line/byte counts. A non-zero exit code means validation failed.

## Tradeoffs and non-goals

This first version only writes reports, not split JSONL files. Splits are ID-based and deterministic, but not stratified by label. Provenance is file-level and does not track per-record history. It does not download data, inspect private systems, or validate task-specific schema beyond `id` and `label`.

## AI assistance and limitations

This code and documentation were drafted with AI assistance. Review outputs before using them for high-stakes evaluations; the tool cannot prove labels are correct or unbiased.
