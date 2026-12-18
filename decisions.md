# Architectural & Engineering Decisions

This log records verified architectural choices and enhancements implemented in **Shagun Check** on AWS.

---

## 1. AWS Region & Quota Alignment (`us-east-1`)
- **Decision:** Deploy `Shagun-dev` in `us-east-1` with AWS Resource Group `ShagunCheck` and AWS Budget `ShagunCheck-Monthly` (`$25/mo`), rather than `ap-south-1`.
- **Enhancement:** Avoids `ap-south-1` account caps (`10.0` Lambda concurrency, throttled Nova Micro daily tokens, `0.0` Haiku 4.5 quota) and accesses `400.0` Lambda concurrency plus active Bedrock and AgentCore services with serverless zero-idle cost.

## 2. Mobile-Data-Saving Hash Lookup & Single-Origin Edge
- **Decision:** Compute SHA-256 in the browser (`crypto.subtle.digest`) and query `POST /scans/lookup` before calling `POST /uploads`, behind a CloudFront OAC distribution and strict CloudFront-only CORS + WAFv2 IP rate limiting (`1,000 req/5 min`) and API Gateway throttling (`20 req/s`, burst `40`).
- **Enhancement:** Skips S3 uploads on repeated APKs while still re-evaluating lure filenames and immediate user-initiated deletion (`DELETE /scans/{id}`).

## 3. Verified Official Signer Allowlist & Air-Gapped Analysis
- **Decision:** Run APK parsing inside a `PRIVATE_ISOLATED` VPC (`nat_gateways=0`, S3 & DynamoDB Gateway Endpoints), extract `dex_hashes` and `repack_fingerprint`, and match official brand claims (`mParivahan`, `DigiLocker`, `mAadhaar`, `Fossify Messages`) strictly against verified certificates recorded with sources in DynamoDB `SIGNER#` and [analyzer/official_signers.py](analyzer/official_signers.py).
- **Enhancement:** Deterministic rule `FAKE_OFFICIAL_SIGNER` catches impersonated Indian public apps immediately while zero unverified certificates are fabricated.

## 4. Bilingual Recovery, Hindi Complaint Pack PDF & Guarded AI Helpers
- **Decision:** Pair an offline-capable PWA (`manifest.webmanifest` + Service Worker [web/public/sw.js](web/public/sw.js)) and 5-step `1930` / `cybercrime.gov.in` wizard with `fpdf2` + `uharfbuzz` + `NotoSansDevanagari` Complaint Pack PDFs (`POST /reports/pdf` via expiring S3 URL), Amazon Polly `Kajal`, Bedrock Nova Lite screenshot OCR (`requires_confirmation=True`), Amazon Transcribe voice intake + deterministic triage tree, and Amazon Translate regional translations tagged `machine_translated=True`.
- **Enhancement:** Keeps emergency action available in Airplane Mode, renders crisp Devanagari Hindi in bank/police PDFs without storing user PII, and leaves every verdict strictly in deterministic Python code.

## 5. Governed Campaign Workflow, EventBridge Alerts & Privacy-Preserving Trends
- **Decision:** Combine AgentCore Runtime + IAM SigV4 MCP Gateway + Cedar PolicyEngine (`ENFORCE`), an IAM-protected Step Functions `.waitForTaskToken` human-approval state machine (`DraftApproval`), atomic DynamoDB `ALERTED#` deduplication feeding EventBridge `NewCampaignDetected` -> SNS, PII-scrubbed moderated community reports, HMAC/TTL expiring helper links, and DynamoDB Streams -> S3 + Glue/Athena anonymous trends (`min_count >= 5`).
- **Enhancement:** Enforces human-in-the-loop approval before publishing takedown drafts, prevents alert storms on repeated samples, and suppresses small counts (`< 5`) in trend analytics.

## 6. Hybrid Editorial & Accessible React + Vite PWA Redesign
- **Decision:** Build the frontend (`web/`) as a React + TypeScript + Vite PWA combining Beacon Night Shift's warm cream editorial cards (`#ffffeb` / `#fffdf9`, OS-synced Night Shift dark theme toggle, sliding pill navigation, `<canvas>` interactive particle + 3D shield motion graphic) with Pukaar's Hindi-first typographic warmth (system Devanagari font stack with zero external font calls, `>= 18px` body text, `>= 48px` tap targets) and custom SVG/PNG/ICO Raksha Shield branding across every page.
- **Enhancement:** Passes `30/30` headless browser verification cases across `360x640`, `412x915`, and `768x1024` in both light and dark modes under the `< 300 KB` initial page-weight budget with zero console errors or critical accessibility violations.

## 7. P0 Trace Flow, Elder Mode & `ap-south-1` Multi-Region Support
- **Decision:** Implement all 14 P0 Check + Trace features: client-only *"Who sent this?"* prompt (`T1`), *"may" / "call, do not message"* Rescue Card (`T2`), atomic DynamoDB TTL single-use Rescue Links (`T3`), AppSync Events anonymous 16-hex token chain graph (`T4`), Kinesis Data Stream -> Firehose -> S3 -> Athena `ShagunSpreadCurve` suppressing `< 5` buckets (`T5`), isolated `PRAC#` practice decoy simulation (`T8`), 3-tap Elder Mode (`F34`), X-Ray `ref_id` propagation (`F42`), 5-minute CloudWatch Synthetics practice canary (`F48`), CloudFront `SECURITY_HEADERS`, and CloudFormation `IsApSouth1` region-aware Bedrock inference profiles.
- **Enhancement:** Keeps sender relationships off the server, ensures practice simulations never contaminate real threat metrics, enforces one-time link consumption atomically at DynamoDB level, and lets the exact same CDK stack synthesize and deploy cleanly in both `ap-south-1` and `us-east-1`.
