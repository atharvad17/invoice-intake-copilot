\# Data



All documents here are synthetic and fictional. No real companies, people, or invoices are used.



\- `generate\_invoices.py`: generates the dataset (fixed seed, reproducible)

\- `invoices/`: generated documents (clean PDFs, scanned images, email bodies, edge cases)

\- `golden\_draft/`: draft labels produced by the generator, to be verified and promoted to `golden/`

\- `manifest.csv`: index of all documents with format, difficulty, and tags



Regenerate with:



&#x20;   pip install -r data/requirements.txt

&#x20;   python data/generate\_invoices.py



\## Labeling conventions (draft)



\- Dates are ISO format (YYYY-MM-DD).

\- `due\_date` is null when the document only states payment terms (e.g. "Net 30"). We do not calculate it.

\- `invoice\_number` is null when the document shows none.

\- Amounts are numbers without currency symbols or thousands separators.

## Exclusions

The golden set has 59 documents, not 60. `doc_018` (a scanned invoice) was excluded because <field> could not be read by a human reviewer. Labels must be verifiable, so it was left out rather than guessed. Details are in `unreadable.txt`.