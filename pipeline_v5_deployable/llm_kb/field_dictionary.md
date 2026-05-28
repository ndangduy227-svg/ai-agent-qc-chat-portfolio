# Field Dictionary

- `case_qc_id`: stable case identifier. Must be preserved exactly.
- `case_qc_type`: `ChatOnly`, `ChatWithPhone`, or `PureCall`.
- `conv_id`: conversation identifier.
- `user_name`, `user_phone`: customer identifiers. Treat as sensitive.
- `agent_name`: human or AI agent name if available.
- `BU`: business unit.
- `sản_phẩm_quan_tâm`: product of interest.
- `dịch_vụ_KH_quan_tâm`: service of interest.
- `lý_do_kh_từ_chối`: existing rejection tag to validate.
- `transcripts_raw_full`: full transcript and log evidence.
- `ai_transcript`: AI assistant messages.
- `human_transcript`: human agent messages.
- `ai_agent_workload`, `human_workload`: rough ownership split.
- `call_url_record`: recording URL if available. Do not infer call content from URL alone.
