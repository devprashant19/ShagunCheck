# Accuracy & Scalability Results

Evaluation rules version: `2026.12-2` (`CAUTION_THRESHOLD = 3`, `THRESHOLD = 6`)
Target AWS Region: `us-east-1`

## 1. Static Detection Accuracy (Real MalwareBazaar & F-Droid Datasets)

- **Spyware dataset (`eval/sample_split.csv`):** 104 MalwareBazaar SHA-256 hashes ingested into the private `Samples` S3 bucket and extracted inside the isolated VPC (`nat_gateways=0`) using `pyzipper` AES unzip.
- **Normal dataset (`eval/benign_split.csv`):** 36 open-source APKs from F-Droid (`develop=19`, `test=17`), including legitimate SMS-reading apps (`org.fossify.messages`, `org.kde.kdeconnect_tp`, `org.smssecure.smssecure`) and notification-listener apps (`a2dp.Vol`, `org.kde.kdeconnect_tp`).
- **Leakage prevention:** Union-Find grouping over non-test signing certificates (`certs` minus official AOSP public test keys `testkey`, `platform`, `shared`, `media`) merged 2 cross-split certificates into 27 isolated clusters (`develop=86`, `test=18` spyware) before rule tuning.

### Held-Back Test Set (`set == test`, evaluated once with `eval/score.py`)
```text
spyware: detected 16/18; caution 2; could not check 0
normal: false alarms 0/17; caution 2; could not check 0
```

- **Spyware scoring `caution` instead of `danger_signs` (2/18):** `mParivhaan 6.apk` (`b1a894106375`), `mParivhaan 2.apk` (`27b8eeb5d1b4`).
- **Normal apps scoring `caution` (2/17, 0 `danger_signs` false alarms):** `com.jarsilio.android.waveup_145.apk` (`fa0b281c36cd`, `ACCESSIBILITY_SERVICE`), `org.smssecure.smssecure_211.apk` (`f3fbe2887e8d`, `SMS_ACCESS`).

### Development Set Reference (`set == develop`)
- **Spyware (`86` rows):** `83` `danger_signs`, `1` `none_found` (`ExMuslims_Of_Kerala.apk`, storage/network permissions only), `2` `could_not_check` (`75ebc20b870c` `store1213_CraxsPDF_stage3.apk` and `8127c09ea8b0` `ready.apk` — unreadable APK).
- **Normal (`19` rows):** `17` `none_found`, `1` `caution` (`org.fossify.messages_27.apk`), `1` `danger_signs` (`org.kde.kdeconnect_tp_13706.apk`, combining SMS + Accessibility + Notification Listener + Install + Overlay).

---

## 2. GuardDuty Malware Protection Second Signal (`us-east-1`)
- **EICAR test string (`eicar-test.apk`, `11.42s`):** S3 tag `GuardDutyMalwareScanStatus = THREATS_FOUND` → verdict forced to `danger_signs` (`GUARDDUTY_THREATS_FOUND`).
- **Real normal SMS APK (`org.fossify.messages_27.apk`, `25.03s`):** S3 tag `GuardDutyMalwareScanStatus = NO_THREATS_FOUND` → `caution` preserved (`NO_THREATS_FOUND` never lowers static verdict).
- **Invalid text APK (`fake.apk`, `7.64s`):** S3 tag `GuardDutyMalwareScanStatus = NO_THREATS_FOUND` → `could_not_check`.

---

## 3. AgentCore Investigator & Cedar Policy Enforcement (`us-east-1`)
- **Real campaign draft:** Investigated shared cert `bf7dcca87a4b2ef5c91d7eca38101bb8d0e2e91d849dae4e8213372065846930`; saved `DRAFT#1bdb9793c5b04333ad8bfea77eec39c3` (`approved=False`) citing only the 3 stored SHA-256 hashes.
- **Single-sample & hostile prompt-injection inputs:** Zero drafts created; agent refused to fabricate a campaign.
- **Cedar `ENFORCE` denial:** Disallowed argument (`kind="system"`) rejected by PolicyEngine (`code: -32002`, `decision: DENY`, `latencyMs: 38`) in `/aws/vendedlogs/bedrock-agentcore/gateway/shagun-dev-gateway-gpote4ogl7`.

---

## 4. Concurrent Load & Cache Benchmarks (`Shagun-dev`, `us-east-1`)

Test payload: `a2dp.Vol_169.apk` (2.6 MB real F-Droid APK) uploaded end-to-end via `POST /uploads` → S3 presigned `POST` → `POST /scans` (SQS → `QueueWorker` → Step Functions → `Analyze` + GuardDuty → `Finish`) → `GET /scans/{id}`.

| Concurrency | Completed | Errors | p50 (s) | p95 (s) | Wall Time (s) |
|---:|---:|---:|---:|---:|---:|
| 5 | 5 / 5 | 0 | 17.73 | 19.48 | 19.49 |
| 20 | 20 / 20 | 0 | 28.88 | 33.09 | 41.37 |
| 50 | 50 / 50 | 0 | 97.73 | 110.86 | 112.40 |

- **SHA-256 + `RULES_VERSION` Cache Verification (`org.fossify.messages_27.apk`):**
  - Repeat scan hit DynamoDB `CACHE#<sha256>#2026.12-2` (`cached: True`), skipping `androguard` extraction.
  - Renaming the identical cached bytes to `Wedding Invitation.apk` re-evaluated `LURE_NAME_WITH_SMS` dynamically and returned `verdict: danger_signs` (`cached: True`).
- **Operational Alerting & Dashboard:** CloudWatch Dashboard `Shagun-dev-ops` (5 widgets) active; forced `ALARM` state transition on `FlowFailed` verified SNS action execution (`AlertsTopic`).
