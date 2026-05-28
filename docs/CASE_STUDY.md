# Case Study: AI-Assisted QC Pipeline for Customer Conversations

## Problem

Customer support and sales teams need to review chat and call quality, but manual QC is slow and inconsistent. The raw data is also fragmented across tickets, transcripts, AI tool logs, call metadata, and final reporting tables.

## Goal

Build a repeatable pipeline that prepares review-ready conversation batches, lets an LLM evaluate qualitative performance with a strict rubric, validates the output, and publishes a clean QC report.

## Solution

The pipeline uses deterministic Python steps for data handling and leaves subjective judgment to a controlled LLM review layer.

- S1-S3 collect tickets and transcripts.
- S4-S5 classify chat/call cases and enrich call metadata.
- S6-S7 produce review-ready JSON files.
- An external LLM reviews only the cases that require conversation analysis.
- S9 validates and merges LLM results with pure-call cases.
- S10 publishes the reviewed report to Lark.

## Key Design Decisions

- The LLM is outside the main fetch pipeline to avoid rate-limit, schema, and retry failures blocking data preparation.
- S9 performs strict `case_qc_id` matching so missing or extra LLM outputs fail fast.
- The compact `llm_kb/` folder keeps the LLM focused on scoring rules instead of sending a large noisy knowledge base.
- Publishing is a separate step so humans can inspect `master_final_report.json` first.

## Impact

The project converts a manual QC workflow into a semi-automated process with clear checkpoints:

- Faster batch preparation.
- More consistent QC rubrics.
- Better auditability through intermediate JSON artifacts.
- Safer publishing because merge and schema issues surface before Lark sync.

## What I Would Improve Next

- Add a small UI for batch creation, LLM upload, merge, and publish.
- Add automated schema validation for LLM output before S9.
- Add anonymization utilities for safer internal sharing.
- Add tests with mocked Filum and Lark APIs.
