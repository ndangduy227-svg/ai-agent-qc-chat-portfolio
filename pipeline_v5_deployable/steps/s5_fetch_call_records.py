from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

import requests

from pipeline_v5_deployable.s0_brain.config import AppConfig, get_config
from pipeline_v5_deployable.s0_brain.utils import extract_phone, normalize_phone, parse_datetime, read_json, write_json


def search_call_for_phone(config: AppConfig, phone: str | None, ticket_time: str | None) -> dict[str, Any] | None:
    clean_phone = normalize_phone(phone)
    ticket_dt = parse_datetime(ticket_time)
    if not clean_phone or not ticket_dt:
        return None

    params = {
        "perPage": 50,
        "sort": "desc",
        "type": "call",
        "filters": f'{{"user.phone":"{clean_phone}"}}',
    }
    try:
        response = requests.get(
            "https://contact-center.filum.ai/conversations",
            headers=config.filum_headers,
            params=params,
            timeout=15,
        )
        response.raise_for_status()
        calls = response.json().get("items", [])
    except Exception as exc:
        print(f"  call search failed for {clean_phone}: {exc}")
        return None

    candidates: list[dict[str, Any]] = []
    for call in calls:
        call_dt = parse_datetime(call.get("createdAt") or call.get("created_at"))
        if not call_dt:
            continue
        diff = abs(call_dt - ticket_dt)
        if diff.total_seconds() > 7200:
            continue

        call_id = call.get("_id") or call.get("id")
        recording_url = None
        duration = 0
        if call_id:
            try:
                detail_url = f"https://contact-center.filum.ai/conversations/{call_id}"
                detail_response = requests.get(detail_url, headers=config.filum_headers, timeout=10)
                if detail_response.status_code == 200:
                    full_call = detail_response.json()
                    meta = full_call.get("meta") or {}
                    call_meta = meta.get("call") or meta.get("alohub") or {}
                    recording_url = call_meta.get("recordingUrl")
                    duration = call_meta.get("duration") or 0
                    last_msg = full_call.get("lastMessage") or {}
                    recording = last_msg.get("recording") or {}
                    recording_url = recording_url or recording.get("url")
                    duration = duration or recording.get("durationSeconds") or 0
            except Exception:
                pass

        candidates.append(
            {
                "call_id": call_id,
                "call_time": call.get("createdAt") or call.get("created_at"),
                "recording_url": recording_url or "",
                "call_url_record": recording_url or "",
                "duration": duration,
                "diff_seconds": diff.total_seconds(),
            }
        )

    if not candidates:
        return None
    candidates.sort(key=lambda item: (not item.get("recording_url"), item.get("diff_seconds", 999999)))
    return candidates[0]


def process_ticket(config: AppConfig, ticket: dict[str, Any]) -> dict[str, Any]:
    phone = extract_phone(ticket.get("user_phone"), ticket.get("transcript_markdown"))
    ticket["call_info"] = search_call_for_phone(config, phone, ticket.get("created") or ticket.get("closed"))
    return ticket


def run(config: AppConfig) -> dict:
    config.require_filum()
    hybrid = read_json(config.result_dir / "S4_ChatWithPhone.json", default=[])
    pure_call = read_json(config.result_dir / "S4_PureCall.json", default=[])

    for item in hybrid:
        item["original_s4_route"] = "ChatWithPhone"
    for item in pure_call:
        item["original_s4_route"] = "PureCall"

    pool = hybrid + pure_call
    if not pool:
        output = write_json(config.result_dir / "S5_CallRecords.json", [])
        print(f"[S5] No call candidates -> {output}")
        return {"call_candidates": 0, "matched_calls": 0, "output": str(output)}

    print(f"[S5] Searching call records for {len(pool)} tickets...")
    enriched: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(process_ticket, config, ticket) for ticket in pool]
        for idx, future in enumerate(as_completed(futures), 1):
            enriched.append(future.result())
            if idx % 5 == 0 or idx == len(pool):
                print(f"  checked {idx}/{len(pool)}")

    matched = sum(1 for ticket in enriched if ticket.get("call_info"))
    output = write_json(config.result_dir / "S5_CallRecords.json", enriched)
    print(f"[S5] Matched {matched}/{len(enriched)} calls -> {output}")
    return {"call_candidates": len(enriched), "matched_calls": matched, "output": str(output)}


if __name__ == "__main__":
    run(get_config())

