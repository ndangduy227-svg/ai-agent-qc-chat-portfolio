from __future__ import annotations

from datetime import datetime
from typing import Any

from pipeline_v5_deployable.s0_brain.config import AppConfig
from pipeline_v5_deployable.s0_brain.utils import read_json, write_json


HISTORY_FILENAME = "qc_ticket_history.json"


def utc_now() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"


def history_path(config: AppConfig):
    return config.result_root / HISTORY_FILENAME


def empty_history() -> dict[str, Any]:
    return {"version": 1, "tickets": {}}


def load_history(config: AppConfig) -> dict[str, Any]:
    history = read_json(history_path(config), default=empty_history())
    if not isinstance(history, dict):
        return empty_history()
    if not isinstance(history.get("tickets"), dict):
        history["tickets"] = {}
    history.setdefault("version", 1)
    return history


def save_history(config: AppConfig, history: dict[str, Any]) -> None:
    history["updated_at"] = utc_now()
    write_json(history_path(config), history)


def ticket_id_from_case_qc_id(case_qc_id: Any) -> str:
    text = str(case_qc_id or "").strip()
    if not text:
        return ""
    return text.split("_", 1)[0]


def ticket_id_from_record(record: dict[str, Any]) -> str:
    return str(record.get("id") or ticket_id_from_case_qc_id(record.get("case_qc_id")) or "").strip()


def processed_ticket_ids(config: AppConfig) -> set[str]:
    history = load_history(config)
    return {str(ticket_id) for ticket_id in history.get("tickets", {})}


def record_history(config: AppConfig, records: list[dict[str, Any]], status: str) -> int:
    history = load_history(config)
    tickets = history.setdefault("tickets", {})
    now = utc_now()
    updated = 0

    for record in records:
        ticket_id = ticket_id_from_record(record)
        if not ticket_id:
            continue

        case_qc_id = str(record.get("case_qc_id") or f"{ticket_id}_{config.run_id}")
        entry = tickets.setdefault(
            ticket_id,
            {
                "ticket_id": ticket_id,
                "first_run_id": config.run_id,
                "first_seen_at": now,
                "case_qc_ids": [],
            },
        )
        case_qc_ids = entry.setdefault("case_qc_ids", [])
        if case_qc_id not in case_qc_ids:
            case_qc_ids.append(case_qc_id)

        entry.update(
            {
                "last_run_id": config.run_id,
                "last_case_qc_id": case_qc_id,
                "status": status,
                "updated_at": now,
                "conv_id": record.get("conv_id") or record.get("conversation_id") or entry.get("conv_id"),
                "user_name": record.get("user_name") or entry.get("user_name"),
                "agent_name": record.get("agent_name") or entry.get("agent_name"),
                "batch_qc_name": record.get("batch_qc_name") or entry.get("batch_qc_name"),
            }
        )
        updated += 1

    save_history(config, history)
    return updated
