from __future__ import annotations

import requests

from pipeline_v5_deployable.s0_brain.config import AppConfig, get_config
from pipeline_v5_deployable.s0_brain.history import processed_ticket_ids
from pipeline_v5_deployable.s0_brain.utils import write_json


def run(config: AppConfig) -> dict:
    config.require_filum()
    processed_ids = processed_ticket_ids(config)
    print(
        f"[S1] Fetching {config.batch_size} new tickets from Filum, "
        f"start page {config.start_page}, history={len(processed_ids)} tickets..."
    )

    url = "https://api.filum.ai/tickets"
    selected_tickets: list[dict] = []
    seen_ids: set[str] = set()
    skipped_history = 0
    skipped_duplicate = 0
    page = config.start_page

    while len(selected_tickets) < config.batch_size:
        params = {
            "page": page,
            "per_page": min(config.per_page, 100),
            "with_users": "true",
        }
        response = requests.get(url, headers=config.filum_headers, params=params, timeout=20)
        response.raise_for_status()
        tickets = response.json().get("items", [])
        if not tickets:
            break

        added = 0
        for ticket in tickets:
            ticket_id = str(ticket.get("id") or "")
            if not ticket_id:
                continue
            if ticket_id in seen_ids:
                skipped_duplicate += 1
                continue
            seen_ids.add(ticket_id)
            if ticket_id in processed_ids:
                skipped_history += 1
                continue
            selected_tickets.append(ticket)
            added += 1
            if len(selected_tickets) >= config.batch_size:
                break

        print(f"  page {page}: fetched={len(tickets)}, added={added}, selected={len(selected_tickets)}")
        page += 1

    output = write_json(config.result_dir / "S1_RawTickets.json", selected_tickets)
    print(
        f"[S1] Done: {len(selected_tickets)} new tickets -> {output} "
        f"(skipped_history={skipped_history}, skipped_duplicate={skipped_duplicate})"
    )
    if len(selected_tickets) < config.batch_size:
        print(f"[S1] Warning: only found {len(selected_tickets)}/{config.batch_size} new tickets.")
    return {
        "raw_tickets": len(selected_tickets),
        "skipped_history": skipped_history,
        "skipped_duplicate": skipped_duplicate,
        "output": str(output),
    }


if __name__ == "__main__":
    run(get_config())


