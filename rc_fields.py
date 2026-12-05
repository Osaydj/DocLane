from __future__ import annotations

import csv
import io
import json
import re
from typing import Iterable


FIELD_ORDER = [
    "Broker",
    "Load #",
    "Rate",
    "Pickup / Origin",
    "Pickup date",
    "Delivery / Destination",
    "Delivery date",
    "Equipment",
    "Weight",
    "Reference / PO",
]


_PAGE_MARKER = re.compile(r"^---\s*PAGE\s+\d+\s*---$", re.IGNORECASE)
_DATE_HINT = re.compile(
    r"(?:\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|"
    r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
    r"\s+\d{1,2}(?:,)?\s+\d{2,4}\b)",
    re.IGNORECASE,
)


FIELD_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    "Broker": [
        re.compile(r"^(?:broker(?:age)?|broker\s+name|broker\s+company)\s*(?:name)?\s*[:=\-]\s*(.+)$", re.I),
        re.compile(r"^(?:broker(?:age)?|broker\s+name|broker\s+company)\s{2,}(.+)$", re.I),
    ],
    "Load #": [
        re.compile(r"^(?:load|order|trip)\s*(?:#|no\.?|number|id)\s*[:=\-#]?\s*([A-Z0-9][A-Z0-9._/\-]{1,})$", re.I),
        re.compile(r"^(?:load|order|trip)\s*[:=\-#]\s*([A-Z0-9][A-Z0-9._/\-]{1,})$", re.I),
    ],
    "Rate": [
        re.compile(r"^(?:total\s+(?:rate|pay)|carrier\s+(?:rate|pay)|agreed\s+rate|line\s*haul|rate)\s*[:=\-]?\s*(\$?\s*[0-9][0-9,]*(?:\.\d{1,2})?)\s*$", re.I),
    ],
    "Pickup / Origin": [
        re.compile(r"^(?:pickup|pick\s*up|origin|shipper)(?:\s+(?:location|address|city))?\s*[:=\-]\s*(.+)$", re.I),
    ],
    "Pickup date": [
        re.compile(r"^(?:pickup|pick\s*up|origin)\s+date\s*[:=\-]?\s*(.+)$", re.I),
    ],
    "Delivery / Destination": [
        re.compile(r"^(?:delivery|deliver|drop\s*off|destination|receiver|consignee)(?:\s+(?:location|address|city))?\s*[:=\-]\s*(.+)$", re.I),
    ],
    "Delivery date": [
        re.compile(r"^(?:delivery|deliver|drop\s*off|destination)\s+date\s*[:=\-]?\s*(.+)$", re.I),
    ],
    "Equipment": [
        re.compile(r"^(?:equipment(?:\s+type)?|trailer(?:\s+type)?|truck\s+type)\s*[:=\-]\s*(.+)$", re.I),
        re.compile(r"^(?:equipment\s+type|trailer\s+type)\s{2,}(.+)$", re.I),
    ],
    "Weight": [
        re.compile(r"^(?:total\s+)?weight\s*[:=\-]?\s*([0-9][0-9,]*(?:\.\d+)?\s*(?:lb|lbs|pounds|kg|kgs)?)\s*$", re.I),
    ],
    "Reference / PO": [
        re.compile(r"^(?:p\.?\s*o\.?|po|purchase\s+order|reference|ref)(?:\s*(?:#|no\.?|number|id))?\s*[:=\-#]\s*([A-Z0-9][A-Z0-9._/\-]{1,})$", re.I),
    ],
}


_LABEL_ONLY: dict[str, re.Pattern[str]] = {
    "Broker": re.compile(r"^(?:broker(?:age)?|broker\s+name|broker\s+company)\s*[:\-]?$", re.I),
    "Load #": re.compile(r"^(?:load|order|trip)\s*(?:#|no\.?|number|id)\s*[:\-]?$", re.I),
    "Rate": re.compile(r"^(?:total\s+(?:rate|pay)|carrier\s+(?:rate|pay)|agreed\s+rate|line\s*haul|rate)\s*[:\-]?$", re.I),
    "Pickup / Origin": re.compile(r"^(?:pickup|pick\s*up|origin|shipper)(?:\s+(?:location|address|city))?\s*[:\-]?$", re.I),
    "Pickup date": re.compile(r"^(?:pickup|pick\s*up|origin)\s+date\s*[:\-]?$", re.I),
    "Delivery / Destination": re.compile(r"^(?:delivery|deliver|drop\s*off|destination|receiver|consignee)(?:\s+(?:location|address|city))?\s*[:\-]?$", re.I),
    "Delivery date": re.compile(r"^(?:delivery|deliver|drop\s*off|destination)\s+date\s*[:\-]?$", re.I),
    "Equipment": re.compile(r"^(?:equipment(?:\s+type)?|trailer(?:\s+type)?|truck\s+type)\s*[:\-]?$", re.I),
    "Weight": re.compile(r"^(?:total\s+)?weight\s*[:\-]?$", re.I),
    "Reference / PO": re.compile(r"^(?:p\.?\s*o\.?|po|purchase\s+order|reference|ref)(?:\s*(?:#|no\.?|number|id))?\s*[:\-]?$", re.I),
}


