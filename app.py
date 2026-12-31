from __future__ import annotations
import csv
import io
import json
from pathlib import Path
import pandas as pd
import streamlit as st
from doseanchor_core import build_audit_document, build_findings, build_summary, parse_csv_text, verify_audit_document

BASE_DIR = Path(__file__).parent
SAMPLE_PATH = BASE_DIR / "sample_medications.csv"
st.set_page_config(page_title="DOSEANCHOR | ChangeTrace", page_icon="🧭", layout="wide")
st.markdown("""<style>.block-container{padding-top:2rem;padding-bottom:2rem;max-width:1180px}.hero{padding:1.3rem 1.5rem;border:1px solid rgba(128,128,128,.28);border-radius:14px;margin-bottom:1rem}.muted{color:#777;font-size:.92rem}</style>""", unsafe_allow_html=True)
for key, default in (("records", []), ("findings", []), ("reviewed", False)):
    if key not in st.session_state:
        st.session_state[key] = default

st.title("DOSEANCHOR")
st.caption("Medication transition review prototype · ChangeTrace")
st.markdown('<div class="hero"><h3>Every medication change, accounted for.</h3><p class="muted">Compare supplied medication-record CSVs within the same non-identifying case reference, flag selected differences, and export a review trail.</p></div>', unsafe_allow_html=True)
page = st.sidebar.radio("Workspace", ["Overview", "Reconciliation", "Audit & integrity"])
st.sidebar.caption("Prototype · Synthetic data only")
st.sidebar.markdown("---")
st.sidebar.caption("Not for clinical use. A qualified healthcare professional must review source records and all findings.")

if page == "Overview":
    st.subheader("Workspace overview")
    a,b,c = st.columns(3)
    a.metric("Records loaded", len(st.session_state.records))
    b.metric("Review findings", len(st.session_state.findings))
    c.metric("Status", "Reviewed" if st.session_state.reviewed else "Not reviewed")
    st.markdown("**What this prototype checks**")
    st.write("- Blank case references, medicine labels, strengths, and record dates.")
    st.write("- Different strengths for the same exact medicine label within the same case reference.")
    st.write("- Findings linked to row and source information.")
    st.info("It does not infer brand/generic equivalence, identify active-ingredient overlaps, decide whether a medicine should continue, or provide treatment advice.")
    if st.button("Load synthetic sample records", type="primary"):
        _, rows = parse_csv_text(SAMPLE_PATH.read_text(encoding="utf-8"))
        for n,row in enumerate(rows, start=2):
            row["_row_number"] = n
            row["_source_file"] = SAMPLE_PATH.name
        st.session_state.records, st.session_state.findings, st.session_state.reviewed = rows, [], False
        st.success(f"Loaded {len(rows)} synthetic rows. Open Reconciliation to review them.")
    if st.session_state.records:
        st.dataframe(pd.DataFrame(st.session_state.records), use_container_width=True, hide_index=True)

elif page == "Reconciliation":
    st.subheader("Medication record reconciliation")
    st.caption("Upload one or more CSV files using the required column names shown below.")
    st.code("case_ref,medicine_name,strength,date,source\nDEMO-001,Amlodipine,5 mg,2026-12-20,Discharge summary", language="csv")
    st.caption("Use a non-identifying case_ref to keep different cases separate. Optional columns such as dose, frequency, and route are retained but not clinically interpreted.")
    uploads = st.file_uploader("Upload medication-record CSV file(s)", type=["csv"], accept_multiple_files=True)
    left,right = st.columns(2)
    load_sample = left.button("Use synthetic sample instead")
    run_review = right.button("Run review", type="primary", disabled=(not uploads and not st.session_state.records and not load_sample))
    if load_sample:
        _, rows = parse_csv_text(SAMPLE_PATH.read_text(encoding="utf-8"))
        for n,row in enumerate(rows, start=2):
            row["_row_number"] = n
            row["_source_file"] = SAMPLE_PATH.name
        st.session_state.records, st.session_state.findings, st.session_state.reviewed = rows, [], False
        st.success("Synthetic sample loaded. Select Run review to generate findings.")
    if run_review:
        combined, errors = [], []
        if uploads:
            for uploaded in uploads:
                try:
                    _, parsed = parse_csv_text(uploaded.getvalue().decode("utf-8-sig"))
                    for n,row in enumerate(parsed, start=2):
                        row["_row_number"] = n
                        row["_source_file"] = uploaded.name
                    combined.extend(parsed)
                except (UnicodeDecodeError, ValueError) as exc:
                    errors.append(f"{uploaded.name}: {exc}")
        else:
            combined = list(st.session_state.records)
        for error in errors:
            st.error(error)
        if combined:
            st.session_state.records = combined
            st.session_state.findings = build_findings(combined)
            st.session_state.reviewed = True
            st.success(f"Review completed for {len(combined)} row(s). Review flags are not clinical conclusions.")
        elif not errors:
            st.warning("Load sample data or upload at least one valid CSV file.")
    if st.session_state.records:
        st.markdown("**Source records**")
        st.dataframe(pd.DataFrame(st.session_state.records), use_container_width=True, hide_index=True)
    if st.session_state.reviewed:
        summary = build_summary(st.session_state.records, st.session_state.findings)
        st.markdown("**Review summary**")
        cols = st.columns(4)
        cols[0].metric("Rows", summary["records_reviewed"])
        cols[1].metric("Findings", summary["findings_total"])
        cols[2].metric("Blank key fields", summary["missing_case_references"] + summary["missing_medicine_labels"] + summary["missing_strengths"] + summary["missing_dates"])
        cols[3].metric("Strength differences", summary["strength_differences"])
        if st.session_state.findings:
            st.markdown("**Findings requiring human review**")
            st.dataframe(pd.DataFrame(st.session_state.findings), use_container_width=True, hide_index=True)
        else:
            st.success("No configured review flags were found. This does not establish medication safety or completeness.")

elif page == "Audit & integrity":
    st.subheader("Audit export")
    if not st.session_state.reviewed:
        st.info("Run a reconciliation review first.")
    else:
        doc = build_audit_document(st.session_state.records, st.session_state.findings)
        audit_bytes = json.dumps(doc, indent=2, ensure_ascii=False).encode("utf-8")
        st.download_button("Download ChangeTrace audit JSON", audit_bytes, file_name="doseanchor_changetrace_audit.json", mime="application/json", type="primary")
        buffer = io.StringIO()
        columns = sorted({key for row in st.session_state.records for key in row})
        writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(st.session_state.records)
        st.download_button("Download source rows CSV", buffer.getvalue().encode("utf-8"), file_name="doseanchor_source_rows.csv", mime="text/csv")
        st.caption("SHA-256 detects changes to the exported JSON payload; it does not verify clinical correctness, source authenticity, or completeness.")
        st.code(doc["integrity"]["digest"], language="text")
    st.markdown("---")
    st.markdown("**Verify an exported ChangeTrace JSON file**")
    uploaded_audit = st.file_uploader("Choose a DOSEANCHOR audit JSON file", type=["json"], key="audit_verify_upload")
    if uploaded_audit is not None:
        try:
            doc = json.loads(uploaded_audit.getvalue().decode("utf-8"))
            if verify_audit_document(doc):
                st.success("Integrity check passed: JSON payload matches its recorded SHA-256 digest.")
            else:
                st.error("Integrity check failed: payload mismatch or unsupported file structure.")
        except (UnicodeDecodeError, json.JSONDecodeError):
            st.error("The selected file is not valid UTF-8 JSON.")
