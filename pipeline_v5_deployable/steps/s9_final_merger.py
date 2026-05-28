from __future__ import annotations

from typing import Any

from pipeline_v5_deployable.s0_brain.config import AppConfig, get_config
from pipeline_v5_deployable.s0_brain.utils import flatten_analysis, read_json, write_json


FINAL_FIELDS = [
    "case_qc_id",
    "conv_id",
    "user_phone",
    "user_name",
    "agent_name",
    "BU",
    "sản_phẩm_quan_tâm",
    "dịch_vụ_KH_quan_tâm",
    "lý_do_kh_từ_chối",
    "time_ticket",
    "case_qc_type",
    "time_qc_case_created",
    "batch_qc_name",
    "call_url_record",
    "call_duration",
    "conv_id_call",
    "call_time",
    "LLM Analysis Phase 1",
    "LLM Analysis Phase 2",
    "LLM Analysis Phase 3",
    "LLM Analysis Phase 4",
    "AI_AGENT_QC_TECHNICAL",
    "Agent_QC_Overview",
    "Phase 1 Recap",
    "Phase 1: Score",
    "Tỷ trọng AI phase 1",
    "Phase 1: AI Score",
    "Phase 1: Human Score",
    "Phase 1: Error Tag",
    "Phase 2 Recap",
    "Phase 2: Score",
    "Tỷ trọng AI phase 1_2",
    "Phase 2: AI Score",
    "Phase 2: Human Score",
    "Phase 2: Error Tag",
    "Phase 3 Recap",
    "Phase 3: Score",
    "Tỷ trọng AI phase 1_3",
    "Phase 3: AI Score",
    "Phase 3: Human Score",
    "Phase 3: Error Tag",
    "GẮN TAG SAI?",
    "Tag đúng *",
    "Recap phase 4",
    "Agent Name",
    "Recap việc sử dụng Skill và Tools của AI Agent",
    "Error_Tag_Ai_Agent",
    "comment_suggestion",
]


def choose_llm_file(config: AppConfig) -> tuple[str, list[dict[str, Any]]]:
    candidates = ["need_to_llm_analyzed_real.json"]
    for filename in candidates:
        path = config.result_dir / filename
        if path.exists():
            return filename, read_json(path, default=[])
    return "", []


def index_by_case_id(records: list[dict[str, Any]], source_name: str) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for record in records:
        case_qc_id = record.get("case_qc_id")
        if not case_qc_id:
            raise RuntimeError(f"{source_name} has a record without case_qc_id")
        case_qc_id = str(case_qc_id)
        if case_qc_id in indexed:
            raise RuntimeError(f"{source_name} has duplicate case_qc_id: {case_qc_id}")
        indexed[case_qc_id] = record
    return indexed


def final_record(record: dict[str, Any]) -> dict[str, Any]:
    flattened = flatten_analysis(record)
    return {field: flattened.get(field) for field in FINAL_FIELDS}


def run(config: AppConfig) -> dict:
    pure_call = read_json(config.result_dir / "pure_call_analyzed.json", default=[])
    need_to_llm = read_json(config.result_dir / "need_to_llm.json", default=[])
    llm_filename, llm_records = choose_llm_file(config)
    if not llm_filename:
        print("[S9] Warning: no LLM analyzed file found; merging PureCall only.")

    merged_llm: list[dict[str, Any]] = []
    if llm_filename:
        base_by_case_id = index_by_case_id(need_to_llm, "need_to_llm.json")
        analyzed_by_case_id = index_by_case_id(llm_records, llm_filename)
        missing_analysis = sorted(set(base_by_case_id) - set(analyzed_by_case_id))
        extra_analysis = sorted(set(analyzed_by_case_id) - set(base_by_case_id))
        if missing_analysis:
            raise RuntimeError(
                f"{llm_filename} is missing {len(missing_analysis)} cases from need_to_llm.json: "
                f"{', '.join(missing_analysis[:10])}"
            )
        if extra_analysis:
            raise RuntimeError(
                f"{llm_filename} has {len(extra_analysis)} unknown cases not in need_to_llm.json: "
                f"{', '.join(extra_analysis[:10])}"
            )

        merged_llm = [
            {**base_record, **analyzed_by_case_id[case_qc_id]}
            for case_qc_id, base_record in base_by_case_id.items()
        ]

    master = [final_record(record) for record in pure_call + merged_llm]
    output = write_json(config.result_dir / "master_final_report.json", master)
    print(
        f"[S9] PureCall={len(pure_call)}, NeedToLLM={len(need_to_llm)}, "
        f"LLM={len(llm_records)} ({llm_filename or 'none'}) -> {output}"
    )
    return {"master_records": len(master), "output": str(output)}


if __name__ == "__main__":
    run(get_config())


