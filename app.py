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


def uploaded_signature(uploads: list[Any]) -> str:
    digest = hashlib.sha256()
    for uploaded in uploads:
        digest.update(uploaded.name.encode("utf-8"))
        digest.update(b"\\0")
        digest.update(uploaded.getvalue())
    return digest.hexdigest()


def start_sample_workspace() -> None:
    st.session_state["records"] = load_sample_records()
    st.session_state["findings"] = []
    st.session_state["reviewed"] = False
    st.session_state["review_signature"] = ""
    st.session_state["review_source"] = "Synthetic sample"
    st.session_state["review_mode"] = "Synthetic sample"
    st.session_state["active_page"] = "Reconciliation"


def open_reconciliation() -> None:
    st.session_state["active_page"] = "Reconciliation"


for key, default in (
    ("records", []),
    ("findings", []),
    ("reviewed", False),
    ("review_signature", ""),
    ("review_source", ""),
    ("active_page", "Overview"),
    ("review_mode", "Upload CSV files"),
):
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
    key="active_page",
)

if page == "Overview":
    section_heading(
        "01 · Workspace",
        "Your review workspace",
        "See what is loaded, understand the review status, and move into the next step.",
    )

    summary = build_summary(st.session_state.records, st.session_state.findings)
    source_count = len({
        row.get("_source_file", "Not supplied")
        for row in st.session_state.records
    })
    metric_cols = st.columns(4)
    metric_cols[0].metric("Records loaded", summary["records_reviewed"])
    metric_cols[1].metric("Review findings", summary["findings_total"])
    metric_cols[2].metric(
        "Review status",
        "Complete" if st.session_state.reviewed else "Pending",
    )
    metric_cols[3].metric("Source files", source_count)

    left, right = st.columns([1.35, 1], gap="large")
    with left:
        with st.container(border=True):
            st.markdown("### What ChangeTrace checks")
            st.markdown(
                """
                - Blank case references, medicine labels, strengths and record dates.
                - Different strengths for the same exact medicine label within the same case reference.
                - Review flags connected to their source file and CSV line.
                """
            )
            st.markdown(
                '<div class="soft-note">ChangeTrace does not infer brand/generic equivalence, '
                'identify active-ingredient overlaps, decide whether a medicine should continue, '
                'or provide treatment advice.</div>',
                unsafe_allow_html=True,
            )
    with right:
        with st.container(border=True):
            st.markdown("### Continue where you left off")
            if st.session_state.reviewed:
                st.success(f"Latest review completed · {st.session_state.review_source or 'Source not recorded'}")
                st.caption("Open Reconciliation to inspect the review flags or Audit & integrity to export the review.")
                st.button(
                    "Open reconciliation",
                    type="primary",
                    use_container_width=True,
                    on_click=open_reconciliation,
                )
            elif st.session_state.records:
                st.info("Records are loaded. Run the configured checks to create a review.")
                st.button(
                    "Continue to review",
                    type="primary",
                    use_container_width=True,
                    on_click=open_reconciliation,
                )
            else:
                st.caption(
                    "Explore the workflow with the included synthetic dataset. "
                    "No patient information is needed for the sample."
                )
                st.button(
                    "Explore with sample records",
                    type="primary",
                    use_container_width=True,
                    on_click=start_sample_workspace,
                )
                st.caption("Or choose Reconciliation to upload your own CSV files.")

    if st.session_state.records:
        with st.expander("View loaded source records", expanded=False):
            st.dataframe(
                records_for_display(st.session_state.records),
                use_container_width=True,
                hide_index=True,
                height=300,
            )
    elif not st.session_state.reviewed:
        st.info("Your workspace is empty. Load the synthetic sample or open Reconciliation to upload CSV files.")

