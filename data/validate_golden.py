"""Sanity-check the golden set.  Run from the repo root:  python data\\validate_golden.py"""
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
GOLD = ROOT / "golden"
DRAFT = ROOT / "golden_draft"
CURRENCIES = {"USD", "CAD", "EUR", "MXN"}
DIFFICULTIES = {"clean", "scanned", "edge_case"}
REQUIRED = ["vendor_name", "invoice_number", "invoice_date", "due_date", "payment_terms",
            "currency", "subtotal", "tax", "total", "line_items"]


def iso_ok(value):
    try:
        date.fromisoformat(value)
        return True
    except (TypeError, ValueError):
        return False


def main():
    problems = []
    files = sorted(GOLD.glob("doc_*.json"))
    excluded = set()
    unreadable_file = ROOT / "unreadable.txt"
    if unreadable_file.exists():
        for line in unreadable_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                excluded.add(line.split("\t")[0].strip())
    drafts = {p.stem for p in DRAFT.glob("doc_*.json")}
    golden = {p.stem for p in files}
    if golden != drafts - excluded:
        missing = sorted(drafts - excluded - golden)
        extra = sorted(golden & excluded)
        if missing:
            problems.append(f"Drafts neither labeled nor excluded: {missing}")
        if extra:
            problems.append(f"Excluded but still in golden set: {extra}")
    if excluded:
        print(f"Excluded as unreadable: {sorted(excluded)}")

    by_difficulty, by_format, edited = Counter(), Counter(), 0
    for p in files:
        rec = json.loads(p.read_text(encoding="utf-8"))
        e, name = rec["expected"], p.name
        if not rec.get("verified"):
            problems.append(f"{name}: not verified")
        if rec["difficulty"] not in DIFFICULTIES:
            problems.append(f"{name}: bad difficulty {rec['difficulty']!r}")
        if not (ROOT / rec["source_file"]).exists():
            problems.append(f"{name}: source file missing")
        for k in REQUIRED:
            if k not in e:
                problems.append(f"{name}: missing field {k}")
        if e.get("currency") not in CURRENCIES:
            problems.append(f"{name}: bad currency {e.get('currency')!r}")
        if not iso_ok(e.get("invoice_date")):
            problems.append(f"{name}: invoice_date not ISO")
        if e.get("due_date") is not None and not iso_ok(e["due_date"]):
            problems.append(f"{name}: due_date not ISO")
        items = e.get("line_items", [])
        if not items:
            problems.append(f"{name}: no line items")
        if abs(sum(i["amount"] for i in items) - e["subtotal"]) > 0.05:
            problems.append(f"{name}: line items do not add up to subtotal")
        if abs(e["subtotal"] + e["tax"] - e["total"]) > 0.05:
            problems.append(f"{name}: subtotal + tax != total")
        for i in items:
            if abs(i["quantity"] * i["unit_price"] - i["amount"]) > 0.05:
                problems.append(f"{name}: qty x unit != amount for {i['description']!r}")
        by_difficulty[rec["difficulty"]] += 1
        by_format[rec["format"]] += 1
        if rec.get("review", {}).get("changed_fields"):
            edited += 1

    print(f"Labels: {len(files)}")
    print(f"By difficulty: {dict(by_difficulty)}")
    print(f"By format: {dict(by_format)}")
    print(f"Labels corrected during review: {edited}")
    if problems:
        print(f"\n{len(problems)} problem(s):")
        for msg in problems:
            print("  -", msg)
        sys.exit(1)
    print("\nAll checks passed.")


if __name__ == "__main__":
    main()