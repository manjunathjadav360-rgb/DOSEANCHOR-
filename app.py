from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from doseanchor_core import (
    build_audit_document,
    build_findings,
    build_summary,
    parse_csv_text,
    verify_audit_document,
)

BASE_DIR = Path(__file__).parent
SAMPLE_PATH = BASE_DIR / "sample_medications.csv"

st.set_page_config(
    page_title="DOSEANCHOR | ChangeTrace",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# One shared visual system keeps every workspace section feeling connected.
st.markdown(
    """
    <style>
    :root {
        --ink: #17243b;
        --muted: #68758a;
        --line: #e4e9f1;
        --paper: #ffffff;
        --canvas: #f5f7fb;
        --accent: #2458a6;
        --accent-soft: #edf3fc;
    }

    [data-testid="stAppViewContainer"] {
        background: var(--canvas);
        color: var(--ink);
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] {
        max-width: 1240px;
        padding: 1.3rem 2.2rem 3.5rem;
    }
    [data-testid="stSidebar"] {
        background: var(--paper);
        border-right: 1px solid var(--line);
    }
    h1, h2, h3, h4 { color: var(--ink); letter-spacing: -0.025em; }
    h1 { font-size: 2rem; font-weight: 750; }
    h2 { font-size: 1.45rem; font-weight: 700; }
    h3 { font-size: 1.08rem; font-weight: 700; }
    p, li { color: #43516a; }
    [data-testid="stCaptionContainer"] p { color: var(--muted); }

    .brandbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: .2rem 0 1.05rem;
        margin-bottom: .4rem;
        border-bottom: 1px solid var(--line);
    }
    .brandlockup { display: flex; align-items: center; gap: .8rem; }
    .brandmark {
        display: grid; place-items: center;
        width: 42px; height: 42px;
        border-radius: 12px;
        background: #eaf1fc;
        color: var(--accent);
        font-size: 1.25rem;
        font-weight: 800;
    }
    .brandname {
        color: var(--ink); font-weight: 800;
        letter-spacing: .08em; font-size: .97rem;
    }
    .brandmeta {
        color: var(--muted); font-size: .76rem;
        margin-top: .12rem;
    }
    .prototype-pill {
        border: 1px solid #dce5f3;
        background: #f0f5fd;
        color: #355985;
        border-radius: 999px;
        padding: .38rem .72rem;
        font-size: .72rem;
        font-weight: 700;
        letter-spacing: .04em;
        white-space: nowrap;
    }
    .hero {
        padding: 1.45rem 1.6rem;
        margin: 1.05rem 0 1.25rem;
        border: 1px solid #dfe7f2;
        border-radius: 18px;
        background: linear-gradient(115deg, #ffffff 0%, #f1f6fd 100%);
    }
    .eyebrow {
        color: var(--accent);
        text-transform: uppercase;
        font-size: .7rem;
        letter-spacing: .12em;
        font-weight: 800;
        margin-bottom: .42rem;
    }
    .hero h1 {
        margin: 0 0 .38rem;
        font-size: 1.85rem;
        line-height: 1.18;
    }
    .hero p {
        max-width: 760px;
        margin: 0;
        color: #59677e;
        font-size: .96rem;
        line-height: 1.55;
    }
    .section-heading { margin: .35rem 0 1rem; }
    .section-heading .eyebrow { margin-bottom: .25rem; }
    .section-heading h2 { margin: 0 0 .25rem; }
    .section-heading p { margin: 0; color: var(--muted); }

    div[role="radiogroup"] {
        gap: .35rem;
        padding: .32rem;
        border: 1px solid var(--line);
        border-radius: 13px;
        background: #fff;
        width: fit-content;
        max-width: 100%;
    }
    div[role="radiogroup"] label {
        border-radius: 9px;
        padding: .42rem .85rem;
        color: #536178;
        font-weight: 650;
    }
    div[role="radiogroup"] label[data-checked="true"] {
        background: var(--accent-soft);
        color: var(--accent);
    }

    [data-testid="stMetric"] {
        background: var(--paper);
        border: 1px solid var(--line);
        border-radius: 14px;
        padding: .95rem 1.05rem;
        box-shadow: 0 2px 8px rgba(24, 43, 73, .025);
    }
    [data-testid="stMetricLabel"] { color: var(--muted); font-weight: 600; }
    [data-testid="stMetricValue"] { color: var(--ink); font-weight: 750; }
    [data-testid="stMetricDelta"] { display: none; }

    div.stButton > button, div.stDownloadButton > button {
        min-height: 2.7rem;
        border-radius: 10px;
        font-weight: 650;
        border: 1px solid #d8e0ec;
        transition: all .15s ease;
    }
    div.stButton > button[kind="primary"],
    div.stDownloadButton > button[kind="primary"] {
        background: var(--accent);
        border-color: var(--accent);
    }
    div.stButton > button:hover, div.stDownloadButton > button:hover {
        border-color: var(--accent);
    }
    [data-testid="stDataFrame"] {
        border: 1px solid var(--line);
        border-radius: 12px;
        overflow: hidden;
        background: white;
    }
    [data-testid="stFileUploader"] section {
        border: 1.5px dashed #cbd6e5;
        border-radius: 13px;
        background: #fbfcfe;
    }
    [data-testid="stAlert"] { border-radius: 11px; }
    [data-testid="stExpander"] {
        border: 1px solid var(--line);
        border-radius: 12px;
        background: white;
    }
    .step-label {
        color: var(--muted); font-size: .73rem;
        font-weight: 750; letter-spacing: .08em;
        text-transform: uppercase; margin-bottom: .3rem;
    }
    .soft-note {
        color: #647188; font-size: .83rem; line-height: 1.5;
        border-left: 3px solid #b7c9e4;
        padding: .15rem 0 .15rem .75rem;
    }
    .footerline {
        border-top: 1px solid var(--line);
        margin-top: 2.1rem; padding-top: .9rem;
        color: #7a8698; font-size: .75rem;
    }
    @media (max-width: 760px) {
        [data-testid="stMainBlockContainer"] { padding: 1rem 1rem 2.5rem; }
        .brandmeta { display: none; }
        .hero { padding: 1.15rem; }
        .hero h1 { font-size: 1.55rem; }
        div[role="radiogroup"] { width: 100%; }
        div[role="radiogroup"] label { padding: .38rem .5rem; font-size: .83rem; }
        .prototype-pill { font-size: .62rem; padding: .32rem .5rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def records_for_display(records: list[dict[str, Any]]) -> pd.DataFrame:
    frame = pd.DataFrame(records)
    return frame.rename(
        columns={
            "_row_number": "CSV line",
            "_source_file": "Source file",
            "case_ref": "Case reference",
            "medicine_name": "Medicine label",
            "strength": "Strength",
            "date": "Record date",
            "source": "Record source",
        }
    )


def findings_for_display(findings: list[dict[str, Any]]) -> pd.DataFrame:
    frame = pd.DataFrame(findings)
    if "related_records" in frame.columns:

        def format_locations(items: Any) -> str:
            if not isinstance(items, list):
                return ""
            return "; ".join(
                f"{item.get('source_file', 'Not supplied')} · line "
                f"{item.get('row_number', '?')} · {item.get('source', 'Not supplied')} "
                f"· {item.get('strength', 'Not supplied')}"
                for item in items
            )

        frame["related_records"] = frame["related_records"].apply(format_locations)

    return frame.rename(
        columns={
            "finding_id": "Finding ID",
            "type": "Finding type",
            "review_level": "Review status",
            "message": "Review note",
            "row_number": "CSV line",
            "source_file": "Source file",
            "source": "Record source",
            "case_ref": "Case reference",
            "medicine_name": "Medicine label",
            "field": "Missing field",
            "strengths": "Recorded strengths",
            "sources": "Record sources",
            "related_records": "Related source rows",
        }
    )


def load_sample_records() -> list[dict[str, Any]]:
    _, rows = parse_csv_text(SAMPLE_PATH.read_text(encoding="utf-8"))
    for row in rows:
        row["_source_file"] = SAMPLE_PATH.name
    return rows


def section_heading(eyebrow: str, heading: str, description: str) -> None:
    st.markdown(
        f"""
        <div class="section-heading">
            <div class="eyebrow">{eyebrow}</div>
            <h2>{heading}</h2>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


for key, default in (("records", []), ("findings", []), ("reviewed", False)):
    if key not in st.session_state:
        st.session_state[key] = default

# Consistent product header and navigation across all three workspaces.
st.markdown(
    """
    <div class="brandbar">
        <div class="brandlockup">
            <div class="brandmark">D</div>
            <div>
                <div class="brandname">DOSEANCHOR</div>
                <div class="brandmeta">ChangeTrace · Medication transition review</div>
            </div>
        </div>
        <div class="prototype-pill">PROTOTYPE · SYNTHETIC DATA</div>
    </div>
    <div class="hero">
        <div class="eyebrow">Medication review workspace</div>
        <h1>Every medication change, accounted for.</h1>
        <p>
            Bring supplied medication-record CSVs into one review space,
            inspect configured differences, and keep a traceable export of the review.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

page = st.radio(
    "Workspace navigation",
    ["Overview", "Reconciliation", "Audit & integrity"],
    horizontal=True,
    label_visibility="collapsed",
)

if page == "Overview":
    section_heading(
        "01 · Workspace",
        "Overview",
        "A single place to understand the records you have loaded and the review status.",
    )

    summary = build_summary(st.session_state.records, st.session_state.findings)
    metric_cols = st.columns(3)
    metric_cols[0].metric("Records loaded", summary["records_reviewed"])
    metric_cols[1].metric("Review findings", summary["findings_total"])
    metric_cols[2].metric(
        "Review status",
        "Reviewed" if st.session_state.reviewed else "Not reviewed",
    )

    left, right = st.columns([1.45, 1], gap="large")
    with left:
        st.markdown("### What ChangeTrace checks")
        st.markdown(
            """
            - Blank case references, medicine labels, strengths and record dates.
            - Different strengths for the same exact medicine label within the same case reference.
            - Findings connected to source-file and CSV-row information.
            """
        )
        st.markdown(
            '<div class="soft-note">The prototype does not infer brand/generic equivalence, '
            'identify active-ingredient overlaps, decide whether a medicine should continue, '
            'or provide treatment advice.</div>',
            unsafe_allow_html=True,
        )
    with right:
        with st.container(border=True):
            st.markdown("### Start with sample records")
            st.caption(
                "Load the included synthetic dataset to explore the review flow without "
                "uploading your own file."
            )
            if st.button("Load synthetic sample records", type="primary", use_container_width=True):
                st.session_state.records = load_sample_records()
                st.session_state.findings = []
                st.session_state.reviewed = False
                st.success(
                    f"Loaded {len(st.session_state.records)} synthetic rows. "
                    "Open Reconciliation to run the review."
                )
            st.caption("You can also upload your own CSV files in Reconciliation.")

    if st.session_state.records:
        st.markdown("### Loaded source records")
        st.dataframe(
            records_for_display(st.session_state.records),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No records loaded yet. Start with the synthetic sample or open Reconciliation to upload CSV files.")

elif page == "Reconciliation":
    section_heading(
        "02 · Review",
        "Medication reconciliation",
        "Upload records, run the configured checks, then inspect the source-linked findings.",
    )

    step_cols = st.columns(3)
    for col, number, label, detail in [
        (step_cols[0], "STEP 1", "Add records", "Upload one or more CSV files."),
        (step_cols[1], "STEP 2", "Run review", "Validate the files and compare configured fields."),
        (step_cols[2], "STEP 3", "Inspect findings", "Trace each flag back to its source row."),
    ]:
        with col:
            with st.container(border=True):
                st.markdown(f'<div class="step-label">{number}</div>', unsafe_allow_html=True)
                st.markdown(f"**{label}**")
                st.caption(detail)

    with st.expander("Required CSV format"):
        st.caption("The required column names are case-sensitive. One record per row.")
        st.code(
            "case_ref,medicine_name,strength,date,source\n"
            "DEMO-001,Amlodipine,5 mg,2026-12-20,Discharge summary",
            language="csv",
        )
        st.caption(
            "Use a non-identifying case_ref to keep different cases separate. "
            "Optional columns such as dose, frequency and route are retained but not clinically interpreted."
        )

    uploads = st.file_uploader(
        "Choose medication-record CSV file(s)",
        type=["csv"],
        accept_multiple_files=True,
        help="You can select multiple source files for one review.",
    )

    button_left, button_right = st.columns([1, 1])
    with button_left:
        load_sample = st.button("Use synthetic sample", use_container_width=True)
    with button_right:
        run_review = st.button(
            "Run review",
            type="primary",
            use_container_width=True,
            disabled=(not uploads and not st.session_state.records and not load_sample),
        )

    if load_sample:
        st.session_state.records = load_sample_records()
        st.session_state.findings = []
        st.session_state.reviewed = False
        st.success("Synthetic sample loaded. Select Run review to generate findings.")

    if run_review:
        combined: list[dict[str, Any]] = []
        errors: list[str] = []

        if uploads:
            for uploaded in uploads:
                try:
                    _, parsed = parse_csv_text(uploaded.getvalue().decode("utf-8-sig"))
                    for row in parsed:
                        row["_source_file"] = uploaded.name
                    combined.extend(parsed)
                except (UnicodeDecodeError, ValueError) as exc:
                    errors.append(f"{uploaded.name}: {exc}")
        else:
            combined = list(st.session_state.records)

        if errors:
            for error in errors:
                st.error(error)
            st.warning(
                "No new review was run because at least one selected file was invalid. "
                "Correct the file(s) and run the review again; valid files are not reviewed on their own."
            )
        elif combined:
            st.session_state.records = combined
            st.session_state.findings = build_findings(combined)
            st.session_state.reviewed = True
            st.success(
                f"Review completed for {len(combined)} row(s). "
                "Review flags are not clinical conclusions."
            )
        else:
            st.warning("Load sample data or upload at least one valid CSV file.")

    if st.session_state.records:
        st.markdown("### Source records")
        st.dataframe(
            records_for_display(st.session_state.records),
            use_container_width=True,
            hide_index=True,
        )

    if st.session_state.reviewed:
        summary = build_summary(st.session_state.records, st.session_state.findings)
        st.markdown("### Review results")
        result_cols = st.columns(4)
        result_cols[0].metric("Rows reviewed", summary["records_reviewed"])
        result_cols[1].metric("Findings", summary["findings_total"])
        result_cols[2].metric(
            "Blank key fields",
            summary["missing_case_references"]
            + summary["missing_medicine_labels"]
            + summary["missing_strengths"]
            + summary["missing_dates"],
        )
        result_cols[3].metric("Strength differences", summary["strength_differences"])

        if st.session_state.findings:
            st.markdown("#### Findings requiring human review")
            st.dataframe(
                findings_for_display(st.session_state.findings),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success(
                "No configured review flags were found. "
                "This does not establish medication safety or completeness."
            )

elif page == "Audit & integrity":
    section_heading(
        "03 · Record keeping",
        "Audit & integrity",
        "Export the review outputs and check whether an exported JSON payload has changed.",
    )

    if not st.session_state.reviewed:
        st.info("Run a reconciliation review before creating an audit export.")
    else:
        doc = build_audit_document(st.session_state.records, st.session_state.findings)
        audit_bytes = json.dumps(doc, indent=2, ensure_ascii=False).encode("utf-8")

        buffer = io.StringIO()
        columns = sorted({key for row in st.session_state.records for key in row})
        writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(st.session_state.records)

        export_left, export_right = st.columns(2, gap="large")
        with export_left:
            with st.container(border=True):
                st.markdown("### ChangeTrace audit")
                st.caption("Structured review findings with the recorded integrity digest.")
                st.download_button(
                    "Download audit JSON",
                    audit_bytes,
                    file_name="doseanchor_changetrace_audit.json",
                    mime="application/json",
                    type="primary",
                    use_container_width=True,
                )
        with export_right:
            with st.container(border=True):
                st.markdown("### Source records")
                st.caption("A CSV copy of the records used in this review.")
                st.download_button(
                    "Download source rows CSV",
                    buffer.getvalue().encode("utf-8"),
                    file_name="doseanchor_source_rows.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

        with st.expander("View SHA-256 digest"):
            st.code(doc["integrity"]["digest"], language="text")

        st.caption(
            "SHA-256 detects changes to the exported JSON payload; it does not verify "
            "clinical correctness, source authenticity or completeness."
        )

    st.markdown("---")
    st.markdown("### Verify an exported audit file")
    st.caption("Choose a DOSEANCHOR audit JSON file to check its recorded digest.")
    uploaded_audit = st.file_uploader(
        "Choose audit JSON file",
        type=["json"],
        key="audit_verify_upload",
    )
    if uploaded_audit is not None:
        try:
            audit_doc = json.loads(uploaded_audit.getvalue().decode("utf-8"))
            if verify_audit_document(audit_doc):
                st.success("Integrity check passed: the JSON payload matches its recorded SHA-256 digest.")
            else:
                st.error("Integrity check failed: payload mismatch or unsupported file structure.")
        except (UnicodeDecodeError, json.JSONDecodeError):
            st.error("The selected file is not valid UTF-8 JSON.")

st.markdown(
    """
    <div class="footerline">
        DOSEANCHOR · ChangeTrace &nbsp;|&nbsp; Prototype with synthetic data only
        &nbsp;|&nbsp; Not for clinical use
    </div>
    """,
    unsafe_allow_html=True,
)
