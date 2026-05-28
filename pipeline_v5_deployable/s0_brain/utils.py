from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable


PHONE_RE = re.compile(r"(0[35789][0-9]{8}|\+84[0-9]{9}|84[35789][0-9]{8})")


def read_json(path: Path, default: Any | None = None) -> Any:
    if not path.exists():
        if default is not None:
            return default
        raise FileNotFoundError(path)
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return path


def chunked(items: list[Any], size: int) -> Iterable[list[Any]]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


def normalize_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)
    if digits.startswith("84") and len(digits) >= 11:
        digits = "0" + digits[2:]
    if len(digits) >= 9:
        return digits
    return None


def extract_phone(*texts: str | None) -> str | None:
    for text in texts:
        if not text:
            continue
        match = PHONE_RE.search(text)
        if match:
            return normalize_phone(match.group(0))
    return None


def parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        return None


def get_nested(data: dict[str, Any], keys: list[str], default: Any = None) -> Any:
    current: Any = data
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def first_non_empty(*values: Any) -> Any:
    for value in values:
        if value not in (None, ""):
            return value
    return None


def first_present(*values: Any) -> Any:
    for value in values:
        if value is not None:
            return value
    return None


def get_alias(data: dict[str, Any], *keys: str) -> Any:
    return first_non_empty(*(data.get(key) for key in keys))


def get_present_alias(data: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in data and data.get(key) is not None:
            return data.get(key)
    return None


def call_recording_url(call_info: dict[str, Any] | None, ticket: dict[str, Any] | None = None) -> str:
    call_info = call_info or {}
    ticket = ticket or {}
    return first_non_empty(
        call_info.get("recording_url"),
        call_info.get("call_url_record"),
        call_info.get("call_url"),
        call_info.get("call_record"),
        ticket.get("call_url_record"),
        ticket.get("call_url"),
        ticket.get("call_record"),
        "",
    )


def flatten_analysis(record: dict[str, Any]) -> dict[str, Any]:
    """Convert nested LLM skill output into Lark-friendly flat fields."""
    p1 = record.get("LLM Analysis Phase 1") or {}
    p2 = record.get("LLM Analysis Phase 2") or {}
    p3 = record.get("LLM Analysis Phase 3") or {}
    p4 = record.get("LLM Analysis Phase 4") or {}
    ai = record.get("AI_AGENT_QC_TECHNICAL") or {}
    overview = record.get("Agent_QC_Overview") or {}

    flat = dict(record)
    flat.update(
        {
            "Phase 1 Recap": first_non_empty(flat.get("Phase 1 Recap"), p1.get("Phase 1 Recap")),
            "Phase 1: Score": first_non_empty(flat.get("Phase 1: Score"), p1.get("Phase 1: Score")),
            "Tỷ trọng AI phase 1": first_non_empty(
                get_alias(flat, "Tỷ trọng AI phase 1", "Tá»· trá»ng AI phase 1"),
                get_alias(p1, "Tỷ trọng AI phase 1", "Tá»· trá»ng AI phase 1"),
            ),
            "Phase 1: AI Score": first_non_empty(flat.get("Phase 1: AI Score"), p1.get("Phase 1: AI Score")),
            "Phase 1: Human Score": first_non_empty(flat.get("Phase 1: Human Score"), p1.get("Phase 1: Human Score")),
            "Phase 1: Error Tag": first_non_empty(flat.get("Phase 1: Error Tag"), p1.get("Phase 1: Error Tag")),
            "Phase 2 Recap": first_non_empty(flat.get("Phase 2 Recap"), p2.get("Phase 2 Recap")),
            "Phase 2: Score": first_non_empty(flat.get("Phase 2: Score"), p2.get("Phase 2: Score")),
            "Tỷ trọng AI phase 1_2": first_non_empty(
                get_alias(flat, "Tỷ trọng AI phase 1_2", "Tá»· trá»ng AI phase 1_2"),
                get_alias(p2, "Tỷ trọng AI phase 1_2", "Tá»· trá»ng AI phase 1_2"),
            ),
            "Phase 2: AI Score": first_non_empty(flat.get("Phase 2: AI Score"), p2.get("Phase 2: AI Score")),
            "Phase 2: Human Score": first_non_empty(flat.get("Phase 2: Human Score"), p2.get("Phase 2: Human Score")),
            "Phase 2: Error Tag": first_non_empty(flat.get("Phase 2: Error Tag"), p2.get("Phase 2: Error Tag")),
            "Phase 3 Recap": first_non_empty(flat.get("Phase 3 Recap"), p3.get("Phase 3 Recap")),
            "Phase 3: Score": first_non_empty(flat.get("Phase 3: Score"), p3.get("Phase 3: Score")),
            "Tỷ trọng AI phase 1_3": first_non_empty(
                get_alias(flat, "Tỷ trọng AI phase 1_3", "Tá»· trá»ng AI phase 1_3"),
                get_alias(p3, "Tỷ trọng AI phase 1_3", "Tá»· trá»ng AI phase 1_3"),
            ),
            "Phase 3: AI Score": first_non_empty(flat.get("Phase 3: AI Score"), p3.get("Phase 3: AI Score")),
            "Phase 3: Human Score": first_non_empty(flat.get("Phase 3: Human Score"), p3.get("Phase 3: Human Score")),
            "Phase 3: Error Tag": first_non_empty(flat.get("Phase 3: Error Tag"), p3.get("Phase 3: Error Tag")),
            "GẮN TAG SAI?": first_non_empty(
                get_alias(flat, "GẮN TAG SAI?", "Gáº®N TAG SAI?"),
                get_alias(p4, "GẮN TAG SAI?", "Gáº®N TAG SAI?"),
            ),
            "Tag đúng *": first_present(
                get_present_alias(flat, "Tag đúng *", "Tag Ä‘Ãºng *"),
                get_present_alias(p4, "Tag đúng *", "Tag Ä‘Ãºng *"),
            ),
            "Recap phase 4": first_non_empty(flat.get("Recap phase 4"), p4.get("Recap phase 4")),
            "Agent Name": first_non_empty(flat.get("Agent Name"), ai.get("Agent Name")),
            "Recap việc sử dụng Skill và Tools của AI Agent": first_non_empty(
                get_alias(
                    flat,
                    "Recap việc sử dụng Skill và Tools của AI Agent",
                    "Recap viá»‡c sá»­ dá»¥ng Skill vÃ  Tools cá»§a AI Agent",
                ),
                get_alias(
                    ai,
                    "Recap việc sử dụng Skill và Tools của AI Agent",
                    "Recap viá»‡c sá»­ dá»¥ng Skill vÃ  Tools cá»§a AI Agent",
                ),
            ),
            "Error_Tag_Ai_Agent": first_non_empty(flat.get("Error_Tag_Ai_Agent"), ai.get("Error_Tag_Ai_Agent")),
            "comment_suggestion": first_non_empty(flat.get("comment_suggestion"), overview.get("comment_suggestion")),
        }
    )
    return flat


def validate_records(records: list[dict[str, Any]], required_keys: list[str]) -> list[str]:
    missing: list[str] = []
    for record in records:
        if any(key not in record for key in required_keys):
            missing.append(str(record.get("case_qc_id") or record.get("id") or "UNKNOWN"))
    return missing


