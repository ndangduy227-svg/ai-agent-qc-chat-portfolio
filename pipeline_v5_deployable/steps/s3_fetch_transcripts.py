from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

import requests

from pipeline_v5_deployable.s0_brain.config import AppConfig, get_config
from pipeline_v5_deployable.s0_brain.utils import read_json, write_json


def format_message(message: dict[str, Any]) -> str:
    sender = message.get("senderType", "unknown")
    text = message.get("text") or message.get("llmContent") or ""
    parts: list[str] = []

    raw_content = (message.get("metadata") or {}).get("rawContent")
    if raw_content:
        try:
            raw_json = json.loads(raw_content)
            reason = raw_json.get("reason")
            if reason:
                parts.append(f"[AI_REASONING]: {reason}")
        except Exception:
            pass

    for tool_message in message.get("toolMessages") or []:
        kwargs = tool_message.get("additional_kwargs") or {}
        for tool_call in kwargs.get("tool_calls") or []:
            fn = tool_call.get("function") or {}
            parts.append(f"[TOOL_CALL]: {fn.get('name')} | Args: {fn.get('arguments')}")

        if tool_message.get("role") == "tool":
            name = tool_message.get("name")
            content = str(tool_message.get("content") or "")
            display = content[:500] + "..." if len(content) > 500 else content
            parts.append(f"[TOOL_RESULT]: {name} | Data: {display}")

    if text.strip():
        parts.append(f"[{sender.upper()}]: {text}")
    return "\n".join(parts)


def fetch_single_transcript(config: AppConfig, ticket: dict[str, Any]) -> dict[str, Any]:
    conv_id = ticket.get("conversation_id")
    url = f"https://contact-center.filum.ai/conversations/{conv_id}/messages?sort=asc&page=1&perPage=100"
    try:
        response = requests.get(url, headers=config.filum_headers, timeout=15)
        response.raise_for_status()
        messages = response.json().get("items", [])
        ticket["transcript_markdown"] = "\n".join(filter(None, (format_message(m) for m in messages)))
        ticket["raw_messages_count"] = len(messages)
        return ticket
    except Exception as exc:
        ticket["transcript_markdown"] = f"Error or no transcript found: {exc}"
        ticket["raw_messages_count"] = 0
        return ticket


def run(config: AppConfig) -> dict:
    config.require_filum()
    tickets = read_json(config.result_dir / "S2_FilteredTickets.json")
    print(f"[S3] Fetching transcripts for {len(tickets)} tickets...")

    enriched: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(fetch_single_transcript, config, ticket) for ticket in tickets]
        for idx, future in enumerate(as_completed(futures), 1):
            enriched.append(future.result())
            if idx % 10 == 0 or idx == len(tickets):
                print(f"  processed {idx}/{len(tickets)}")

    output = write_json(config.result_dir / "S3_Transcripts.json", enriched)
    print(f"[S3] Done -> {output}")
    return {"transcripts": len(enriched), "output": str(output)}


if __name__ == "__main__":
    run(get_config())


