# Pipeline V5 Script Map

Tai lieu nay mo ta vai tro toan bo script trong `pipeline_v5_deployable/`. Huong van hanh chinh: script tu dong lay va chuan bi data, buoc LLM lam ben ngoai bang bat ky AI nao, sau do script hop nhat va ban Lark.

## S0 Brain

### `s0_brain/config.py`

Config trung tam:

- Tu tinh `BASE_DIR`, khong hard-code `C:\Users\...`.
- Doc `.env` o repo root.
- Tao output theo `v5_results/{run_id}`.
- Doc env: `FILUM_ORG_ID`, `FILUM_TOKEN`, `LARK_*`, `V5_*`.
- Cung cap `require_filum()` va `require_lark()`.

### `s0_brain/utils.py`

Helper dung chung:

- Doc/ghi JSON UTF-8.
- Chuan hoa phone.
- Parse datetime.
- Lay recording link tu nhieu alias.
- `flatten_analysis()` chuyen schema nested cua LLM thanh flat fields de publish Lark.

### `s0_brain/router.py`

Entrypoint chay pipeline:

- `run`: chay mot chuoi step. Mac dinh dung o S7 de phuc vu manual LLM.
- `step`: chay dung mot step cho run co san.
- Ghi `manifest.json`.

Command chinh:

```powershell
python -m pipeline_v5_deployable.s0_brain.router run --batch-size 50 --start-page 1
```

### `s0_brain/validators.py`

Dinh nghia file output bat buoc sau tung step de router phat hien loi som.

### `llm_analysis_skill.md`

Skill/prompt dua cho AI ngoai khi phan tich `need_to_llm.json`.

### `llm_kb/`

KB gon de gui kem skill cho AI ngoai. Dung bo nay thay vi day toan bo `knowledge_base/` vao prompt.

### `ENV_EXAMPLE.txt`

Mau bien moi truong. Copy sang `.env` o repo root roi dien secret that.

## Steps

### `steps/s1_fetch_tickets.py`

Lay ticket tho tu Filum.

Output:

```text
S1_RawTickets.json
```

### `steps/s2_filter_null_conv.py`

Loc ticket thieu `conversation_id`.

Input:

```text
S1_RawTickets.json
```

Output:

```text
S2_FilteredTickets.json
```

### `steps/s3_fetch_transcripts.py`

Fetch transcript cho tung conversation.

Input:

```text
S2_FilteredTickets.json
```

Output:

```text
S3_Transcripts.json
```

Transcript giu bang chung:

- `[USER]`
- `[AGENT]`
- `[ASSISTANT]`
- `[AI_REASONING]`
- `[TOOL_CALL]`
- `[TOOL_RESULT]`

### `steps/s4_classifier.py`

Chia ticket thanh:

```text
S4_ChatOnly.json
S4_ChatWithPhone.json
S4_PureCall.json
```

Logic:

- `ChatOnly`: co chat, khong co phone.
- `ChatWithPhone`: co chat va co phone.
- `PureCall`: nguon call/API hoac khong co text chat ro.

### `steps/s5_fetch_call_records.py`

Match call record cho `ChatWithPhone` va `PureCall`.

Output:

```text
S5_CallRecords.json
```

Lay them:

- `call_id`
- `call_time`
- `recording_url`
- `call_url_record`
- `duration`
- `diff_seconds`

Ghi chu: V5 da fix API sort, dung `sort=desc`.

### `steps/s6_final_aggregator.py`

Gop ChatOnly va records da enrich call.

Output:

```text
ready_to_llm.json
```

### `steps/s7_data_splitter.py`

Diem dung chinh cho workflow manual LLM.

Output:

```text
pure_call_analyzed.json
need_to_llm.json
```

Logic:

- `PureCall` di vao `pure_call_analyzed.json`.
- Chat/hybrid di vao `need_to_llm.json`.
- Tach `ai_transcript`, `human_transcript`, message count, workload.

### `steps/s9_final_merger.py`

Hop nhat ket qua LLM voi PureCall.

Input:

```text
pure_call_analyzed.json
need_to_llm_analyzed_real.json
```

Output:

```text
master_final_report.json
```

Quan trong: S9 flatten schema nested cua LLM de S10 doc duoc.

### `steps/s10_lark_publisher.py`

Publish `master_final_report.json` len Lark Bitable.

Chi chay khi user da kiem file final.

## Recommended UI Buttons

Tool khong nen expose tung script cho user. Chi nen co 3 nut:

1. `Prepare QC Batch`: chay S1 -> S7.
2. `Upload LLM JSON & Merge`: luu analyzed JSON roi chay S9.
3. `Publish to Lark`: chay S10.
