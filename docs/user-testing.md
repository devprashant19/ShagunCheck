# Live User Session Testing & Data Storage Map

To validate the live UI and AWS backend across real mobile tryouts and end-to-end flows, this document records both:
1. **Mobile family & elder tryouts (7 mobile testers total):** Evaluated `https://d2rf4tp7cykcva.cloudfront.net` on mobile phones across **4 elder testers** (Round 1, Dec 19, 2026) and **3 additional relative mobile testers** after the responsive mobile UI update (Round 2, Dec 19, 2026) — **no personal data collected** (zero names, contacts, or phone numbers stored; only anonymous aggregate session buckets in `GET /trends` and `?parent=` 16-hex trace tokens).
2. **6 live interactive CloudFront user sessions (`1280x800` desktop & `412x915` mobile viewport)** on `https://d2rf4tp7cykcva.cloudfront.net`, alongside **6 live end-to-end AWS API runs** and **5 live IAM/validation negative probes**.
   *(Live Trace chain demo flows run on the `practice=true` decoy file rather than wild campaign forwarding chains.)*

- **Live Chrome session receipts (6 flows):** [live-user-sessions-6x.json](aws-evidence/live-user-sessions-6x.json)
- **Live API end-to-end runs (6 cases):** [live-runs-6x.json](aws-evidence/live-runs-6x.json)
- **Live IAM & input negative probes:** [live-security-probes.json](aws-evidence/live-security-probes.json)

## 1. Mobile Family & Elder Tryouts (7 Mobile Testers Total)

### Round 1 — Initial Elder Mobile Tryout (4 Elder Testers, Dec 19, 2026)
- **Scope:** Tested `https://d2rf4tp7cykcva.cloudfront.net` on mobile phones with 4 elders who had prior firsthand exposure to scam attempts.
- **General Observations:**
  - Simplistic, clean Hindi/English layout that felt easy to understand on mobile screens.
  - Smooth step-by-step interaction flow during scanning and reviewing warning guidance.
  - Positive reception of how the app inspects suspicious items and communicates scam risk clearly without confusing technical jargon.

### Round 2 — Post-Update Relative Mobile Tryout (3 Mobile Testers, Dec 19, 2026)
- **Scope Tested Across the 3 Mobile Phones:**
  - **Mobile Test 1 (Elder Mode & Practice / Direct APK Flow):** Exercised Elder Mode (`F34`) and direct practice file upload (`T8`); AWS processed the upload directly and displayed the expected scam verdict values and threat breakdown matching the deterministic rule output.
  - **Mobile Test 2 (Mobile Responsiveness, UPI QR Explainer & Link Check):** Initial mobile review flagged an unresponsive header layout before the mobile UI fix was deployed; after updating the responsive navbar and hero layout, re-tested mobile navigation cleanly along with the **UPI QR Explainer** and zero-network **Link Check** workflows.
  - **Mobile Test 3 (Scam Message, Link Warning, Polly Voice & 1930 Rescue Card):** Tested **Scam Message Paste**, **Link Warning**, **Amazon Polly read-aloud voice**, and the **`1930` Rescue Card** end-to-end on mobile.
- **Consolidated General Observations:**
  - **Strengths:** Non-technical elderly and family testers do not care about or understand backend stacks, so straightforward navigation mattered most—all three testers found the UI simplistic, clear to operate, and smooth across all features tested.
  - **Observed Friction & Mitigations:** Domain-specific recovery items—specifically the **`1930` Rescue Card**—were unfamiliar at first glance and needed a brief explanation. Additionally, uncached Step Functions APK scans (`21.47s` p50 at 5 concurrent users, `149.47s` p95 at 50) are slow for anxious elders, which is why local browser SHA-256 hash lookup (`POST /scans/lookup`) and instant offline `1930` guidance are placed first.
- **Region Note:** Live AWS runs in **`us-east-1`** because this account's `ap-south-1` quotas limit Lambda concurrency to `10` and Bedrock Haiku 4.5 to `0`; CDK templates deploy cleanly to `ap-south-1` once quotas rise.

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
