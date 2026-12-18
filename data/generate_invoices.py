"""Generate synthetic invoices and draft labels for the Northwind Freight project.

Run from the repo root:  python data\\generate_invoices.py
All data is fictional. Output:
  data/invoices/     the documents (pdf, jpg scans, txt emails)
  data/golden_draft/ one JSON label per document (verified in the next issue)
  data/manifest.csv  index of all documents
"""
import csv
import json
import random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

SEED = 42
ROOT = Path(__file__).parent
INVOICE_DIR = ROOT / "invoices"
LABEL_DIR = ROOT / "golden_draft"

BILL_TO = ["Northwind Freight", "Accounts Payable", "4100 Harbor Way, Suite 300", "Tacoma, WA 98402"]

VENDORS = [
    {"name": "Summit Fuel Supply Co.", "addr": "88 Refinery Rd, Houston, TX 77002", "cur": "USD", "prefix": "SF"},
    {"name": "BlueLine Carriers LLC", "addr": "1200 Depot St, Memphis, TN 38103", "cur": "USD", "prefix": "BL"},
    {"name": "Redwood Warehousing Inc.", "addr": "45 Pier Ave, Oakland, CA 94607", "cur": "USD", "prefix": "RW"},
    {"name": "Keystone Truck Repair", "addr": "310 Mill Rd, Harrisburg, PA 17101", "cur": "USD", "prefix": "KT"},
    {"name": "Apex Pallet & Packaging", "addr": "77 Industrial Pkwy, Columbus, OH 43215", "cur": "USD", "prefix": "AP"},
    {"name": "Ironbridge Tire Center", "addr": "9 Foundry Ln, Pittsburgh, PA 15222", "cur": "USD", "prefix": "IT"},
    {"name": "Lakeshore Cold Storage", "addr": "500 Shoreline Dr, Chicago, IL 60607", "cur": "USD", "prefix": "LC"},
    {"name": "Prairie Freight Services Ltd.", "addr": "22 Rail Rd, Winnipeg, MB R3C 0A1", "cur": "CAD", "prefix": "PF"},
    {"name": "Rhein Logistik GmbH", "addr": "Hafenstrasse 14, 47119 Duisburg, Germany", "cur": "EUR", "prefix": "RL", "eu": True},
    {"name": "Transportes del Norte S.A.", "addr": "Av. Industrial 880, Monterrey, NL, Mexico", "cur": "MXN", "prefix": "TN"},
]

# (description, min price, max price) in USD
ITEMS = [
    ("Diesel fuel (per gallon)", 3.4, 4.9),
    ("Pallet wrap roll", 8, 18),
    ("Forklift battery service", 120, 380),
    ("Tire replacement, 22.5in", 310, 520),
    ("Cold storage (per pallet/week)", 14, 29),
    ("Line-haul, per mile", 2.1, 3.4),
    ("Dock handling fee", 35, 85),
    ("Oil change, tractor", 140, 260),
    ("Wooden pallets (bundle of 10)", 60, 110),
    ("Trailer inspection", 75, 150),
    ("GPS fleet tracking, monthly", 22, 45),
    ("Load securing straps", 9, 24),
]

FX = {"USD": 1.0, "CAD": 1.35, "EUR": 0.92, "MXN": 18.0}
DATE_FMT = {
    "us": "%m/%d/%Y",
    "iso": "%Y-%m-%d",
    "long": "%B %d, %Y",
    "eu": "%d/%m/%Y",
    "dmy_text": "%d %b %Y",
    "dot": "%d.%m.%y",
}


# ---------- data model ----------

