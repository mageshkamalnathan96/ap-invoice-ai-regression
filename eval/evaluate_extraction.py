"""Measure invoice extraction accuracy against the labelled golden set.

Writes reports/extraction_eval.json and reports/extraction_eval.md.
Exit code 1 if overall field accuracy is below EVAL_MIN_ACCURACY (default 0.90),
so CI fails when a prompt, model or regex change makes extraction worse.

Run:  python -m eval.evaluate_extraction
"""
from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from pathlib import Path

from app import config, extraction

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "data" / "golden"
REPORTS = ROOT / "reports"
SCALAR_FIELDS = ["vendor_id", "invoice_number", "invoice_date", "po_number", "subtotal", "tax", "total"]


def _equal(field: str, got, expected) -> bool:
    if field in {"subtotal", "tax", "total"}:
        return got is not None and abs(float(got) - float(expected)) <= 0.01
    return str(got or "").strip().upper() == str(expected or "").strip().upper()


def _lines_equal(got: list[dict], expected: list[dict]) -> bool:
    if len(got or []) != len(expected):
        return False
    for g, e in zip(got, expected):
        if g["item_code"] != e["item_code"] or abs(g["quantity"] - e["quantity"]) > 1e-9 \
                or abs(g["unit_price"] - e["unit_price"]) > 0.005:
            return False
    return True


def evaluate() -> dict:
    labels = json.loads((GOLDEN / "labels.json").read_text())
    correct = defaultdict(int)
    by_layout = defaultdict(lambda: [0, 0])
    failures = []
    engines = defaultdict(int)

    for item in labels:
        text = extraction.pdf_to_text((GOLDEN / item["file"]).read_bytes())
        got, engine = extraction.extract(text)
        engines[engine] += 1
        expected = item["expected"]
        for field in SCALAR_FIELDS:
            ok = _equal(field, got.get(field), expected[field])
            correct[field] += ok
            by_layout[item["layout"]][0] += ok
            by_layout[item["layout"]][1] += 1
            if not ok:
                failures.append({"file": item["file"], "field": field,
                                 "expected": expected[field], "got": got.get(field)})
        ok = _lines_equal(got.get("lines"), expected["lines"])
        correct["lines"] += ok
        by_layout[item["layout"]][0] += ok
        by_layout[item["layout"]][1] += 1
        if not ok:
            failures.append({"file": item["file"], "field": "lines", "expected": "see labels.json",
                             "got": got.get("lines")})

    n = len(labels)
    fields = SCALAR_FIELDS + ["lines"]
    per_field = {f: round(correct[f] / n, 4) for f in fields}
    overall = round(sum(correct[f] for f in fields) / (n * len(fields)), 4)
    return {
        "invoices": n,
        "llm_provider": config.LLM_PROVIDER,
        "engines_used": dict(engines),
        "overall_field_accuracy": overall,
        "per_field_accuracy": per_field,
        "per_layout_accuracy": {k: round(v[0] / v[1], 4) for k, v in sorted(by_layout.items())},
        "failures": failures,
    }


def write_reports(result: dict) -> None:
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "extraction_eval.json").write_text(json.dumps(result, indent=2, default=str))
    lines = [
        "# Invoice extraction accuracy report",
        "",
        f"- Invoices evaluated: **{result['invoices']}**",
        f"- LLM provider: `{result['llm_provider']}` · engines used: {result['engines_used']}",
        f"- **Overall field accuracy: {result['overall_field_accuracy']:.1%}**",
        "",
        "| Field | Accuracy |",
        "|---|---|",
        *[f"| {f} | {a:.1%} |" for f, a in result["per_field_accuracy"].items()],
        "",
        "| Layout | Accuracy |",
        "|---|---|",
        *[f"| {k} | {a:.1%} |" for k, a in result["per_layout_accuracy"].items()],
        "",
        f"## Failures ({len(result['failures'])})",
        "",
        "| File | Field | Expected | Got |",
        "|---|---|---|---|",
        *[f"| {x['file']} | {x['field']} | {x['expected']} | {x['got'] if x['field'] != 'lines' else '(lines differ)'} |"
          for x in result["failures"][:50]],
    ]
    (REPORTS / "extraction_eval.md").write_text("\n".join(lines) + "\n")


def main() -> int:
    threshold = float(os.getenv("EVAL_MIN_ACCURACY", "0.90"))
    result = evaluate()
    write_reports(result)
    print(f"Overall field accuracy: {result['overall_field_accuracy']:.1%} (threshold {threshold:.0%})")
    for field, acc in result["per_field_accuracy"].items():
        print(f"  {field:<15} {acc:.1%}")
    return 0 if result["overall_field_accuracy"] >= threshold else 1


if __name__ == "__main__":
    sys.exit(main())
