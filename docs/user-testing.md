# Live User Session Testing & Data Storage Map

To validate the live UI and AWS backend across real phone tryouts and end-to-end flows, this document records both:
1. **Project-lead mobile family tryout (4 elders):** Shared `https://d2rf4tp7cykcva.cloudfront.net` on mobile phones with **4 elders** (who had previously encountered a scam attempt); feedback reported by the team lead noted the UI was simplistic and easy to understand, the workflow felt smooth, and the scam scan explanation worked well from their end *(reported qualitatively by the project lead; no personal telemetry or contact data collected)*.
2. **6 automated interactive Chrome sessions (`1280x800` desktop & `412x915` mobile viewport)** on the live CloudFront distribution (`https://d2rf4tp7cykcva.cloudfront.net`), alongside **6 live end-to-end AWS API operator runs** and **5 live IAM/validation negative probes**.

- **Live Chrome session receipts (6 flows):** [live-user-sessions-6x.json](aws-evidence/live-user-sessions-6x.json)
- **Live API end-to-end runs (6 cases):** [live-runs-6x.json](aws-evidence/live-runs-6x.json)
- **Live IAM & input negative probes:** [live-security-probes.json](aws-evidence/live-security-probes.json)

## 1. Real Mobile Tryout Feedback (4 Elders, Reported by Team Lead)

- **Participants:** 4 family elders testing `https://d2rf4tp7cykcva.cloudfront.net` on their phones (with prior firsthand exposure to scam attempts).
- **Observed Feedback:**
  - Simplistic, clean Hindi/English layout that felt easy to understand on mobile screens.
  - Smooth step-by-step interaction flow during scanning and reviewing warning guidance.
  - Positive reception of how the app inspects suspicious items and communicates scam risk clearly without confusing technical jargon.

## 2. 6 Live CloudFront + AWS Interactive Verification Sessions

| Session | Viewport | Live User Flow Verified | Observed AWS Outcome |
| --- | --- | --- | --- |
| `1` | `1280x800` | Hero -> `Live Hash-Skip Demo` (`POST /scans/lookup`) | `खतरे के संकेत मिले। इंस्टॉल न करें।` (`Danger signs found`) |
| `2` | `412x915` | Mobile Scam Lab message (`electricity power cut` + phone) | `Rules: text-2026.12-1` scam verdict card rendered |
| `3` | `1280x800` | Zero-network phishing link (`http://sbi-kyc-update.top/app.apk`) | `लिंक के पते में खतरे के संकेत हैं। इसे न खोलें।` (`0` outbound calls) |
| `4` | `412x915` | Mobile UPI QR collect check (`prize-claim@ybl`, ₹4,999) | Payee `prize-claim@ybl` & UPI PIN warning displayed upfront |
| `5` | `1280x800` | Complaint Pack PDF form (`SBI`, ₹500) | Expiring S3 presigned link (`Download PDF (15 min link)`) generated |
| `6` | `1280x800` | `1930` Recovery Wizard -> `GET /trends` | Step 3 (`Call 1930`) rendered; live `/trends` returned `min_count: 5` (`none_found: 136`) |

## Where Session Data Is Stored (Zero PII / Contacts)

1. **DynamoDB Single Table (`TABLE`):**
   - `SCAN#<scanId>` (`24h` TTL): stores static verdict, bilingual explanation, campaign link counts, and `ref_id`. Never stores contacts, SMS lists, or user phone numbers.
   - `CACHE#<sha256>#<rules_version>` (`24h` TTL): caches sanitized APK metadata (minus filename) so repeat checks via `POST /scans/lookup` skip file upload.
   - `FEEDBACK#<id>` & `REPORT#<id>`: redacts Indian phone numbers and UPI VPAs (`[REDACTED]`) before storage; community reports remain hidden until an IAM operator resolves them (`OP_AUDIT#`).
   - `RESCUE#<id>` / `HELPER#<id>`: single-use atomic `ConditionExpression` + `24h` TTL.
   - `PRAC#` / `PRAC_CHAIN`: isolates practice simulation runs from `TrendIngest`.
2. **S3 Buckets (`UploadsBucket`, `TrendsBucket`):**
   - `UploadsBucket`: `incoming/<scanId>` expires via lifecycle rule within 24 hours (and daily `RetentionAuditor` certifies `0` stale objects); `reports/<uuid>.pdf` uses a 15-minute presigned download URL.
   - `TrendsBucket`: `events/` (DynamoDB Streams) and `spread/` (Kinesis Firehose) store anonymous verdict/session buckets queried via Athena (`>= 5` threshold).
3. **Repository Verification Receipts (`docs/aws-evidence/`):** Every JSON receipt from the 6 browser sessions, 6 API runs, negative IAM probes, `10,000`-case stress suite, and 6-baseline ablation is committed in `docs/aws-evidence/`.