def make_invoice(rng, tags):
    multi_cur = "multi_currency" in tags
    vendor = rng.choice([v for v in VENDORS if (v["cur"] != "USD") == multi_cur])
    cur = vendor["cur"]
    eu = vendor.get("eu", False)

    n_items = rng.randint(25, 40) if "multi_page" in tags else rng.randint(1, 8)
    items = []
    for _ in range(n_items):
        desc, lo, hi = rng.choice(ITEMS)
        qty = rng.randint(1, 10)
        unit = round(rng.uniform(lo, hi) * FX[cur], 2)
        items.append({"description": desc, "quantity": qty, "unit_price": unit,
                      "amount": round(qty * unit, 2)})
    subtotal = round(sum(i["amount"] for i in items), 2)
    tax = round(subtotal * rng.choice([0, 0.07, 0.0825]), 2)

    inv_date = date(2025, 1, 1) + timedelta(days=rng.randint(0, 545))
    terms = rng.choice([15, 30, 45, 60])
    due = inv_date + timedelta(days=terms)

    if "odd_date_format" in tags:
        style = rng.choice(["eu", "dmy_text", "dot"])
    elif eu:
        style = "eu"
    else:
        style = rng.choice(["us", "iso", "long"])

    number = None
    if "missing_invoice_number" not in tags:
        number = f"{vendor['prefix']}-{rng.randint(10000, 99999)}"

    label = {
        "vendor_name": vendor["name"],
        "invoice_number": number,
        "invoice_date": inv_date.isoformat(),
        # due_date is null when the document only states terms like "Net 30"
        "due_date": None if "missing_due_date" in tags else due.isoformat(),
        "payment_terms": f"Net {terms}",
        "currency": cur,
        "subtotal": subtotal,
        "tax": tax,
        "total": round(subtotal + tax, 2),
        "line_items": items,
    }
    return {"vendor": vendor, "eu": eu, "date_style": style, "label": label}


def money(x, eu):
    s = f"{x:,.2f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".") if eu else s


def fmt(iso, style):
    return date.fromisoformat(iso).strftime(DATE_FMT[style])


def header_fields(inv):
    l, s = inv["label"], inv["date_style"]
    fields = []
    if l["invoice_number"]:
        fields.append(("Invoice No.", l["invoice_number"]))
    fields.append(("Invoice Date", fmt(l["invoice_date"], s)))
    fields.append(("Terms", l["payment_terms"]))
    if l["due_date"]:
        fields.append(("Due Date", fmt(l["due_date"], s)))
    return fields


def total_rows(inv):
    l, eu = inv["label"], inv["eu"]
    rows = [("Subtotal", money(l["subtotal"], eu))]
    if l["tax"]:
        rows.append(("Tax", money(l["tax"], eu)))
    rows.append((f"TOTAL DUE ({l['currency']})", money(l["total"], eu)))
    return rows


# ---------- renderers ----------

def render_pdf(inv, path):
    l, v, eu = inv["label"], inv["vendor"], inv["eu"]
    c = canvas.Canvas(str(path), pagesize=letter)
    w, h = letter

    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, h - 60, v["name"])
    c.setFont("Helvetica-Bold", 22)
    c.drawRightString(w - 50, h - 60, "INVOICE")
    c.setFont("Helvetica", 10)
    c.drawString(50, h - 76, v["addr"])

    y = h - 100
    for label, value in header_fields(inv):
        c.drawRightString(w - 150, y, label + ":")
        c.drawString(w - 140, y, value)
        y -= 14

    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, h - 110, "Bill To:")
    c.setFont("Helvetica", 10)
    for i, line in enumerate(BILL_TO):
        c.drawString(50, h - 125 - 14 * i, line)

    def table_header(y):
        c.setFont("Helvetica-Bold", 10)
        c.drawString(50, y, "Description")
        c.drawRightString(360, y, "Qty")
        c.drawRightString(450, y, "Unit Price")
        c.drawRightString(w - 50, y, "Amount")
        c.line(50, y - 4, w - 50, y - 4)
        c.setFont("Helvetica", 10)
        return y - 20

    def finish_page():
        c.setFont("Helvetica", 9)
        c.drawCentredString(w / 2, 30, f"Page {c.getPageNumber()}")
        c.showPage()

    y = table_header(h - 200)
    for it in l["line_items"]:
        if y < 90:
            finish_page()
            y = table_header(h - 60)
        c.drawString(50, y, it["description"])
        c.drawRightString(360, y, str(it["quantity"]))
        c.drawRightString(450, y, money(it["unit_price"], eu))
        c.drawRightString(w - 50, y, money(it["amount"], eu))
        y -= 16

    if y < 110:
        finish_page()
        y = h - 60
    y -= 10
    for label, val in total_rows(inv):
        c.drawRightString(450, y, label)
        c.drawRightString(w - 50, y, val)
        y -= 16
    finish_page()
    c.save()


