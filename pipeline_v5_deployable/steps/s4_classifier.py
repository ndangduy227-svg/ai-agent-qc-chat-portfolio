from __future__ import annotations

from pipeline_v5_deployable.s0_brain.config import AppConfig, get_config
from pipeline_v5_deployable.s0_brain.utils import extract_phone, read_json, write_json


API_SOURCES = {
    "GIA KHO - API BINH LUAN",
    "GIA KHO - API DANH GIA ZNS",
    "GIA KHO - API TRA THANG",
    "GIA KHO - API TRA GOP",
    "GIA KHO - API THU CU DOI MOI",
    "GIA KHO - API THU CU KHONG DOI MOI",
    "GIA KHO - API KH DN",
    "GIA KHO - API DON DAT SR",
    "GIA KHO - API REVIEW",
    "GIA KHO - API PRE ORDER",
    "GIA KHO - INVOICE KIOT GROWTH",
    "GIAKHO - Facebook Dienthoaigiakho 121",
    "GIAKHO - Facebook Dienthoaigiakho 1247",
    "GIAKHO - Facebook Dienthoaigiakho 120",
    "GIAKHO - Facebook Dienthoaigiakho 947",
    "GIAKHO - Email hotro@giakho.vn",
    "GIAKHO - Email cskh@dienthoaigiakho.vn",
    "GIAKHO - Email khachhangdoanhnghiep@giakho.vn",
    "GIAKHO - Email doanhnghiep@dienthoaigiakho.vn",
    "GIAKHO - INSTAGRAM",
    "CARECENTER - API BINH LUAN",
    "CARECENTER - API DANH GIA ZNS",
    "CARECENTER - API REVIEW",
    "CARECENTER - INVOICE KIOT CARE",
    "CARECENTER - API DON DAT SR",
    "CARECENTER - API THU CU DOI MOI",
    "CARECENTER - API THU CU KHONG DOI MOI",
    "CARECENTER - API DAT LICH CO SP",
    "CARECENTER - API DAT LICH KHONG CO SP",
    "CARECENTER - API MUA NGAY",
}


def is_pure_call(ticket: dict) -> bool:
    subject = str(ticket.get("subject") or "").upper()
    if "ALOHUB" in subject:
        return True
    if ticket.get("installed_source_id") == 5866:
        return True
    source_field = (ticket.get("custom_fields") or {}).get("169")
    return source_field in API_SOURCES


def run(config: AppConfig) -> dict:
    tickets = read_json(config.result_dir / "S3_Transcripts.json")
    chat_only: list[dict] = []
    chat_with_phone: list[dict] = []
    pure_call: list[dict] = []

    for ticket in tickets:
        transcript = ticket.get("transcript_markdown") or ""
        has_text = "[USER]" in transcript or "[AGENT]" in transcript or "[ASSISTANT]" in transcript
        has_phone = bool(extract_phone(ticket.get("user_phone"), transcript))

        if is_pure_call(ticket):
            ticket["case_qc_type"] = "PureCall"
            pure_call.append(ticket)
        elif has_text and has_phone:
            ticket["case_qc_type"] = "ChatWithPhone"
            chat_with_phone.append(ticket)
        elif has_text:
            ticket["case_qc_type"] = "ChatOnly"
            chat_only.append(ticket)
        else:
            ticket["case_qc_type"] = "PureCall"
            pure_call.append(ticket)

    outputs = {
        "S4_ChatOnly.json": chat_only,
        "S4_ChatWithPhone.json": chat_with_phone,
        "S4_PureCall.json": pure_call,
    }
    for filename, payload in outputs.items():
        write_json(config.result_dir / filename, payload)

    print(f"[S4] ChatOnly={len(chat_only)}, ChatWithPhone={len(chat_with_phone)}, PureCall={len(pure_call)}")
    return {
        "chat_only": len(chat_only),
        "chat_with_phone": len(chat_with_phone),
        "pure_call": len(pure_call),
    }


if __name__ == "__main__":
    run(get_config())