elif page == "Reconciliation":
    section_heading(
        "02 · Review",
        "Medication reconciliation",
        "Choose a source, run the configured checks, and trace each flag back to its original row.",
    )

    st.markdown("#### 1. Choose your records")
    mode_cols = st.columns([1.25, 1], gap="medium")
    with mode_cols[0]:
        review_mode = st.radio(
            "Record source",
            ["Upload CSV files", "Synthetic sample"],
            horizontal=True,
            label_visibility="collapsed",
            key="review_mode",
        )
    with mode_cols[1]:
        st.markdown(
            '<div class="soft-note">Use a non-identifying case reference. '
            'Do not upload patient names or direct identifiers.</div>',
            unsafe_allow_html=True,
        )

    uploads = []
    if review_mode == "Upload CSV files":
        uploads = st.file_uploader(
            "Choose medication-record CSV file(s)",
            type=["csv"],
            accept_multiple_files=True,
            key="medication_uploads",
            help="Select one or more source files. The review runs only when every selected file is valid.",
        )
        current_signature = uploaded_signature(uploads) if uploads else ""
        if uploads:
            total_bytes = sum(len(item.getvalue()) for item in uploads)
            st.caption(
                f"{len(uploads)} file(s) selected · "
                f"{total_bytes / 1024:.1f} KB total · "
                + " · ".join(item.name for item in uploads)
            )
        else:
            st.caption("No files selected yet.")
    else:
        current_signature = "synthetic-sample-v1"
        with st.container(border=True):
            st.markdown("**Synthetic demonstration data**")
            st.caption(
                "Use the included sample file to see how the review and audit workflow behaves. "
                "The dataset contains demonstration records only."
            )

    with st.expander("Required CSV format and review scope"):
        st.caption("Required column names are case-sensitive. One record per row.")
        st.code(
            "case_ref,medicine_name,strength,date,source\n"
            "DEMO-001,Amlodipine,5 mg,2026-12-20,Discharge summary",
            language="csv",
        )
        st.caption(
            "The prototype checks blank case references, medicine labels, strengths and dates. "
            "It compares strengths only for the same exact medicine label within the same case reference. "
            "Optional columns such as dose, frequency and route are retained but not clinically interpreted."
        )

    can_run = review_mode == "Synthetic sample" or bool(uploads)
    run_review = st.button(
        "Run review",
        type="primary",
        use_container_width=True,
        disabled=not can_run,
    )

    if run_review:
        combined: list[dict[str, Any]] = []
        errors: list[str] = []

        if review_mode == "Synthetic sample":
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
                "The review was not run. At least one selected file is invalid. "
                "Correct the file(s) and try again; valid files are not reviewed on their own."
            )
        elif combined:
            st.session_state.records = combined
            st.session_state.findings = build_findings(combined)
            st.session_state.reviewed = True
            st.session_state.review_signature = signature
            st.session_state.review_source = source_label
            st.success(
                f"Review completed for {len(combined)} row(s) from {source_label}. "
                "Flags are not clinical conclusions."
            )
        else:
            st.warning("No valid records were found. Check the selected CSV file(s).")

    review_is_current = (
        st.session_state.reviewed
        and bool(current_signature)
        and current_signature == st.session_state.review_signature
    )

    if st.session_state.reviewed and not review_is_current:
        st.warning(
            "The selected record source is different from the last completed review. "
            "Run the review again before using the results or creating a new audit export."
        )

    if st.session_state.records:
        with st.expander("View source rows from the latest completed review", expanded=False):
            st.dataframe(
                records_for_display(st.session_state.records),
                use_container_width=True,
                hide_index=True,
                height=300,
            )

    if review_is_current:
        summary = build_summary(st.session_state.records, st.session_state.findings)
        st.markdown("---")
        section_heading(
            "Review output",
            "Review results",
            f"Latest completed review · {st.session_state.review_source}",
        )
        result_cols = st.columns(4)
        result_cols[0].metric("Rows reviewed", summary["records_reviewed"])
        result_cols[1].metric("Total flags", summary["findings_total"])
        result_cols[2].metric(
            "Blank key fields",
            summary["missing_case_references"]
            + summary["missing_medicine_labels"]
            + summary["missing_strengths"]
            + summary["missing_dates"],
        )
        result_cols[3].metric("Strength differences", summary["strength_differences"])

        if st.session_state.findings:
            type_labels = {
                "missing_case_reference": "Missing case reference",
                "missing_medicine_name": "Missing medicine label",
                "missing_strength": "Missing strength",
                "missing_date": "Missing record date",
                "strength_difference": "Strength difference",
            }
            counts: dict[str, int] = {}
            for item in st.session_state.findings:
                label = type_labels.get(item.get("type", ""), "Other")
                counts[label] = counts.get(label, 0) + 1

            st.markdown("### Findings at a glance")
            chart_col, detail_col = st.columns([0.85, 1.4], gap="large")
            with chart_col:
                chart_frame = pd.DataFrame(
                    {"Flags": list(counts.values())},
                    index=list(counts.keys()),
                )
                st.bar_chart(chart_frame, height=245)
            with detail_col:
                st.markdown("**Filter the review flags**")
                labels = ["All finding types"] + sorted(counts.keys())
                selected_label = st.selectbox(
                    "Finding type",
                    labels,
                    label_visibility="collapsed",
                )
                if selected_label == "All finding types":
                    visible_findings = st.session_state.findings
                else:
                    selected_type = next(
                        key for key, value in type_labels.items()
                        if value == selected_label
                    )
                    visible_findings = [
                        item for item in st.session_state.findings
                        if item.get("type") == selected_type
                    ]
                st.caption(f"Showing {len(visible_findings)} of {len(st.session_state.findings)} flags.")
                st.dataframe(
                    findings_for_display(visible_findings),
                    use_container_width=True,
                    hide_index=True,
                    height=300,
                )
        else:
            st.success(
                "No configured review flags were found. "
                "This does not establish medication safety or completeness."
            )
    elif not st.session_state.reviewed:
        st.info("Choose a record source above and select Run review to generate the review output.")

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
