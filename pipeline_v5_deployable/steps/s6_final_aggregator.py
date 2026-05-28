from __future__ import annotations

from typing import Any

from pipeline_v5_deployable.s0_brain.config import AppConfig, get_config
from pipeline_v5_deployable.s0_brain.utils import read_json, write_json


STANDARD_KEYS = [
    "user_id",
    "user_name",
    "user_phone",
    "user_email",
    "id",
    "subject",
    "description",
    "priority",
    "status",
    "due_date",
    "assignee",
    "creator",
    "team",
    "conversation_id",
    "installed_source_id",
    "installed_source",
    "survey_response_id",
    "review_key",
    "custom_fields",
    "team_id",
    "status_timestamps",
    "created",
    "updated",
    "closed",
    "case_qc_type",
    "transcript_markdown",
    "raw_messages_count",
    "call_info",
    "original_s4_route",
]


def standardize_ticket(ticket: dict[str, Any]) -> dict[str, Any]:
    return {key: ticket.get(key, {} if key == "custom_fields" else None) for key in STANDARD_KEYS}


def run(config: AppConfig) -> dict:
    chat_only = read_json(config.result_dir / "S4_ChatOnly.json", default=[])
    call_records = read_json(config.result_dir / "S5_CallRecords.json", default=[])

    final_collection = [standardize_ticket(ticket) for ticket in chat_only + call_records]
    if not final_collection:
        raise RuntimeError("No data found to aggregate. Run S4/S5 first.")

    output = write_json(config.result_dir / "ready_to_llm.json", final_collection)
    print(f"[S6] Aggregated {len(final_collection)} tickets -> {output}")
    return {"ready_to_llm": len(final_collection), "output": str(output)}


if __name__ == "__main__":
    run(get_config())


