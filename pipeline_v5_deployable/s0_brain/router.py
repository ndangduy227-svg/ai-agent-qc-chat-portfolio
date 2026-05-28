from __future__ import annotations

import argparse
import importlib
import sys
from datetime import datetime
from typing import Any

from pipeline_v5_deployable.s0_brain.config import AppConfig, get_config
from pipeline_v5_deployable.s0_brain.validators import missing_outputs
from pipeline_v5_deployable.s0_brain.utils import write_json


STEP_MODULES = {
    "s1": "pipeline_v5_deployable.steps.s1_fetch_tickets",
    "s2": "pipeline_v5_deployable.steps.s2_filter_null_conv",
    "s3": "pipeline_v5_deployable.steps.s3_fetch_transcripts",
    "s4": "pipeline_v5_deployable.steps.s4_classifier",
    "s5": "pipeline_v5_deployable.steps.s5_fetch_call_records",
    "s6": "pipeline_v5_deployable.steps.s6_final_aggregator",
    "s7": "pipeline_v5_deployable.steps.s7_data_splitter",
    "s9": "pipeline_v5_deployable.steps.s9_final_merger",
    "s10": "pipeline_v5_deployable.steps.s10_lark_publisher",
}

BASE_SEQUENCE = ["s1", "s2", "s3", "s4", "s5", "s6", "s7", "s9", "s10"]


def run_step(step: str, config: AppConfig) -> dict[str, Any]:
    module_name = STEP_MODULES[step]
    module = importlib.import_module(module_name)
    print(f"\n=== Running {step} ({module_name}) ===")
    result = module.run(config)
    missing = missing_outputs(config.result_dir, step)
    if missing:
        raise RuntimeError(f"{step} did not produce expected output(s): {', '.join(missing)}")
    return {"step": step, "result": result, "completed_at": datetime.now().isoformat(timespec="seconds")}


def selected_sequence(from_step: str, to_step: str) -> list[str]:
    sequence = list(BASE_SEQUENCE)
    if from_step not in sequence:
        raise ValueError(f"Unknown --from-step '{from_step}' for current sequence: {sequence}")
    if to_step not in sequence:
        raise ValueError(f"Unknown --to-step '{to_step}' for current sequence: {sequence}")
    start = sequence.index(from_step)
    end = sequence.index(to_step)
    if start > end:
        raise ValueError("--from-step must come before --to-step")
    return sequence[start : end + 1]


def write_manifest(config: AppConfig, entries: list[dict[str, Any]], status: str) -> None:
    payload = {
        "run_id": config.run_id,
        "result_dir": str(config.result_dir),
        "status": status,
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "steps": entries,
    }
    write_json(config.result_dir / "manifest.json", payload)


def cmd_run(args: argparse.Namespace) -> None:
    config = get_config(
        run_id=args.run_id,
        batch_size=args.batch_size,
        start_page=args.start_page,
    )
    default_to = "s7"
    sequence = selected_sequence(args.from_step, args.to_step or default_to)
    print(f"Run ID: {config.run_id}")
    print(f"Result dir: {config.result_dir}")
    print(f"Sequence: {' -> '.join(sequence)}")

    entries: list[dict[str, Any]] = []
    try:
        for step in sequence:
            entries.append(run_step(step, config))
            write_manifest(config, entries, "running")
        write_manifest(config, entries, "completed")
    except Exception:
        write_manifest(config, entries, "failed")
        raise


def cmd_step(args: argparse.Namespace) -> None:
    config = get_config(run_id=args.run_id, batch_size=args.batch_size, start_page=args.start_page)
    entry = run_step(args.step, config)
    write_manifest(config, [entry], "step_completed")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Portable Filum QC Pipeline V5 router")
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="Run a sequence of pipeline steps")
    run_parser.add_argument("--run-id")
    run_parser.add_argument("--batch-size", type=int)
    run_parser.add_argument("--start-page", type=int)
    run_parser.add_argument("--from-step", default="s1", choices=BASE_SEQUENCE)
    run_parser.add_argument("--to-step", choices=BASE_SEQUENCE)
    run_parser.set_defaults(func=cmd_run)

    step_parser = sub.add_parser("step", help="Run exactly one step for an existing run")
    step_parser.add_argument("step", choices=list(STEP_MODULES.keys()))
    step_parser.add_argument("--run-id", required=True)
    step_parser.add_argument("--batch-size", type=int)
    step_parser.add_argument("--start-page", type=int)
    step_parser.set_defaults(func=cmd_step)

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main(sys.argv[1:])


