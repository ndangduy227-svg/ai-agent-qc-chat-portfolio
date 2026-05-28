# Manual LLM Workflow Spec

Day la workflow san pham theo huong: script chay auto, con buoc LLM co the chay ben ngoai bang bat ky AI nao.

## Workflow tong

```text
1. User nhap so luong ticket can QC
2. User bam Run
3. Tool chay script toi S7
4. Tool tra ve:
   - need_to_llm.json
   - pure_call_analyzed.json
   - run_id
   - skill + KB can dua cho AI
5. User dua need_to_llm.json cho AI ngoai
6. AI ngoai tra llm_analyzed JSON
7. User paste/upload JSON do vao tool
8. Tool chay S9 de merge voi pure_call
9. Tool chay S10 de ban Lark
```

## Vi sao khong de script tu goi LLM trong flow chinh

LLM trong script de loi:

- Rate limit.
- API key het han.
- Model tra JSON loi.
- Model tra sai schema.
- Mot case loi lam hong batch.
- Kho debug vi loi data, loi model va loi publish lan vao nhau.

Tach LLM ra ngoai giup:

- Script on dinh hon.
- User kiem output truoc khi publish.
- Dung duoc bat ky AI nao.
- Khi AI tra sai, chi can sua/chay lai analyzed JSON, khong can fetch lai ticket.

## Phase A: Prepare QC Batch

UI input:

```text
So luong ticket can QC
Start page
```

Backend command:

```powershell
python -m pipeline_v5_deployable.s0_brain.router run --batch-size {ticket_count} --start-page {start_page}
```

Output user can nhan:

```text
v5_results/{run_id}/need_to_llm.json
v5_results/{run_id}/pure_call_analyzed.json
pipeline_v5_deployable/llm_analysis_skill.md
pipeline_v5_deployable/llm_kb/
```

UI nen hien summary:

```text
run_id
raw tickets
filtered tickets
ChatOnly
ChatWithPhone
PureCall
need_to_llm count
pure_call count
```

## Phase B: External LLM

User gui cho AI:

```text
need_to_llm.json
pipeline_v5_deployable/llm_analysis_skill.md
pipeline_v5_deployable/llm_kb/qc_phase_rubric.md
pipeline_v5_deployable/llm_kb/reject_reason_taxonomy.md
pipeline_v5_deployable/llm_kb/ai_tool_policy.md
pipeline_v5_deployable/llm_kb/field_dictionary.md
pipeline_v5_deployable/llm_kb/golden_examples.json
```

Prompt goi y:

```text
Doc skill va KB dinh kem. Phan tich toan bo case trong need_to_llm.json.
Tra ve duy nhat mot ARRAY JSON dung schema trong skill.
Khong tra markdown, khong boc ```json.
```

AI ngoai can tra ve array JSON. Tool nen luu file do thanh:

```text
v5_results/{run_id}/need_to_llm_analyzed_real.json
```

## Phase C: Upload LLM JSON & Merge

UI input:

```text
run_id
file hoac textarea chua analyzed JSON
```

Backend nen validate:

```text
JSON parse duoc
Root la array
Moi object co case_qc_id
Moi object co LLM Analysis Phase 1
Moi object co LLM Analysis Phase 2
Moi object co LLM Analysis Phase 3
Moi object co LLM Analysis Phase 4
Moi object co AI_AGENT_QC_TECHNICAL
Moi object co Agent_QC_Overview
```

Sau khi luu file:

```powershell
python -m pipeline_v5_deployable.s0_brain.router step s9 --run-id {run_id}
```

Output:

```text
v5_results/{run_id}/master_final_report.json
```

## Phase D: Publish Lark

Chi chay sau khi user da kiem `master_final_report.json`.

Backend command:

```powershell
python -m pipeline_v5_deployable.s0_brain.router step s10 --run-id {run_id}
```

UI nen hien truoc khi publish:

```text
total records
GAN TAG SAI? = YES count
Error_Tag_Ai_Agent count
PureCall count
LLM analyzed count
```

## File naming contract

Tool nen co dinh cac ten file nay:

```text
need_to_llm.json
pure_call_analyzed.json
need_to_llm_analyzed_real.json
master_final_report.json
```

Neu user upload file ten khac, backend van luu vao dung ten:

```text
need_to_llm_analyzed_real.json
```

## Backend command map

Prepare:

```powershell
python -m pipeline_v5_deployable.s0_brain.router run --batch-size {ticket_count} --start-page {start_page}
```

Merge:

```powershell
python -m pipeline_v5_deployable.s0_brain.router step s9 --run-id {run_id}
```

Publish:

```powershell
python -m pipeline_v5_deployable.s0_brain.router step s10 --run-id {run_id}
```

## Failure handling

### Filum token loi

Trieu chung: S1/S3/S5 tra 401 hoac 403.

Cach xu ly: update `FILUM_TOKEN` trong `.env`.

### Khong match duoc call

Trieu chung: `matched_calls = 0` bat thuong.

Can kiem:

- API search dang dung `sort=desc`.
- Phone co duoc extract dung khong.
- Ticket time co nam gan call trong nguong 2 gio khong.

### AI tra JSON loi

Trieu chung: upload khong parse duoc.

Cach xu ly: yeu cau AI tra duy nhat array JSON, khong markdown, khong boc code fence.

### Lark publish loi

Can kiem:

- `LARK_APP_ID`
- `LARK_APP_SECRET`
- `LARK_APP_TOKEN`
- `LARK_TABLE_ID`
- Field schema tren Lark co khop khong.
