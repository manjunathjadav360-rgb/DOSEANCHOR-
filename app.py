from __future__ import annotations

import csv
import hashlib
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

# Restrained styling: clear hierarchy, quiet surfaces, and high-contrast controls.
st.markdown(
    """
    <style>
    :root {
        --ink: #172b2a;
        --muted: #637574;
        --line: #dce6e3;
        --surface: #ffffff;
        --canvas: #f5f8f7;
        --primary: #176b63;
        --primary-dark: #10574f;
        --primary-soft: #e8f3f1;
    }

    [data-testid="stAppViewContainer"] {
        background: var(--canvas);
        color: var(--ink);
    }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] {
        max-width: 1160px;
        padding: 1.35rem 2rem 3rem;
    }
    [data-testid="stSidebar"] {
        background: var(--surface);
        border-right: 1px solid var(--line);
    }

    h1, h2, h3, h4 {
        color: var(--ink);
        letter-spacing: -0.025em;
    }
    h1 { font-size: 2rem; font-weight: 750; }
    h2 { font-size: 1.4rem; font-weight: 700; }
    h3 { font-size: 1.05rem; font-weight: 700; }
    p, li { color: #3f5351; }
    [data-testid="stCaptionContainer"] p { color: var(--muted); }

    .topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: .2rem 0 1rem;
        margin-bottom: 1.25rem;
        border-bottom: 1px solid var(--line);
    }
    .brand {
        display: flex;
        align-items: center;
        gap: .72rem;
    }
    .brand-mark {
        display: grid;
        place-items: center;
        width: 40px;
        height: 40px;
        border-radius: 11px;
        background: var(--primary);
        color: #fff;
        font-size: 1.1rem;
        font-weight: 800;
    }
    .brand-name {
        color: var(--ink);
        font-size: .96rem;
        font-weight: 800;
        letter-spacing: .09em;
    }
    .brand-sub {
        margin-top: .08rem;
        color: var(--muted);
        font-size: .75rem;
    }
    .status-label {
        color: #42635e;
        background: #edf5f3;
        border: 1px solid #d7e7e3;
        border-radius: 999px;
        padding: .35rem .68rem;
        font-size: .72rem;
        font-weight: 650;
        white-space: nowrap;
    }
    .page-intro {
        margin: 0 0 1.25rem;
    }
    .page-intro p {
        margin: .28rem 0 0;
        color: var(--muted);
        font-size: .92rem;
        line-height: 1.5;
    }
    .section-intro {
        margin: .2rem 0 .9rem;
    }
    .section-intro p {
        margin: .2rem 0 0;
        color: var(--muted);
        font-size: .88rem;
    }

    /* Tabs are the only navigation; avoid the default radio/button mismatch. */
    button[data-baseweb="tab"] {
        color: #526562 !important;
        font-weight: 650 !important;
        border-bottom: 2px solid transparent !important;
        padding: .72rem 1.05rem !important;
    }
    button[data-baseweb="tab"] p {
        color: inherit !important;
        font-size: .9rem !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: var(--primary) !important;
        border-bottom-color: var(--primary) !important;
    }
    [data-baseweb="tab-highlight"] {
        background-color: var(--primary) !important;
    }

    [data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-radius: 12px;
        padding: .85rem 1rem;
        box-shadow: none;
    }
    [data-testid="stMetricLabel"] {
        color: var(--muted);
        font-weight: 600;
    }
    [data-testid="stMetricValue"] {
        color: var(--ink);
        font-weight: 750;
    }
    [data-testid="stMetricDelta"] { display: none; }

    /* Explicit text colors prevent Streamlit's nested Markdown from disappearing. */
    div.stButton > button,
    div.stDownloadButton > button {
        min-height: 2.65rem;
        border-radius: 9px;
        font-weight: 650;
        border: 1px solid #cbd9d5;
        background: #fff;
        color: #203b38 !important;
        box-shadow: none;
    }
    div.stButton > button p,
    div.stDownloadButton > button p {
        color: #203b38 !important;
        font-weight: 650 !important;
    }
    div.stButton > button[kind="primary"],
    div.stDownloadButton > button[kind="primary"],
    div.stButton > button[data-testid="stBaseButton-primary"],
    div.stDownloadButton > button[data-testid="stBaseButton-primary"] {
        background: var(--primary) !important;
        border-color: var(--primary) !important;
        color: #fff !important;
    }
    div.stButton > button[kind="primary"] p,
    div.stDownloadButton > button[kind="primary"] p,
    div.stButton > button[data-testid="stBaseButton-primary"] p,
    div.stDownloadButton > button[data-testid="stBaseButton-primary"] p {
        color: #fff !important;
    }
    div.stButton > button:hover,
    div.stDownloadButton > button:hover {
        border-color: var(--primary) !important;
        color: var(--primary-dark) !important;
    }
    div.stButton > button[kind="primary"]:hover,
    div.stDownloadButton > button[kind="primary"]:hover {
        background: var(--primary-dark) !important;
        color: #fff !important;
    }
    div.stButton > button:disabled,
    div.stDownloadButton > button:disabled {
        background: #edf1f0 !important;
        border-color: #e0e7e5 !important;
        color: #879592 !important;
        opacity: 1 !important;
    }
    div.stButton > button:disabled p,
    div.stDownloadButton > button:disabled p {
        color: #879592 !important;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid var(--line);
        border-radius: 10px;
        overflow: hidden;
        background: white;
    }
    [data-testid="stFileUploader"] section {
        border: 1px dashed #b9ccc6;
        border-radius: 11px;
        background: #fbfdfc;
    }
    [data-testid="stAlert"] { border-radius: 9px; }
    [data-testid="stExpander"] {
        border: 1px solid var(--line);
        border-radius: 10px;
        background: #fff;
    }
    div[data-testid="stRadio"] > label,
    div[data-testid="stSelectbox"] > label,
    div[data-testid="stFileUploader"] > label {
        color: var(--ink);
        font-weight: 650;
    }
    .scope-note {
        color: var(--muted);
        font-size: .82rem;
        line-height: 1.55;
        border-left: 3px solid #a9c9c1;
        padding: .12rem 0 .12rem .72rem;
    }
    .footer {
        border-top: 1px solid var(--line);
        margin-top: 2rem;
        padding-top: .8rem;
        color: #7a8986;
        font-size: .73rem;
    }
    @media (max-width: 760px) {
        [data-testid="stMainBlockContainer"] {
            padding: 1rem .9rem 2rem;
        }
        .brand-sub { display: none; }
        .brand-mark { width: 36px; height: 36px; }
        .status-label {
            font-size: .62rem;
            padding: .28rem .48rem;
        }
        h1 { font-size: 1.65rem; }
        button[data-baseweb="tab"] { padding: .62rem .5rem !important; }
        button[data-baseweb="tab"] p { font-size: .78rem !important; }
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


def uploaded_signature(uploads: list[Any]) -> str:
    digest = hashlib.sha256()
    for uploaded in uploads:
        digest.update(uploaded.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(uploaded.getvalue())
    return digest.hexdigest()


def load_sample_into_workspace() -> None:
    st.session_state["records"] = load_sample_records()
    st.session_state["findings"] = []
    st.session_state["reviewed"] = False
    st.session_state["review_signature"] = ""
    st.session_state["review_source"] = "Synthetic sample"
    st.session_state["review_is_current"] = False
    st.session_state["review_mode"] = "Synthetic sample"


for key, default in (
    ("records", []),
    ("findings", []),
    ("reviewed", False),
    ("review_signature", ""),
    ("review_source", ""),
    ("review_is_current", False),
    ("review_mode", "Upload CSV files"),
):
    if key not in st.session_state:
        st.session_state[key] = default


st.markdown(
    """
    <div class="topbar">
        <div class="brand">
            <div class="brand-mark">D</div>
            <div>
                <div class="brand-name">DOSEANCHOR</div>
                <div class="brand-sub">ChangeTrace · Medication record review</div>
            </div>
        </div>
        <div class="status-label">Prototype · Synthetic data only</div>
    </div>
    <div class="page-intro">
        <h1>Medication transition review</h1>
        <p>Review supplied medication-record CSVs, inspect selected differences, and keep a traceable export.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

overview_tab, reconciliation_tab, audit_tab = st.tabs(
    ["Overview", "Reconciliation", "Audit & integrity"]
)

with overview_tab:
    st.markdown("### Workspace overview")
    summary = build_summary(st.session_state.records, st.session_state.findings)

    metric_cols = st.columns(3)
    metric_cols[0].metric("Records loaded", summary["records_reviewed"])
    metric_cols[1].metric("Review findings", summary["findings_total"])
    metric_cols[2].metric(
        "Review status",
        "Complete" if st.session_state.reviewed else "Not started",
    )

    left, right = st.columns([1.35, 1], gap="large")
    with left:
        st.markdown("#### What this prototype checks")
        st.markdown(
            """
            - Blank case references, medicine labels, strengths, and record dates.
            - Different strengths for the same exact medicine label within the same case reference.
            - Findings linked to their source file and CSV line.
            """
        )
        st.markdown(
            '<div class="scope-note">It does not infer brand/generic equivalence, identify active-ingredient '
            'overlaps, decide whether a medicine should continue, or provide treatment advice.</div>',
            unsafe_allow_html=True,
        )

    with right:
        st.markdown("#### Try the sample")
        st.caption(
            "Load the included synthetic records to explore the review workflow. "
            "No real patient information is needed."
        )
        st.button(
            "Load synthetic sample",
            type="primary",
            use_container_width=True,
            on_click=load_sample_into_workspace,
        )

    if st.session_state.records:
        st.markdown("#### Loaded source records")
        st.dataframe(
            records_for_display(st.session_state.records),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.caption("No records loaded yet.")


with reconciliation_tab:
    st.markdown("### Medication reconciliation")
    st.caption(
        "Choose a source, run the configured checks, then inspect the findings linked to the original records."
    )

    st.radio(
        "Record source",
        ["Upload CSV files", "Synthetic sample"],
        horizontal=True,
        key="review_mode",
    )

    uploads = []
    if st.session_state.review_mode == "Upload CSV files":
        uploads = st.file_uploader(
            "Upload medication-record CSV file(s)",
            type=["csv"],
            accept_multiple_files=True,
            key="medication_uploads",
            help="You can select more than one source file for a single review.",
        )
        current_signature = uploaded_signature(uploads) if uploads else ""
        if uploads:
            total_size = sum(len(item.getvalue()) for item in uploads)
            st.caption(
                f"{len(uploads)} file(s) selected · {total_size / 1024:.1f} KB total"
            )
    else:
        current_signature = "synthetic-sample-v1"
        st.caption("The included sample file contains synthetic demonstration records.")

    with st.expander("Required CSV format"):
        st.caption("Use these exact column names. One record per row.")
        st.code(
            "case_ref,medicine_name,strength,date,source\n"
            "DEMO-001,Amlodipine,5 mg,2026-12-20,Discharge summary",
            language="csv",
        )
        st.caption(
            "Use a non-identifying case_ref to keep cases separate. Optional columns such as "
            "dose, frequency, and route are retained but not clinically interpreted."
        )

    run_review = st.button(
        "Run review",
        type="primary",
        use_container_width=True,
        disabled=(st.session_state.review_mode == "Upload CSV files" and not uploads),
    )

    if run_review:
        combined: list[dict[str, Any]] = []
        errors: list[str] = []

        if st.session_state.review_mode == "Synthetic sample":
            combined = load_sample_records()
            source_label = "Synthetic sample"
            signature = "synthetic-sample-v1"
        else:
            source_label = ", ".join(item.name for item in uploads)
            signature = current_signature
            for uploaded in uploads:
                try:
                    _, parsed = parse_csv_text(uploaded.getvalue().decode("utf-8-sig"))
                    for row in parsed:
                        row["_source_file"] = uploaded.name
                    combined.extend(parsed)
                except (UnicodeDecodeError, ValueError) as exc:
                    errors.append(f"{uploaded.name}: {exc}")

        if errors:
            for error in errors:
                st.error(error)
            st.warning(
                "No review was run because at least one selected file was invalid. "
                "Correct the file(s) and try again; valid files are not reviewed on their own."
            )
        elif combined:
            st.session_state.records = combined
            st.session_state.findings = build_findings(combined)
            st.session_state.reviewed = True
            st.session_state.review_signature = signature
            st.session_state.review_source = source_label
            st.session_state.review_is_current = True
            st.success(
                f"Review completed for {len(combined)} row(s). "
                "The findings are review flags, not clinical conclusions."
            )
        else:
            st.warning("No valid records were found. Check the selected file(s).")

    review_is_current = (
        st.session_state.reviewed
        and bool(current_signature)
        and current_signature == st.session_state.review_signature
    )
    st.session_state.review_is_current = review_is_current

    if st.session_state.reviewed and not review_is_current:
        st.warning(
            "The selected source differs from the latest completed review. "
            "Run the review again before using these results or exporting a new audit."
        )

    if st.session_state.records:
        with st.expander("View source records from the latest review"):
            st.dataframe(
                records_for_display(st.session_state.records),
                use_container_width=True,
                hide_index=True,
            )

    if review_is_current:
        summary = build_summary(st.session_state.records, st.session_state.findings)
        st.markdown("---")
        st.markdown("#### Review results")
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
    elif not st.session_state.reviewed:
        st.info("Choose a record source above and select Run review.")


with audit_tab:
    st.markdown("### Audit & integrity")
    st.caption("Export the reviewed source rows and ChangeTrace audit record, or verify an existing audit file.")

    if not st.session_state.reviewed:
        st.info("Run a reconciliation review before creating an audit export.")
    elif not st.session_state.review_is_current:
        st.warning("The selected records differ from the latest review. Return to Reconciliation and run the review again.")
    else:
        document = build_audit_document(
            st.session_state.records,
            st.session_state.findings,
        )
        audit_bytes = json.dumps(
            document,
            indent=2,
            ensure_ascii=False,
        ).encode("utf-8")

        buffer = io.StringIO()
        columns = sorted({key for row in st.session_state.records for key in row})
        writer = csv.DictWriter(
            buffer,
            fieldnames=columns,
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(st.session_state.records)

        export_left, export_right = st.columns(2, gap="large")
        with export_left:
            st.markdown("#### ChangeTrace audit")
            st.caption("Structured findings and the SHA-256 integrity digest.")
            st.download_button(
                "Download audit JSON",
                audit_bytes,
                file_name="doseanchor_changetrace_audit.json",
                mime="application/json",
                type="primary",
                use_container_width=True,
            )
        with export_right:
            st.markdown("#### Source records")
            st.caption("The CSV rows used to generate this review.")
            st.download_button(
                "Download source rows CSV",
                buffer.getvalue().encode("utf-8"),
                file_name="doseanchor_source_rows.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with st.expander("View SHA-256 digest"):
            st.code(document["integrity"]["digest"], language="text")

        st.caption(
            "SHA-256 detects changes to the exported JSON payload. It does not verify "
            "clinical correctness, source authenticity, or completeness."
        )

    st.markdown("---")
    st.markdown("#### Verify an exported audit file")
    uploaded_audit = st.file_uploader(
        "Choose a DOSEANCHOR audit JSON file",
        type=["json"],
        key="audit_verify_upload",
    )
    if uploaded_audit is not None:
        try:
            audit_doc = json.loads(uploaded_audit.getvalue().decode("utf-8"))
            if verify_audit_document(audit_doc):
                st.success(
                    "Integrity check passed: the JSON payload matches its recorded SHA-256 digest."
                )
            else:
                st.error(
                    "Integrity check failed: payload mismatch or unsupported file structure."
                )
        except (UnicodeDecodeError, json.JSONDecodeError):
            st.error("The selected file is not valid UTF-8 JSON.")


st.markdown(
    """
    <div class="footer">
        DOSEANCHOR · ChangeTrace &nbsp;|&nbsp; Synthetic-data prototype &nbsp;|&nbsp; Not for clinical use
    </div>
    """,
    unsafe_allow_html=True,
)
