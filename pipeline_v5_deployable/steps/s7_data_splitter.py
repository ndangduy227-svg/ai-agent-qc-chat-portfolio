from __future__ import annotations

from datetime import datetime
from typing import Any

from pipeline_v5_deployable.s0_brain.config import AppConfig, get_config
from pipeline_v5_deployable.s0_brain.history import record_history
from pipeline_v5_deployable.s0_brain.utils import call_recording_url, read_json, write_json


def split_transcript(transcript: str) -> dict[str, Any]:
    ai_lines: list[str] = []
    human_lines: list[str] = []
    ai_count = 0
    human_count = 0
    user_count = 0

    for raw_line in str(transcript or "").splitlines():
        line = raw_line.strip()
        if line.startswith("[USER]"):
            user_count += 1
        elif line.startswith("[ASSISTANT]"):
            ai_lines.append(line)
            ai_count += 1
        elif line.startswith("[AGENT]"):
            if "Minh Tú" in line or "Trợ lý ảo" in line:
                ai_lines.append(line)
                ai_count += 1
            else:
                human_lines.append(line)
                human_count += 1

    total = ai_count + human_count
    ai_workload = round(ai_count / total * 100, 2) if total else 0
    human_workload = round(human_count / total * 100, 2) if total else 0

    return {
        "ai_transcript": "\n".join(ai_lines),
        "human_transcript": "\n".join(human_lines),
        "ai_message_count": ai_count,
        "user_message_count": user_count,
        "human_message_count": human_count,
        "ai_agent_checklist": ai_count > 0,
        "ai_agent_workload": f"{ai_workload}%",
        "human_workload": f"{human_workload}%",
    }


def green_null_fields() -> dict[str, Any]:
    return {
        "LLM Analysis Phase 1": None,
        "LLM Analysis Phase 2": None,
        "LLM Analysis Phase 3": None,
        "LLM Analysis Phase 4": None,
        "AI_AGENT_QC_TECHNICAL": None,
        "Agent_QC_Overview": None,
    }


def run(config: AppConfig) -> dict:
    tickets = read_json(config.result_dir / "ready_to_llm.json")
    batch_name = f"BATCH_{config.run_id}"
    created_at = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    pure_call: list[dict[str, Any]] = []
    need_to_llm: list[dict[str, Any]] = []

    for ticket in tickets:
        custom_fields = ticket.get("custom_fields") or {}
        call_info = ticket.get("call_info") or {}
        case_type = ticket.get("case_qc_type")

        base_info = {
            "case_qc_id": f"{ticket.get('id')}_{config.run_id}",
            "conv_id": ticket.get("conversation_id"),
            "user_phone": ticket.get("user_phone"),
            "user_name": ticket.get("user_name"),
            "agent_name": (ticket.get("assignee") or {}).get("full_name"),
            "BU": custom_fields.get("50"),
            "sản_phẩm_quan_tâm": custom_fields.get("95"),
            "dịch_vụ_KH_quan_tâm": custom_fields.get("49"),
            "lý_do_kh_từ_chối": custom_fields.get("105"),
            "time_ticket": ticket.get("closed"),
            "case_qc_type": case_type,
            "time_qc_case_created": created_at,
            "batch_qc_name": batch_name,
        }

        if case_type == "PureCall":
            pure_call.append(
                {
                    **base_info,
                    "call_url_record": call_recording_url(call_info, ticket),
                    "call_duration": call_info.get("duration", 0),
                    "conv_id_call": ticket.get("conversation_id"),
                    "call_time": call_info.get("call_time", ""),
                    **green_null_fields(),
                }
            )
            continue

        chat_stats = split_transcript(ticket.get("transcript_markdown", ""))
        chat_data = {
            "conv_id_chat": ticket.get("conversation_id"),
            "transcripts_raw_full": ticket.get("transcript_markdown", ""),
            **chat_stats,
            "is_there_call": "YES" if (case_type == "ChatWithPhone" or call_info) else "NO",
        }
        if call_info:
            chat_data.update(
                {
                    "call_url_record": call_recording_url(call_info, ticket),
                    "call_duration": call_info.get("duration", 0),
                    "conv_id_call": ticket.get("conversation_id"),
                    "call_time": call_info.get("call_time", ""),
                }
            )
        need_to_llm.append({**base_info, **chat_data})

    pure_path = write_json(config.result_dir / "pure_call_analyzed.json", pure_call)
    need_path = write_json(config.result_dir / "need_to_llm.json", need_to_llm)
    history_count = record_history(config, pure_call + need_to_llm, "prepared")
    print(f"[S7] PureCall={len(pure_call)} -> {pure_path}")
    print(f"[S7] NeedToLLM={len(need_to_llm)} -> {need_path}")
    print(f"[S7] History updated: {history_count} prepared tickets")
    return {"pure_call": len(pure_call), "need_to_llm": len(need_to_llm), "history_prepared": history_count}


if __name__ == "__main__":
    run(get_config())


