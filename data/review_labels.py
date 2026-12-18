"""Review draft labels against the real documents and promote verified ones to data/golden/.

Run from the repo root:  python data\\review_labels.py
Resumable: documents already in data/golden/ are skipped.
"""
import json
import os
from pathlib import Path

ROOT = Path(__file__).parent
DRAFT = ROOT / "golden_draft"
GOLD = ROOT / "golden"
UNREADABLE = ROOT / "unreadable.txt"

FIELDS = ["vendor_name", "invoice_number", "invoice_date", "due_date",
          "payment_terms", "currency", "subtotal", "tax", "total"]
NUMERIC = {"subtotal", "tax", "total"}
ITEM_KEYS = ["description", "quantity", "unit_price", "amount"]


def show(rec):
    e = rec["expected"]
    print("\n" + "=" * 70)
    print(f"{rec['doc_id']}  format={rec['format']}  difficulty={rec['difficulty']}  tags={rec['tags']}")
    for k in FIELDS:
        print(f"  {k:15} {e[k]!r}")
    print("  line_items:")
    for i, it in enumerate(e["line_items"], 1):
        print(f"    {i:2}. {it['description']} | qty {it['quantity']} | "
              f"unit {it['unit_price']} | amount {it['amount']}")


def parse(field, text):
    text = text.strip()
    if text.lower() == "null":
        return None
    if field in NUMERIC or field in ("quantity", "unit_price", "amount"):
        return float(text) if field != "quantity" else int(text)
    return text


def main():
    GOLD.mkdir(exist_ok=True)
    drafts = sorted(DRAFT.glob("doc_*.json"))
    todo = [p for p in drafts if not (GOLD / p.name).exists()]
    print(f"{len(drafts) - len(todo)} already done, {len(todo)} left to review.")

    for path in todo:
        rec = json.loads(path.read_text(encoding="utf-8"))
        changed = []
        try:
            os.startfile(ROOT / rec["source_file"])
        except AttributeError:
            print("Open this file manually:", ROOT / rec["source_file"])

        unreadable = False
        while True:
            show(rec)
            cmd = input("\n[Enter]=label is correct | e=edit field | l=edit line item "
                        "| u=unreadable | q=quit > ").strip().lower()
            try:
                if cmd == "":
                    break
                elif cmd == "q":
                    print("Progress saved. Run the script again to continue.")
                    return
                elif cmd == "u":
                    unreadable = True
                    break
                elif cmd == "e":
                    field = input("  field name (or 'difficulty'): ").strip()
                    if field == "difficulty":
                        rec["difficulty"] = input("  new value (clean/scanned/edge_case): ").strip()
                        changed.append(field)
                    elif field in FIELDS:
                        rec["expected"][field] = parse(field, input("  new value (or null): "))
                        changed.append(field)
                    else:
                        print("  Unknown field.")
                elif cmd == "l":
                    row = int(input("  row number: "))
                    key = input(f"  key {ITEM_KEYS}: ").strip()
                    if key not in ITEM_KEYS:
                        print("  Unknown key.")
                        continue
                    rec["expected"]["line_items"][row - 1][key] = parse(key, input("  new value: "))
                    changed.append(f"line_item_{row}.{key}")
            except (ValueError, IndexError) as err:
                print(f"  Invalid input: {err}")

        if unreadable:
            reason = input("What can't you read? ").strip()
            with open(UNREADABLE, "a", encoding="utf-8") as f:
                f.write(f"{rec['doc_id']}\t{reason}\n")
            print("Flagged. Not added to the golden set.")
            continue

        note = input("Note for this document (Enter to skip): ").strip()
        rec["verified"] = True
        rec["review"] = {"changed_fields": changed, "notes": note}
        (GOLD / path.name).write_text(json.dumps(rec, indent=2), encoding="utf-8")
        print(f"Saved {path.name}")

    print("\nAll documents reviewed.")


if __name__ == "__main__":
    main()