"""Deterministic review and audit functions for the DOSEANCHOR prototype."""
from __future__ import annotations
import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from typing import Any, Iterable

REQUIRED_COLUMNS = ("case_ref", "medicine_name", "strength", "date", "source")
AUDIT_SCHEMA_VERSION = "1.0"

def normalize_header(value: Any) -> str:
    return str(value or "").strip().lower().replace(" ", "_")

def validate_headers(headers: Iterable[Any]) -> list[str]:
    normalized = [normalize_header(item) for item in headers]
    errors: list[str] = []
    if not normalized:
        return ["The CSV file has no header row."]
    if any(not item for item in normalized):
        errors.append("One or more column headers are blank.")
    duplicates = sorted({item for item in normalized if normalized.count(item) > 1})
    if duplicates:
        errors.append("Duplicate column name(s): " + ", ".join(duplicates))
    missing = [name for name in REQUIRED_COLUMNS if name not in normalized]
    if missing:
        errors.append("Missing required column(s): " + ", ".join(missing))
    return errors

def parse_csv_text(text: str) -> tuple[list[str], list[dict[str, Any]]]:
    """Parse a CSV without silently dropping values from malformed rows."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("The uploaded CSV is empty.")
    try:
        reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff"), newline=""), strict=True)
        if reader.fieldnames is None:
            raise ValueError("The CSV file has no header row.")
        originals = list(reader.fieldnames)
        errors = validate_headers(originals)
        if errors:
            raise ValueError(" ".join(errors))
        headers = [normalize_header(item) for item in originals]
        records: list[dict[str, Any]] = []
        for row in reader:
            if row is None:
                continue
            extra_values = row.get(None)
            if extra_values:
                raise ValueError(
                    f"CSV line {reader.line_num} contains more values than the header. "
                    "Check for unquoted commas or inconsistent columns."
                )
            cleaned: dict[str, Any] = {
                normalize_header(key): (value.strip() if isinstance(value, str) else "")
                for key, value in row.items() if key is not None
            }
            if any(value.strip() for value in cleaned.values()):
                cleaned["_row_number"] = reader.line_num
                records.append(cleaned)
        return headers, records
    except csv.Error as exc:
        raise ValueError(f"Could not read the CSV file: {exc}") from exc



def _clean(value: Any) -> str:
    return str(value or "").strip()

def _normalised(value: Any) -> str:
    return " ".join(_clean(value).casefold().split())

def build_findings(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flag selected gaps and strength variation within the same case and exact label."""
    rows = [dict(row) for row in records]
    findings: list[dict[str, Any]] = []
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}

    def add(kind: str, message: str, row: dict[str, Any], **extra: Any) -> None:
        findings.append({
            "finding_id": f"F{len(findings) + 1:03d}",
            "type": kind,
            "review_level": "Review required",
            "message": message,
            "row_number": row.get("_row_number"),
            "source_file": _clean(row.get("_source_file")) or "Not supplied",
            "source": _clean(row.get("source")) or "Not supplied",
            "case_ref": _clean(row.get("case_ref")) or "Not supplied",
            "medicine_name": _clean(row.get("medicine_name")) or "Not supplied",
            **extra,
        })

    for index, row in enumerate(rows, start=1):
        row.setdefault("_row_number", index)
        case_ref = _clean(row.get("case_ref"))
        label = _clean(row.get("medicine_name"))
        strength = _clean(row.get("strength"))
        date_value = _clean(row.get("date"))
        if not case_ref:
            add("missing_case_reference", "Case reference is blank; this row cannot be grouped with other records.", row, field="case_ref")
        if not label:
            add("missing_medicine_name", "Medicine label is blank.", row, field="medicine_name")
        if not strength:
            add("missing_strength", "Strength is blank.", row, field="strength")
        if not date_value:
            add("missing_date", "Record date is blank.", row, field="date")
        if case_ref and label:
            groups.setdefault((_normalised(case_ref), _normalised(label)), []).append(row)

    for group in groups.values():
        strengths = {
            _normalised(row.get("strength"))
            for row in group if _clean(row.get("strength"))
        }
        if len(strengths) > 1:
            display_values = sorted(
                {_clean(row.get("strength")) for row in group if _clean(row.get("strength"))},
                key=str.casefold,
            )
            source_values = sorted({
                _clean(row.get("source")) or _clean(row.get("_source_file")) or "Not supplied"
                for row in group
            }, key=str.casefold)
            related_records = [
                {
                    "source_file": _clean(row.get("_source_file")) or "Not supplied",
                    "row_number": row.get("_row_number"),
                    "source": _clean(row.get("source")) or "Not supplied",
                    "strength": _clean(row.get("strength")) or "Not supplied",
                }
                for row in group
            ]
            add(
                "strength_difference",
                "Different strengths are recorded for the same exact medicine label in the same case. Check the source records.",
                group[0],
                strengths=display_values,
                sources=source_values,
                related_records=related_records,
            )
    return findings



def build_summary(records: Iterable[dict[str, Any]], findings: Iterable[dict[str, Any]]) -> dict[str, int]:
    rows, items = list(records), list(findings)
    return {
        "records_reviewed": len(rows), "findings_total": len(items),
        "missing_case_references": sum(x["type"] == "missing_case_reference" for x in items),
        "missing_medicine_labels": sum(x["type"] == "missing_medicine_name" for x in items),
        "missing_strengths": sum(x["type"] == "missing_strength" for x in items),
        "missing_dates": sum(x["type"] == "missing_date" for x in items),
        "strength_differences": sum(x["type"] == "strength_difference" for x in items),
    }

def _canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def build_audit_document(records: Iterable[dict[str, Any]], findings: Iterable[dict[str, Any]]) -> dict[str, Any]:
    rows, items = list(records), list(findings)
    payload = {
        "schema_version": AUDIT_SCHEMA_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "prototype": "DOSEANCHOR / ChangeTrace",
        "scope_note": "Synthetic demonstration output. Findings are review flags, not clinical conclusions or medication recommendations.",
        "comparison_method": "Strengths are compared only within the same case reference and exact medicine label after trimming and case-folding; no brand/generic or ingredient equivalence matching.",
        "summary": build_summary(rows, items),
        "findings": items,
    }
    digest = hashlib.sha256(_canonical_json(payload)).hexdigest()
    return {"payload": payload, "integrity": {"algorithm": "SHA-256", "digest": digest}}

def verify_audit_document(document: Any) -> bool:
    if not isinstance(document, dict):
        return False
    payload, integrity = document.get("payload"), document.get("integrity")
    if not isinstance(payload, dict) or not isinstance(integrity, dict):
        return False
    if integrity.get("algorithm") != "SHA-256":
        return False
    supplied = integrity.get("digest")
    if not isinstance(supplied, str) or len(supplied) != 64:
        return False
    return hashlib.sha256(_canonical_json(payload)).hexdigest() == supplied
