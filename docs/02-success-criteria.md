\# Success Criteria



> Fictional engagement. Targets are proposed to the client at kickoff and may be revised after the baseline eval.



\*\*Prepared by:\*\* Atharva Deshpande

\*\*Date:\*\* 12/17/2026

\*\*Status:\*\* Draft, pending client sign-off



\## 1. Baseline (from discovery)



| Metric | Today |

|---|---|

| Manual entry time per invoice | \~6 minutes |

| Weekly manual effort | \~40 hours (400 invoices) |

| Entry error rate | \~3 to 4% |

| Second-person spot check | \~1 in 10 entries |



\## 2. Quality targets (measured on the golden set)



| Field | Target accuracy | Why this target |

|---|---|---|

| Total amount | >= 98% | Wrong amounts cause overpayment or disputes |

| Due date | >= 95% | Wrong dates cause late fees |

| Vendor name | >= 97% | Wrong vendor sends payment to the wrong place |

| Invoice number | >= 95% | Needed for duplicate detection and audit |

| Invoice date | >= 95% | Drives payment terms |

| Currency | >= 99% | Wrong currency means wrong payment value |

| Line items (row-level F1) | >= 90% | Lower priority, since the total is the payment driver |



\*\*Schema validity rate:\*\* >= 99% of outputs parse into the Pydantic schema without manual repair.



\## 3. Automation and routing targets



\- \*\*Auto-approve rate:\*\* At least 50% of invoices are auto-approved without human review.

\- \*\*Auto-approve accuracy:\*\* Among auto-approved invoices, >= 99% have every key field correct (amount, due date, vendor).

\- \*\*Human review routing:\*\* Any invoice below the confidence threshold goes to review. The threshold is configurable and chosen from eval data.

\- \*\*No automatic payment.\*\* Approval only updates the AP record.



\## 4. Performance and cost targets



| Metric | Target |

|---|---|

| Cost per document | <= $0.02 |

| Latency (p50) | <= 10 seconds |

| Latency (p95) | <= 30 seconds |



\## 5. Efficiency target (review time)



\- \*\*Goal:\*\* Cut average handling time per invoice by at least 60%, from \~6 minutes to \~2.4 minutes or less.

\- \*\*How it's estimated:\*\* There are no real users in this simulation, so handling time is modeled, not observed. The model uses these assumptions:

&#x20; - Auto-approved invoices take 0 minutes of clerk time.

&#x20; - A reviewed invoice with no corrections takes \~1 minute.

&#x20; - Each corrected field adds \~0.5 minutes.

\- These assumptions are stated openly and the result is reported as an estimate.



\## 6. Robustness targets



\- Accuracy on the scanned/low-quality slice is >= 85% (lower than the overall target, but reported separately).

\- Edge cases (multi-currency, missing fields, odd date formats) are each reported as their own slice.

\- No slice is hidden inside the overall average.



\## 7. Compliance and operational requirements (pass/fail)



\- \[ ] No invoice data leaves the client's AWS account

\- \[ ] Model provider is swappable through configuration

\- \[ ] Every correction is logged (field, original value, new value, timestamp)

\- \[ ] Secrets are stored in a secrets manager, not in code

\- \[ ] A handoff runbook exists



\## 8. How each target is measured



\- \*\*Golden set:\*\* 50 to 100 hand-labeled invoices with difficulty tags (clean, scanned, edge case).

\- \*\*Field match rules:\*\* Amounts match exactly after normalization. Dates match after conversion to ISO format. Vendor names match after case and punctuation normalization.

\- \*\*Eval harness:\*\* Reports per-field accuracy, schema validity, latency, and cost per document. It runs on every prompt or model change.

\- \*\*CI gate:\*\* A pull request fails if key-field accuracy drops below the agreed threshold.



\## 9. Definition of done for the engagement



The project is successful if:

1\. The quality targets in section 2 are met on the golden set.

2\. The auto-approve targets in section 3 are met.

3\. Cost and latency targets in section 4 are met.

4\. The compliance items in section 7 are checked off.

5\. The client team has a runbook and can operate the system without the engineer.



\## 10. Open questions for the client



\- Are these accuracy thresholds acceptable, or is any field more critical?

\- What is the cost of one wrong auto-approved invoice versus one unnecessary review?

\- Who signs off that the targets have been met?