_STOP_VALUES = {
    "details",
    "information",
    "info",
    "notes",
    "instructions",
    "address",
    "location",
    "date",
    "number",
    "no",
    "type",
    "n/a",
    "na",
    "none",
}


def _clean_lines(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.replace("\r", "\n").split("\n"):
        line = re.sub(r"\s+", " ", raw).strip()
        if not line or _PAGE_MARKER.match(line):
            continue
        lines.append(line)
    return lines


def _clean_value(value: str) -> str:
    value = re.sub(r"\s+", " ", value).strip(" \t:;|,-")
    if len(value) > 140:
        value = value[:137].rstrip() + "…"
    return value


def _valid_value(field: str, value: str) -> bool:
    if not value or len(value) < 2:
        return False
    if value.lower() in _STOP_VALUES:
        return False
    if _PAGE_MARKER.match(value):
        return False

    if field == "Rate":
        return bool(re.search(r"\d", value))
    if field in {"Pickup date", "Delivery date"}:
        return bool(_DATE_HINT.search(value))
    if field == "Weight":
        return bool(re.search(r"\d", value))
    if field in {"Load #", "Reference / PO"}:
        return bool(re.search(r"\d", value)) and len(value) <= 60

    return True


def _format_value(field: str, value: str) -> str:
    value = _clean_value(value)

    if field == "Rate":
        match = re.search(r"\$?\s*([0-9][0-9,]*(?:\.\d{1,2})?)", value)
        if match:
            return "$" + match.group(1).replace(" ", "")

    if field in {"Pickup date", "Delivery date"}:
        match = _DATE_HINT.search(value)
        if match:
            return match.group(0)

    return value


def extract_rc_fields(text: str) -> dict[str, str]:
    """Conservatively detect common rate-confirmation fields from recovered text."""
    lines = _clean_lines(text)
    detected: dict[str, str] = {}

    for field in FIELD_ORDER:
        for index, line in enumerate(lines):
            candidate = ""

            for pattern in FIELD_PATTERNS[field]:
                match = pattern.match(line)
                if match:
                    candidate = match.group(1)
                    break

            if not candidate and _LABEL_ONLY[field].match(line) and index + 1 < len(lines):
                next_line = lines[index + 1]
                # Do not treat the next known label as a value.
                if not any(label.match(next_line) for label in _LABEL_ONLY.values()):
                    candidate = next_line

            candidate = _format_value(field, candidate)
            if _valid_value(field, candidate):
                detected[field] = candidate
                break

    return detected


def fields_json_bytes(source_filename: str, fields: dict[str, str]) -> bytes:
    payload = {
        "source_file": source_filename,
        "extraction_method": "rule-based",
        "verification_required": True,
        "detected_fields": fields,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def fields_csv_bytes(source_filename: str, fields: dict[str, str]) -> bytes:
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["Source file", source_filename])
    writer.writerow([])
    writer.writerow(["Field", "Detected value"])
    for field in FIELD_ORDER:
        if field in fields:
            writer.writerow([field, fields[field]])
    return stream.getvalue().encode("utf-8-sig")


def batch_fields_csv_bytes(results: Iterable[dict]) -> bytes:
    stream = io.StringIO()
    fieldnames = ["Source file", *FIELD_ORDER]
    writer = csv.DictWriter(stream, fieldnames=fieldnames)
    writer.writeheader()

    for item in results:
        if not item.get("ok"):
            continue
        result = item.get("result", {})
        fields = result.get("fields", {})
        row = {"Source file": item.get("source_name", result.get("source_filename", ""))}
        row.update({field: fields.get(field, "") for field in FIELD_ORDER})
        writer.writerow(row)

    return stream.getvalue().encode("utf-8-sig")


def batch_fields_json_bytes(results: Iterable[dict]) -> bytes:
    documents = []
    for item in results:
        if not item.get("ok"):
            continue
        result = item.get("result", {})
        documents.append(
            {
                "source_file": item.get("source_name", result.get("source_filename", "")),
                "detected_fields": result.get("fields", {}),
            }
        )

    payload = {
        "extraction_method": "rule-based",
        "verification_required": True,
        "documents": documents,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
