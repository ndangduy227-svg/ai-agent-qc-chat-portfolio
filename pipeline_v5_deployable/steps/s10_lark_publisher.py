from __future__ import annotations

import json
import shutil
from datetime import datetime
from typing import Any

import requests

from pipeline_v5_deployable.s0_brain.config import AppConfig, get_config
from pipeline_v5_deployable.s0_brain.history import record_history
from pipeline_v5_deployable.s0_brain.utils import call_recording_url, chunked, read_json, write_json


def get_tenant_access_token(config: AppConfig) -> str | None:
    config.require_lark()
    url = "https://open.larksuite.com/open-apis/auth/v3/tenant_access_token/internal"
    payload = {"app_id": config.lark_app_id, "app_secret": config.lark_app_secret}
    response = requests.post(url, json=payload, timeout=15)
    response.raise_for_status()
    return response.json().get("tenant_access_token")


def lark_payload(response: requests.Response, context: str) -> dict[str, Any]:
    if response.status_code != 200:
        raise RuntimeError(f"{context} failed: {response.text}")
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(f"{context} returned non-JSON response: {response.text}") from exc
    if payload.get("code") != 0:
        raise RuntimeError(f"{context} failed: {response.text}")
    return payload


def get_lark_fields(config: AppConfig, headers: dict[str, str]) -> dict[str, int]:
    url = (
        "https://open.larksuite.com/open-apis/bitable/v1/apps/"
        f"{config.lark_app_token}/tables/{config.lark_table_id}/fields"
    )
    fields: dict[str, int] = {}
    params: dict[str, Any] = {"page_size": 100}

    while True:
        response = requests.get(url, headers=headers, params=params, timeout=20)
        payload = lark_payload(response, "Lark field schema")
        data = payload.get("data") or {}
        for item in data.get("items") or []:
            field_name = item.get("field_name")
            field_type = item.get("type")
            if field_name and field_type is not None:
                fields[str(field_name)] = int(field_type)
        if not data.get("has_more"):
            return fields
        params["page_token"] = data.get("page_token")


def existing_record_ids(
    config: AppConfig,
    headers: dict[str, str],
    target_case_ids: set[str],
) -> list[str]:
    if not target_case_ids:
        return []

    url = (
        "https://open.larksuite.com/open-apis/bitable/v1/apps/"
        f"{config.lark_app_token}/tables/{config.lark_table_id}/records"
    )
    params: dict[str, Any] = {"page_size": 100}
    record_ids: list[str] = []

    while True:
        response = requests.get(url, headers=headers, params=params, timeout=20)
        payload = lark_payload(response, "Lark list records")
        data = payload.get("data") or {}
        for item in data.get("items") or []:
            fields = item.get("fields") or {}
            case_qc_id = str(fields.get("case_qc_id") or "")
            if case_qc_id in target_case_ids and item.get("record_id"):
                record_ids.append(str(item["record_id"]))
        if not data.get("has_more"):
            return record_ids
        params["page_token"] = data.get("page_token")


def delete_records(config: AppConfig, headers: dict[str, str], record_ids: list[str]) -> int:
    if not record_ids:
        return 0

    url = (
        "https://open.larksuite.com/open-apis/bitable/v1/apps/"
        f"{config.lark_app_token}/tables/{config.lark_table_id}/records/batch_delete"
    )
    deleted = 0
    for idx, chunk in enumerate(chunked(record_ids, 100), 1):
        response = requests.post(url, headers=headers, json={"records": chunk}, timeout=30)
        lark_payload(response, f"Lark delete chunk {idx}")
        deleted += len(chunk)
    return deleted


def number_or_none(value: Any) -> int | float | None:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return value
    text = str(value)
    try:
        if ":" in text:
            parts = [int(part) for part in text.split(":")]
            if len(parts) == 3:
                return parts[0] * 3600 + parts[1] * 60 + parts[2]
            if len(parts) == 2:
                return parts[0] * 60 + parts[1]
        number = float(text)
        return int(number) if number.is_integer() else number
    except Exception:
        return None


def lark_url(value: Any) -> dict[str, str] | None:
    if value in (None, ""):
        return None
    url = str(value).strip()
    if not url:
        return None
    return {"text": "Link ghi âm", "link": url}


def build_fields(record: dict[str, Any], table_fields: dict[str, int]) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for field_name, field_type in table_fields.items():
        if field_name == "call_url_record":
            value = lark_url(call_recording_url(None, record))
        elif field_type == 15:
            value = lark_url(record.get(field_name))
        elif field_type == 2:
            value = number_or_none(record.get(field_name))
        else:
            value = record.get(field_name)
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)

        if value not in (None, ""):
            fields[field_name] = value
    return fields


def archive_published_json(config: AppConfig, published_count: int) -> dict[str, str]:
    source = config.result_dir / "master_final_report.json"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_dir = config.result_root / "_published" / config.run_id
    archive_dir.mkdir(parents=True, exist_ok=True)

    published_json = archive_dir / f"master_final_report.published_{timestamp}.json"
    shutil.copy2(source, published_json)

    receipt = {
        "run_id": config.run_id,
        "published_at": datetime.now().isoformat(timespec="seconds"),
        "published_count": published_count,
        "lark_app_token": config.lark_app_token,
        "lark_table_id": config.lark_table_id,
        "source": str(source),
        "published_json": str(published_json),
    }
    receipt_path = archive_dir / f"publish_receipt_{timestamp}.json"
    write_json(receipt_path, receipt)
    return {"published_json": str(published_json), "receipt": str(receipt_path)}


def run(config: AppConfig) -> dict:
    token = get_tenant_access_token(config)
    if not token:
        raise RuntimeError("Could not get Lark tenant access token")

    dataset = read_json(config.result_dir / "master_final_report.json", default=[])
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    url = (
        "https://open.larksuite.com/open-apis/bitable/v1/apps/"
        f"{config.lark_app_token}/tables/{config.lark_table_id}/records/batch_create"
    )

    table_fields = get_lark_fields(config, headers)
    if not table_fields:
        raise RuntimeError("Lark table has no writable fields or schema could not be loaded")

    target_case_ids = {str(record.get("case_qc_id")) for record in dataset if record.get("case_qc_id")}
    old_record_ids = existing_record_ids(config, headers, target_case_ids)
    deleted = delete_records(config, headers, old_record_ids)
    if deleted:
        print(f"[S10] Deleted {deleted} existing records with matching case_qc_id")

    records = [{"fields": build_fields(record, table_fields)} for record in dataset]
    synced = 0
    for idx, chunk in enumerate(chunked(records, 100), 1):
        response = requests.post(url, headers=headers, json={"records": chunk}, timeout=30)
        lark_payload(response, f"Lark chunk {idx}")
        synced += len(chunk)
        print(f"[S10] Synced chunk {idx}: {len(chunk)} records")

    history_count = record_history(config, dataset, "published")
    archive = archive_published_json(config, synced)
    print(f"[S10] Published {synced} records to Lark")
    print(f"[S10] History updated: {history_count} published tickets")
    print(f"[S10] Published JSON archived: {archive['published_json']}")
    return {"published": synced, "history_published": history_count, **archive}


if __name__ == "__main__":
    run(get_config(publish_enabled=True))


