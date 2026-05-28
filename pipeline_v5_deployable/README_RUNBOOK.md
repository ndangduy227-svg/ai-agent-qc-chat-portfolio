# Pipeline V5 Runbook

This folder is the runnable pipeline package. It is designed to be portable: copy the repository, create `.env`, install dependencies, and run the router commands.

## Setup

```powershell
Copy-Item .\.env.example .\.env
notepad .\.env
powershell -ExecutionPolicy Bypass -File .\pipeline_v5_deployable\install_deps.ps1
```

Minimum config for S1-S7:

```text
FILUM_ORG_ID=...
FILUM_TOKEN=...
```

Additional config for S10 publishing:

```text
LARK_APP_ID=...
LARK_APP_SECRET=...
LARK_APP_TOKEN=...
LARK_TABLE_ID=...
```

## Prepare Batch

```powershell
python -m pipeline_v5_deployable.s0_brain.router run --run-id demo_50_p1 --batch-size 50 --start-page 1
```

Default `run` stops at S7. Main outputs:

```text
v5_results/demo_50_p1/need_to_llm.json
v5_results/demo_50_p1/pure_call_analyzed.json
```

## External LLM Review

Send the LLM:

```text
v5_results/demo_50_p1/need_to_llm.json
pipeline_v5_deployable/llm_analysis_skill.md
pipeline_v5_deployable/llm_kb/
```

Save the returned JSON array as:

```text
v5_results/demo_50_p1/need_to_llm_analyzed_real.json
```

## Merge

```powershell
python -m pipeline_v5_deployable.s0_brain.router step s9 --run-id demo_50_p1
```

Output:

```text
v5_results/demo_50_p1/master_final_report.json
```

## Publish

Review `master_final_report.json` first, then publish:

```powershell
python -m pipeline_v5_deployable.s0_brain.router step s10 --run-id demo_50_p1
```

## Troubleshooting

- If S9 says the analyzed file has unknown cases, check that `need_to_llm.json` and `need_to_llm_analyzed_real.json` belong to the same `run_id`.
- If S9 says cases are missing, the LLM did not return every `case_qc_id`.
- If Filum returns 401/403, refresh `FILUM_TOKEN`.
- If Lark publishing fails, check the `LARK_*` variables and table fields.
