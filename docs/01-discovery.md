\# Client Discovery Notes



> Fictional engagement. Northwind Freight is an invented company, and all numbers are assumptions made for this project.



\*\*Prepared by:\*\* Atharva Deshpande

\*\*Date:\*\* 12/17/2026

\*\*Status:\*\* Draft, pending kickoff call



\## 1. Client Profile



\- \*\*Company:\*\* Northwind Freight, a regional logistics and freight brokerage

\- \*\*Size:\*\* \~200 employees, 3 people on the accounts payable (AP) ops team

\- \*\*Volume:\*\* \~400 vendor invoices per week (\~1,700 per month)

\- \*\*Vendors:\*\* \~250 active vendors (carriers, fuel suppliers, warehouse partners, maintenance shops)



\## 2. Current Workflow



1\. Invoices arrive by email (mostly PDF attachments), plus some scanned paper invoices and a few invoices pasted into the email body.

2\. An AP clerk opens each one and reads it manually.

3\. The clerk types vendor, invoice number, dates, currency, total, and line items into the internal AP system (backed by Postgres).

4\. A second person spot-checks roughly 1 in 10 entries.

5\. Approved entries are queued for payment.



\*\*Estimated effort:\*\* \~6 minutes per invoice x 400 per week = \~40 hours per week of manual entry.



\## 3. Pain Points



\- \*\*Time:\*\* Roughly one full-time employee's week goes to data entry.

\- \*\*Errors:\*\* Estimated 3 to 4% of entries contain a wrong amount, date, or vendor. Most are caught late.

\- \*\*Late fees:\*\* Mistyped due dates have caused late payment penalties.

\- \*\*Backlog:\*\* Invoice backlog builds up at month-end.

\- \*\*Morale:\*\* The AP team finds the work repetitive and wants to spend time on exceptions and vendor disputes.



\## 4. Constraints



\- \*\*Data residency:\*\* No invoice data may leave the client's AWS account.

\- \*\*Vendor approval:\*\* Any LLM provider must be approved by their security team, so the design should keep the model provider swappable.

\- \*\*Human in the loop:\*\* AP must be able to review and override every extraction. No payment may be triggered automatically.

\- \*\*Auditability:\*\* Every change to an extracted value must be logged (who, what, when).

\- \*\*Existing systems:\*\* Output must fit their current Postgres-based AP system without a rebuild.

\- \*\*Team skills:\*\* The ops team is non-technical, so the UI must be simple and need no training.

\- \*\*Budget:\*\* Target of a few cents per invoice or less.



\## 5. Document Landscape (what the system will see)



\- Clean, digitally generated PDFs

\- Scanned or photographed paper invoices (low quality, skewed)

\- Invoices pasted into email bodies

\- Multi-page invoices with long line-item tables

\- Multi-currency invoices (USD, CAD, EUR, MXN)

\- Inconsistent date formats (MM/DD/YYYY, DD/MM/YYYY, "Jan 5, 2026")

\- Missing fields (no invoice number, no due date, only payment terms like "Net 30")

\- Handwritten notes or stamps over printed text



\## 6. Initial Scope (to be confirmed)



\*\*In scope\*\*

\- One document type: vendor invoices

\- Extract vendor, invoice number, invoice date, due date, currency, total, and line items

\- Review UI with correction logging

\- Confidence-based routing between auto-approve and human review



\*\*Out of scope for now\*\*

\- Purchase orders, bills of lading, and other document types

\- Automatic payment

\- Vendor onboarding or matching against purchase orders



\## 7. Questions for the Client



\*\*Workflow and volume\*\*

1\. What share of invoices arrive as PDFs, scans, or email text today?

2\. How does volume vary across the week and at month-end?

3\. Which fields do clerks enter today, and which ones matter most?



\*\*Quality and risk\*\*

4\. What happens today when a field is wrong, and how costly is a mistake?

5\. Which errors hurt the most (amount, due date, vendor)?

6\. What does a "bad" invoice look like? Can you share 20 anonymized examples?

7\. What accuracy would you need before trusting auto-approval for some invoices?



\*\*Systems and data\*\*

8\. What is the schema of the AP system, and how do we write into it?

9\. Are there existing vendor master data or lists we can match against?

10\. How are invoices stored today, and for how long (retention policy)?



\*\*Security and compliance\*\*

11\. Which LLM providers, if any, are pre-approved? Can we use a model hosted inside your AWS account?

12\. What audit and logging requirements apply?

13\. Who signs off on security review, and how long does it usually take?



\*\*Adoption and success\*\*

14\. What would make the AP team trust this enough to use it daily?

15\. How do you measure success: time saved, error rate, late fees avoided?

16\. Who is the day-to-day contact, and who owns the final decision?



\## 8. Assumptions (to validate)



\- Invoices are in English.

\- Roughly 80% of invoices are digital PDFs and 20% are scans.

\- Average invoice has 1 to 15 line items.

\- A pilot can run on a sample of historical invoices before touching live data.



\## 9. Risks



\- Scanned and handwritten documents may drop accuracy below the target.

\- Client security review could limit which models are usable.

\- Ambiguous fields (for example, which date is the due date) may need business rules from the client.



\## 10. Next Steps



1\. Confirm scope and success metrics (see `02-success-criteria.md`).

2\. Obtain a sample set of anonymized invoices.

3\. Build a baseline extraction and measure it.

