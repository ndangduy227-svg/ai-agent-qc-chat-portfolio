from __future__ import annotations

from pathlib import Path


STEP_OUTPUTS = {
    "s1": ["S1_RawTickets.json"],
    "s2": ["S2_FilteredTickets.json"],
    "s3": ["S3_Transcripts.json"],
    "s4": ["S4_ChatOnly.json", "S4_ChatWithPhone.json", "S4_PureCall.json"],
    "s5": ["S5_CallRecords.json"],
    "s6": ["ready_to_llm.json"],
    "s7": ["pure_call_analyzed.json", "need_to_llm.json"],
    "s9": ["master_final_report.json"],
    "s10": [],
}


def missing_outputs(result_dir: Path, step: str) -> list[str]:
    return [name for name in STEP_OUTPUTS.get(step, []) if not (result_dir / name).exists()]