def get_font(size, bold=False):
    names = ["arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold else ["arial.ttf", "DejaVuSans.ttf"]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_scan(inv, path, rng, handwritten=False):
    l, v, eu = inv["label"], inv["vendor"], inv["eu"]
    img = Image.new("RGB", (1700, 2200), "white")
    d = ImageDraw.Draw(img)
    big, mid, small = get_font(54, True), get_font(34, True), get_font(30)

    def right(xr, y, text, font):
        d.text((xr - d.textlength(text, font=font), y), text, font=font, fill="black")

    d.text((100, 100), v["name"], font=big, fill="black")
    d.text((100, 175), v["addr"], font=small, fill="black")
    right(1600, 100, "INVOICE", big)

    y = 260
    for label, value in header_fields(inv):
        d.text((1000, y), label + ":", font=small, fill="black")
        d.text((1250, y), value, font=small, fill="black")
        y += 44
    d.text((100, 260), "Bill To:", font=mid, fill="black")
    for i, line in enumerate(BILL_TO):
        d.text((100, 305 + 40 * i), line, font=small, fill="black")

    y = 560
    d.text((100, y), "Description", font=mid, fill="black")
    right(1100, y, "Qty", mid)
    right(1350, y, "Unit Price", mid)
    right(1600, y, "Amount", mid)
    d.line([(100, y + 45), (1600, y + 45)], fill="black", width=3)
    y += 65
    for it in l["line_items"]:
        d.text((100, y), it["description"], font=small, fill="black")
        right(1100, y, str(it["quantity"]), small)
        right(1350, y, money(it["unit_price"], eu), small)
        right(1600, y, money(it["amount"], eu), small)
        y += 48
    table_end = y
    y += 30
    for label, val in total_rows(inv):
        right(1350, y, label, small)
        right(1600, y, val, small)
        y += 44

    if handwritten:
        note = rng.choice(["paid 3/14 ck #4471", "approved - M.R.", "rcvd short - see PO 8812", "DISPUTED qty!!"])
        layer = Image.new("RGBA", (700, 120), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((10, 30), note, font=get_font(44), fill=(20, 40, 170, 255))
        layer = layer.rotate(rng.uniform(-12, 12), expand=True)
        img.paste(layer, (rng.randint(100, 400), table_end - 90), layer)

    # Simulate a bad scan: grayscale, skew, shadow, fading, blur, noise, downscale, heavy JPEG
    img = img.convert("L")
    img = img.rotate(rng.uniform(-4, 4), expand=True, fillcolor=255)

    # Uneven lighting: a dark gradient across the page, like a phone photo or a bad scanner
    w, h = img.size
    shade = Image.linear_gradient("L").resize((w, h))
    if rng.random() < 0.5:
        shade = shade.rotate(90, expand=True).resize((w, h))
    shade = shade.point(lambda p: 255 - int(p * rng.uniform(0.25, 0.45)))
    img = Image.composite(img, Image.new("L", (w, h), 0), shade)

    # Faded ink: lift the dark pixels toward gray
    img = img.point(lambda p: int(p * 0.6 + 90))

    # Blur, noise, and a low-resolution round trip
    img = img.filter(ImageFilter.GaussianBlur(rng.uniform(1.5, 2.5)))
    noise = Image.effect_noise(img.size, rng.randint(30, 50))
    img = Image.blend(img, noise, 0.2)
    scale = rng.uniform(0.5, 0.65)
    img = img.resize((int(w * scale), int(h * scale))).resize((w, h))
    img.save(path, "JPEG", quality=rng.randint(20, 35))


def render_email(inv, path, rng):
    l, v, eu = inv["label"], inv["vendor"], inv["eu"]
    num = l["invoice_number"]
    subject = f"Invoice {num} from {v['name']}" if num else f"Invoice from {v['name']}"
    slug = "".join(ch for ch in v["name"].lower() if ch.isalnum())[:20]
    sent = date.fromisoformat(l["invoice_date"]) + timedelta(days=rng.randint(0, 2))

    lines = [
        f"From: billing@{slug}.example",
        "To: ap@northwindfreight.example",
        f"Date: {sent.strftime('%a, %d %b %Y')}",
        f"Subject: {subject}",
        "",
        "Hi AP team,",
        "",
        "Please find our invoice details below.",
        "",
        f"{v['name']}",
        f"{v['addr']}",
        "",
    ]
    lines += [f"{label}: {value}" for label, value in header_fields(inv)]
    lines += ["Bill to: Northwind Freight", "", "Items:"]
    for it in l["line_items"]:
        lines.append(f"- {it['description']}: {it['quantity']} x {money(it['unit_price'], eu)} = {money(it['amount'], eu)}")
    lines.append("")
    lines += [f"{label}: {value}" for label, value in total_rows(inv)]
    lines += ["", "Please remit per the terms above. Thanks!", v["name"]]
    path.write_text("\n".join(lines), encoding="utf-8")


# ---------- plan and main ----------

def build_plan():
    plan = [("pdf", []) for _ in range(20)]
    plan += [("scan", []) for _ in range(12)]
    plan += [("email", []) for _ in range(10)]
    for i in range(3):
        plan += [
            ("pdf", ["multi_page"]),
            ("pdf", ["multi_currency"]),
            ("pdf", ["missing_due_date"]),
            ("pdf", ["odd_date_format"]),
            ("scan", ["handwritten_note"]),
            ("pdf" if i % 2 else "email", ["missing_invoice_number"]),
        ]
    return plan


def main():
    rng = random.Random(SEED)
    INVOICE_DIR.mkdir(parents=True, exist_ok=True)
    LABEL_DIR.mkdir(parents=True, exist_ok=True)

    plan = build_plan()
    rng.shuffle(plan)

    ext = {"pdf": ".pdf", "scan": ".jpg", "email": ".txt"}
    rows, counts = [], Counter()
    for n, (kind, tags) in enumerate(plan, 1):
        doc_id = f"doc_{n:03d}"
        inv = make_invoice(rng, tags)
        path = INVOICE_DIR / (doc_id + ext[kind])

        if kind == "pdf":
            render_pdf(inv, path)
        elif kind == "scan":
            render_scan(inv, path, rng, handwritten="handwritten_note" in tags)
        else:
            render_email(inv, path, rng)

        difficulty = "edge_case" if tags else ("scanned" if kind == "scan" else "clean")
        record = {
            "doc_id": doc_id,
            "source_file": f"invoices/{path.name}",
            "format": kind,
            "difficulty": difficulty,
            "tags": tags,
            "expected": inv["label"],
        }
        (LABEL_DIR / f"{doc_id}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        rows.append([doc_id, path.name, kind, difficulty, ";".join(tags)])
        counts[difficulty] += 1

    with open(ROOT / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["doc_id", "file", "format", "difficulty", "tags"])
        writer.writerows(rows)

    print(f"Generated {len(plan)} documents: {dict(counts)}")


if __name__ == "__main__":
    main()