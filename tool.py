#!/usr/bin/env python3
"""Validate an eval JSONL file and write a deterministic split manifest."""
import argparse
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path


def fail(message):
    raise ValueError(message)


def read_jsonl(path):
    ids = []
    labels = Counter()
    seen = set()
    h = hashlib.sha256()
    byte_count = 0
    total_lines = 0
    blank_lines = 0
    with open(path, "rb") as raw:
        for lineno, line in enumerate(raw, 1):
            total_lines = lineno
            byte_count += len(line)
            h.update(line)
            if not line.strip():
                blank_lines += 1
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                fail(f"line {lineno}: invalid JSON: {exc.msg}")
            if not isinstance(row, dict):
                fail(f"line {lineno}: expected a JSON object")
            if "id" not in row or row["id"] in (None, ""):
                fail(f"line {lineno}: missing id")
            if "label" not in row or row["label"] in (None, ""):
                fail(f"line {lineno}: missing label")
            rid = str(row["id"])
            if rid in seen:
                fail(f"line {lineno}: duplicate id {rid!r}")
            seen.add(rid)
            ids.append(rid)
            labels[str(row["label"])] += 1
    if not ids:
        fail("input contains no records")
    provenance = {
        "format": "jsonl",
        "content_bytes": byte_count,
        "total_lines": total_lines,
        "blank_lines": blank_lines,
        "nonempty_lines": total_lines - blank_lines,
    }
    return ids, labels, h.hexdigest(), provenance


def split_ids(ids, train, valid, seed):
    if train <= 0 or valid < 0 or train + valid >= 1:
        fail("ratios must satisfy: train > 0, valid >= 0, train + valid < 1")
    ordered = sorted(ids)
    random.Random(seed).shuffle(ordered)
    n = len(ordered)
    train_n = int(n * train)
    valid_n = int(n * valid)
    if n >= 3 and train_n == 0:
        train_n = 1
    if n >= 3 and valid > 0 and valid_n == 0:
        valid_n = 1
    return {
        "train": sorted(ordered[:train_n]),
        "validation": sorted(ordered[train_n:train_n + valid_n]),
        "test": sorted(ordered[train_n + valid_n:]),
    }


def build_manifest(path, seed, train, valid):
    ids, labels, digest, provenance = read_jsonl(path)
    splits = split_ids(ids, train, valid, seed)
    overlap = set(splits["train"]) & set(splits["validation"]) | set(splits["train"]) & set(splits["test"]) | set(splits["validation"]) & set(splits["test"])
    if overlap:
        fail("internal error: split overlap detected")
    return {
        "source": str(Path(path)),
        "source_sha256": digest,
        "provenance": provenance,
        "record_count": len(ids),
        "label_counts": dict(sorted(labels.items())),
        "seed": seed,
        "ratios": {"train": train, "validation": valid, "test": round(1 - train - valid, 10)},
        "split_counts": {name: len(vals) for name, vals in splits.items()},
        "splits": splits,
    }


def md_cell(value):
    """Escape text for a Markdown table cell without changing manifest data."""
    return str(value).replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def markdown_report(manifest):
    lines = [
        "# evalpack split report",
        "",
        f"Source: `{manifest['source']}`",
        f"SHA-256: `{manifest['source_sha256']}`",
        f"Records: {manifest['record_count']}",
        f"Seed: {manifest['seed']}",
        "",
        "## Provenance",
        "",
        "| metric | value |",
        "| --- | ---: |",
    ]
    for key in ("content_bytes", "total_lines", "blank_lines", "nonempty_lines"):
        lines.append(f"| {key} | {manifest['provenance'][key]} |")
    lines += ["", "## Labels", "", "| label | count |", "| --- | ---: |"]
    for label, count in manifest["label_counts"].items():
        lines.append(f"| {md_cell(label)} | {count} |")
    lines += ["", "## Splits", "", "| split | ratio | count | ids |", "| --- | ---: | ---: | --- |"]
    for name in ("train", "validation", "test"):
        ids = ", ".join(md_cell(rid) for rid in manifest["splits"][name]) or "-"
        lines.append(f"| {name} | {manifest['ratios'][name]} | {manifest['split_counts'][name]} | {ids} |")
    lines += ["", "Assumptions: JSONL rows are independent records with unique `id` and non-empty `label` fields.", "Limitations: splits are deterministic but not stratified; this report does not judge label quality or bias.", ""]
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description="Create a deterministic split manifest for an evaluation JSONL file.")
    p.add_argument("jsonl", help="JSONL records with unique id and non-empty label fields")
    p.add_argument("--seed", type=int, default=13, help="integer seed controlling the split")
    p.add_argument("--train", type=float, default=0.8, help="train ratio, default 0.8")
    p.add_argument("--validation", type=float, default=0.1, help="validation ratio, default 0.1")
    p.add_argument("--out", help="write manifest JSON here instead of stdout")
    p.add_argument("--markdown-out", help="also write a deterministic Markdown report here")
    args = p.parse_args(argv)
    try:
        manifest = build_manifest(args.jsonl, args.seed, args.train, args.validation)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    if args.markdown_out:
        Path(args.markdown_out).write_text(markdown_report(manifest), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
