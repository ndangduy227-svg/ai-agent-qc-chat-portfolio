# AI Agent QC Chat Pipeline

Portfolio-ready case study and runnable Python pipeline for quality-control review of customer chat/call conversations.

The project turns raw support tickets into structured QC reports by fetching tickets, enriching transcripts, classifying chat/call cases, preparing an LLM review batch, merging model analysis back into a final report, and optionally publishing the result to Lark Bitable.

## Why This Exists

Manual QC for customer conversations is slow, inconsistent, and hard to scale. This pipeline separates deterministic data work from LLM judgment:

1. Python scripts fetch, normalize, classify, and validate data.
2. A compact LLM skill and rubric guide external AI analysis.
3. A strict merge step checks every `case_qc_id` before producing the final report.
4. Publishing is isolated until the report has been reviewed.

## What It Does

- Fetches ticket batches from Filum.
- Pulls full conversation transcripts, including AI reasoning and tool logs when present.
- Classifies cases as `ChatOnly`, `ChatWithPhone`, or `PureCall`.
- Matches phone-call records when a customer phone number is available.
- Splits data into `need_to_llm.json` and `pure_call_analyzed.json`.
- Uses an LLM-ready QC skill and compact KB for phase-by-phase scoring.
- Merges analyzed JSON into `master_final_report.json`.
- Publishes reviewed reports to Lark Bitable.

## Architecture

```mermaid
flowchart LR
  A["Filum Tickets"] --> B["S1 Fetch Tickets"]
  B --> C["S2 Filter Invalid Cases"]
  C --> D["S3 Fetch Transcripts"]
  D --> E["S4 Classify Chat/Call"]
  E --> F["S5 Match Call Records"]
  F --> G["S6 Aggregate"]
  G --> H["S7 Split Data"]
  H --> I["External LLM QC Review"]
  H --> J["Pure Call Baseline"]
  I --> K["S9 Merge + Validate"]
  J --> K
  K --> L["master_final_report.json"]
  L --> M["S10 Publish to Lark"]
```

## Repository Layout

```text
pipeline_v5_deployable/
  s0_brain/        Shared config, router, validators, utilities
  steps/           Pipeline steps S1-S7, S9, S10
  llm_kb/          Compact QC rubric and policy references
  docs/            Operational workflow notes
  llm_analysis_skill.md

sample_data/       Anonymized synthetic examples
docs/              Portfolio case study and architecture notes
```

## Quick Start

```powershell
Copy-Item .\.env.example .\.env
notepad .\.env
powershell -ExecutionPolicy Bypass -File .\pipeline_v5_deployable\install_deps.ps1
python -m pipeline_v5_deployable.s0_brain.router --help
```

Prepare a QC batch:

```powershell
python -m pipeline_v5_deployable.s0_brain.router run --run-id demo_50_p1 --batch-size 50 --start-page 1
```

After external LLM analysis, save the returned JSON as:

```text
v5_results/demo_50_p1/need_to_llm_analyzed_real.json
```

Merge the final report:

```powershell
python -m pipeline_v5_deployable.s0_brain.router step s9 --run-id demo_50_p1
```

Publish only after reviewing `master_final_report.json`:

```powershell
python -m pipeline_v5_deployable.s0_brain.router step s10 --run-id demo_50_p1
```

## LLM Review Contract

Send these files to the external LLM:

- `v5_results/{run_id}/need_to_llm.json`
- `pipeline_v5_deployable/llm_analysis_skill.md`
- `pipeline_v5_deployable/llm_kb/`

The LLM must return one JSON array with the same `case_qc_id` values. S9 rejects missing or unknown cases.

## Case Study

Read the full write-up here:

- [Case Study](docs/CASE_STUDY.md)
- [Architecture Notes](docs/ARCHITECTURE.md)

## Privacy Note

This public version intentionally excludes real transcripts, customer identifiers, production outputs, and secrets. The sample files are synthetic and anonymized.
