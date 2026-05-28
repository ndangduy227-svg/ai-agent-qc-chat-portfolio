from __future__ import annotations

from pipeline_v5_deployable.s0_brain.config import AppConfig, get_config
from pipeline_v5_deployable.s0_brain.utils import read_json, write_json


def run(config: AppConfig) -> dict:
    input_path = config.result_dir / "S1_RawTickets.json"
    tickets = read_json(input_path)
    filtered = [ticket for ticket in tickets if ticket.get("conversation_id")]
    removed = len(tickets) - len(filtered)

    output = write_json(config.result_dir / "S2_FilteredTickets.json", filtered)
    print(f"[S2] Kept {len(filtered)}/{len(tickets)} tickets, removed {removed} null conversation_id -> {output}")
    return {"filtered_tickets": len(filtered), "removed": removed, "output": str(output)}


if __name__ == "__main__":
    run(get_config())


