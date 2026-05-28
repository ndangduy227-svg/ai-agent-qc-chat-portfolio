# Architecture Notes

## Pipeline Stages

| Step | File | Purpose |
| --- | --- | --- |
| S1 | `s1_fetch_tickets.py` | Fetch raw ticket data from Filum |
| S2 | `s2_filter_null_conv.py` | Remove unusable records |
| S3 | `s3_fetch_transcripts.py` | Fetch conversation transcripts and logs |
| S4 | `s4_classifier.py` | Classify cases into chat/call buckets |
| S5 | `s5_fetch_call_records.py` | Match call records by phone and ticket time |
| S6 | `s6_final_aggregator.py` | Build `ready_to_llm.json` |
| S7 | `s7_data_splitter.py` | Split pure-call cases from LLM-required cases |
| S9 | `s9_final_merger.py` | Validate and merge LLM analysis |
| S10 | `s10_lark_publisher.py` | Publish final report to Lark Bitable |

## File Contract

Each run writes to:

```text
v5_results/{run_id}/
```

Important files:

```text
need_to_llm.json
pure_call_analyzed.json
need_to_llm_analyzed_real.json
master_final_report.json
manifest.json
```

## Safety Boundaries

- API credentials are loaded from `.env`.
- Output folders are ignored by Git.
- LLM output is merged only when `case_qc_id` matches the prepared input.
- Publishing is separated from analysis.
