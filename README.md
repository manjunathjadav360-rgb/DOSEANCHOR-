# DOSEANCHOR — ChangeTrace

**Every medication change, accounted for.**

DOSEANCHOR is a Streamlit prototype for reviewing medication-record CSV files. It flags blank medicine labels, strengths and dates, and flags different recorded strengths when the same exact medicine label appears across supplied records. It exports the source rows and a structured JSON review record.

## Current prototype scope

- Upload one or more CSV files with the required columns `medicine_name`, `strength`, `date`, and `source`.
- Review blank medicine labels, strengths, and dates.
- Compare strengths only when medicine labels match exactly after trimming extra spaces and ignoring letter case.
- Retain source and row context with findings.
- Export source rows as CSV and a ChangeTrace audit document as JSON.
- Verify whether the exported JSON payload still matches its recorded SHA-256 digest.

## Important limitations

This is a demonstration prototype using synthetic sample data. It is not clinically validated and is **not for clinical use**. Findings are review flags, not clinical conclusions. DOSEANCHOR does not determine whether a medicine should be started, stopped, continued, or changed. It does not match brand and generic names, infer active-ingredient equivalence, detect ingredient overlaps, connect to ABDM or hospital systems, or authenticate source records. SHA-256 only helps detect later changes to the exported JSON payload; it does not prove that the data is correct or authentic. A qualified healthcare professional must independently review source records and every finding.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit. The app starts with an Overview page; load the synthetic sample or upload CSV files from Reconciliation.

## CSV format

```csv
medicine_name,strength,date,source,dose,frequency,route
Amlodipine,5 mg,2026-12-20,Home medication list,1 tablet,Once daily,Oral
```

Only the first four columns are required. Additional columns are retained in the exported source rows but are not clinically interpreted.

## Tests

The rule engine uses Python's standard library and can be tested without installing Streamlit:

```bash
python -m unittest discover -s tests -v
```

## Project structure

- `app.py` — Streamlit user interface
- `doseanchor_core.py` — CSV checks, review rules, audit JSON and digest verification
- `sample_medications.csv` — synthetic demo data
- `tests/` — unit tests for the review and integrity functions
- `.github/workflows/tests.yml` — automated test workflow

Built for OpenVerse '26. Team: Harry Potter. Lead: Manjunath Jadav. Marwadi University, Rajkot, Gujarat.
