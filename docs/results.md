# Accuracy, Scalability & Live Verification Results

Evaluation rules version: `2026.12-2` (`CAUTION_THRESHOLD = 3`, `THRESHOLD = 6`)
Target AWS Region: `us-east-1` (account `ap-south-1` Lambda concurrency is `10.0` with `0.0` Bedrock Haiku 4.5 quota; `us-east-1` provides `400.0` Lambda concurrency and active Bedrock + AgentCore).

## 1. Static Detection Accuracy (Real MalwareBazaar & F-Droid Datasets)

- **Spyware dataset (`eval/manifest/sample_split.csv`):** 104 MalwareBazaar SHA-256 hashes synced to S3 `develop/` and `test/` zip prefixes and extracted inside the isolated VPC (`nat_gateways=0`), writing `eval/features/<sha256>.json` (`102` valid APKs, `2` malformed APKs).
- **Normal dataset (`eval/manifest/normal_split.csv`):** 36 open-source APKs from F-Droid (`develop=19`, `test=17`), including SMS-reading and notification-listener apps (`a2dp.Vol`, `org.fossify.messages`, `org.kde.kdeconnect_tp`, `org.smssecure.smssecure`).
- **Certificate cluster isolation (`regroup.csv`):** 27 isolated certificate clusters (`0` cross-split non-test certificate overlap between `develop=86` and `test=18`).

### Held-Back Test Set (`results.csv`, evaluated with `eval/score.py`)
```text
spyware: detected 16/18; caution 2; could not check 0
normal: false alarms 0/17; caution 2; could not check 0
```
Limits: mostly one family (`SpyNote` / `SpyMax` from MalwareBazaar), possible near-copies despite certificate clustering, and not a population measure of live Indian wedding scams.

## 2. Live Tier 1–3 Service Verifications (`Shagun-dev`, `us-east-1`)
- **Hash-first lookup & Official Signer (`org.fossify.messages_27.apk`):** Full scan verified `official_signer_verified: True`; repeat check via `POST /scans/lookup` with `"Wedding Invitation.apk"` returned `skipped_upload: True`, `danger_signs` (`LURE_NAME_WITH_SMS`).
- **Hindi Complaint Pack PDF & Upload Deletion:** `POST /reports/pdf` generated a `26,678`-byte `%PDF-1.3` Devanagari+English PDF via expiring S3 presigned link; `DELETE /scans/{id}` removed S3 + DynamoDB objects cleanly.
- **GuardDuty Malware Protection:** EICAR test upload flagged `THREATS_FOUND` -> `danger_signs` (`11.42s`); `NO_THREATS_FOUND` preserved static verdict on `org.fossify.messages_27.apk` (`25.03s`).
- **Repack Fingerprints & SFN Task-Token Approval:** `Analyze` computed `dex_hashes` and `repack_fingerprint` on `develop` samples; unsigned `POST /drafts/{id}/submit` returned `403`, IAM SigV4 `/submit` paused `DraftApproval` (`status: pending_approval`), and `/approve` completed Step Functions `.waitForTaskToken` (`approved: True, status: ready`).
- **AgentCore Investigator & Cedar `ENFORCE`:** Investigated real cert cluster -> `DRAFT#1bdb9793c5b04333ad8bfea77eec39c3`; hostile injection created 0 drafts; disallowed tool call rejected (`-32002 DENY`) in Gateway vended logs.
- **Everyday Scam Checks, Voice, Translate, Helper, Community & Trends:** Verified `/checks/text`, `/checks/link` (`network_requests: 0`), `/checks/upi`, Bedrock Nova Lite `/checks/screenshot` (`requires_confirmation: True`), Amazon Transcribe `/checks/voice-intake`, Amazon Translate `mr` (`machine_translated: True`), `/helper-links` (`200` -> `410` expired), IAM-moderated `/community-reports` with phone redaction, DynamoDB Streams -> `TrendIngest` (`137` S3 event objects) -> `/trends` (`min_count: 5`), and API rate throttling (`120` burst requests -> `429`).

## 3. Concurrent Load Tests (`a2dp.Vol_169.apk`, `Shagun-dev`, `us-east-1`)

| Concurrency | Completed | Errors | p50 (s) | p95 (s) | Wall Time (s) |
|---:|---:|---:|---:|---:|---:|
| 5 | 5 / 5 | 0 | 21.47 | 28.48 | 28.48 |
| 20 | 20 / 20 | 0 | 65.22 | 74.22 | 74.22 |
| 50 | 50 / 50 | 0 | 67.21 | 149.47 | 165.36 |
| Burst 120 GETs | 118 HTTP 200 | 2 HTTP 429 | — | — | Rate throttling verified |
