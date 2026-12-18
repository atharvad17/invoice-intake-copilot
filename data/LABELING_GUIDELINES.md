\# Labeling Guidelines



Rules for turning an invoice into a ground-truth label. The goal is that two different people labeling the same document would produce the same JSON.



\## Schema



| Field | Type | Scored | Notes |

|---|---|---|---|

| vendor\_name | string | yes (key) | The company that issued the invoice |

| invoice\_number | string or null | yes (key) | |

| invoice\_date | YYYY-MM-DD | yes (key) | |

| due\_date | YYYY-MM-DD or null | yes (key) | |

| currency | ISO code (USD, CAD, EUR, MXN) | yes (key) | |

| total | number | yes (key) | Grand total due, including tax |

| payment\_terms | string | secondary | e.g. "Net 30" |

| subtotal | number | secondary | |

| tax | number | secondary | 0 if no tax line |

| line\_items | list | secondary | Scored by row-level F1 |



\## Rules



1\. \*\*Vendor\*\* is the issuer in the header, never the "Bill To" company (Northwind Freight). Copy the spelling as printed.

2\. \*\*Invoice number\*\*: copy exactly as printed. If none is shown, use `null`. Never invent or infer one.

3\. \*\*Dates\*\* are always stored as ISO (YYYY-MM-DD), whatever format the document uses.

4\. \*\*Due date\*\*: use the printed due date. If the document only states terms ("Net 30"), use `null`. Never calculate it.

5\. \*\*Ambiguous dates\*\* (for example 05/01/2026): use evidence in this order:

&#x20;  1. A day greater than 12 in any date on the document.

&#x20;  2. Invoice date + payment terms = due date. Test both readings and keep the one that works.

&#x20;  3. Vendor country (European vendors write day first).

&#x20;  4. If still unclear, pick the most likely reading and write it in the review note.

6\. \*\*Currency\*\*: ISO code, taken from the "TOTAL DUE (XXX)" label.

7\. \*\*Amounts\*\* are plain numbers with no symbols or thousands separators. Convert European format: `1.234,56` becomes `1234.56`.

8\. \*\*Total\*\* is the final amount due, including tax. It is not the subtotal.

9\. \*\*Line items\*\*: one entry per table row, across all pages, with description, quantity, unit\_price, and amount as printed.

10\. \*\*Handwritten notes and stamps\*\* are not data. Never let them change a label, even if they contradict the printed text.

11\. \*\*Unreadable values\*\*: if you cannot read a value as a human, the document is unfair. Do not guess. Flag it and fix the document.



\## Difficulty tags



\- `clean`: digital PDF or email, no special problems

\- `scanned`: degraded image with no other issue

\- `edge\_case`: anything tagged multi-page, multi-currency, missing field, odd date format, or handwritten note



\## Integrity rules



\- Labels are never changed to make a model score better.

\- Any change after verification gets its own commit with the reason in the message.

