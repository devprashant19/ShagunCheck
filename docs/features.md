# Feature Status Matrix (`Shagun Check`)

Region note: `us-east-1` (`Shagun-dev`) is active because the account in `ap-south-1` has Lambda concurrency `10.0`, throttled Nova Micro daily tokens, and `0.0` Haiku 4.5 quota (`us-east-1` has `400.0` Lambda concurrency and active Bedrock + AgentCore).

## Tier 1: Core Victim Protection
| # | Feature | Status | AWS Services & Verification |
|---:|---|---|---|
| 1 | APK check for fake invite, challan, KYC files | `shipped` | S3 + SQS + Step Functions + Isolated VPC container Lambda (`nat_gateways=0`), unit & live tested |
| 2 | Hash-first lookup on phone (skip upload if known) | `shipped` | Browser `crypto.subtle` SHA-256 + `POST /scans/lookup` -> DynamoDB `CACHE#`, unit & UI tested |
| 3 | Official-signer check (`mParivahan`, `DigiLocker`, `mAadhaar`, `Fossify`) | `shipped` | Verified cert records in `analyzer/official_signers.py` & DynamoDB `SIGNER#`, unit & seeded deploy tested |
| 4 | "Already installed?" first-hour steps (`1930`, `cybercrime.gov.in`) | `shipped` | CloudFront + S3 5-screen accessible wizard, unit & live checked |
| 5 | Complaint pack PDF for police and bank (Hindi + English) | `shipped` | `fpdf2` + `uharfbuzz` + `NotoSansDevanagari` in Lambda + expiring 15-min S3 link (`POST /reports/pdf`), zero PII stored |
| 6 | Family warning card (no personal data) | `shipped` | Web Share API + clipboard fallback, CloudFront |
| 7 | Read-aloud verdict (`Kajal` neural + browser fallback) | `shipped` | `POST /voice` -> Amazon Polly neural, live tested |
| 8 | Delete my upload now | `shipped` | `DELETE /scans/{id}` deletes S3 `incoming/{id}` + DynamoDB `SCAN#{id}`, unit & UI tested |

## Tier 2: Uniqueness & AWS Depth
| # | Feature | Status | AWS Services |
|---:|---|---|---|
| 9 | Campaign links by cert/host with evidence strength | `shipped` | DynamoDB `IND#` (`strong`/`medium`/`weak` labels in API & UI) |
| 10 | Repack similarity by dex and permission fingerprint | `shipped` | Lambda `extract.py` (`dex_hashes` + `repack_fingerprint`) + DynamoDB |
| 11 | Investigator agent that drafts a takedown report | `shipped` | Strands + AgentCore Runtime (`us-east-1`) |
| 12 | Tool limits outside the model | `shipped` | AgentCore Gateway + Cedar PolicyEngine (`ENFORCE`) |
| 13 | Human approval before report is marked ready | `shipped` | Step Functions `.waitForTaskToken` + IAM-authorized `/drafts/{id}/submit` & `/approve` |
| 14 | Second scanner signal | `shipped` | GuardDuty Malware Protection for S3 |
| 15 | New-campaign alert to operator | `shipped` | Atomic DynamoDB `ALERTED#` gate + EventBridge `NewCampaignDetected` -> SNS |
| 16 | Public accuracy page matching `results.csv` | `shipped` | S3 + CloudFront `/accuracy.html` & `/results.json` |

## Tier 3: Other Everyday Scams
| # | Feature | Status | AWS Services |
|---:|---|---|---|
| 17 | Paste a message classifier (digital arrest, electricity, KYC, courier, lottery) | `shipped` | Lambda deterministic rules (`analyzer/scam_text.py`), tested on written examples |
| 18 | URL text-only link warning (zero outbound requests) | `shipped` | Lambda `urllib.parse` text rules (socket calls blocked/verified `0`) |
| 19 | UPI QR explainer (receiving never needs PIN) | `shipped` | Browser `BarcodeDetector` + `POST /checks/upi` deterministic parser |
| 20 | Screenshot OCR (`Bedrock Vision` + `Guardrail`, user confirms) | `shipped` | `us.amazon.nova-lite-v1:0` + `WordGuardrail` (`requires_confirmation=true`) |
| 21 | Voice triage (`Transcribe` + fixed decision tree) | `shipped` | Amazon Transcribe (`POST`/`GET /checks/voice-intake`) + `POST /checks/voice-triage` |
| 22 | Additional Indian languages + machine-translated label | `shipped` | Amazon Translate (`mr`, `ta`, `te`, `bn`, `gu`) + DynamoDB 30d cache + unreviewed notice |
| 23 | Expiring helper link for a relative | `shipped` | HMAC signed token + DynamoDB TTL (`POST`/`GET /helper-links`, `410` on expiry) |
| 24 | Community report (hidden until moderated) | `shipped` | PII-redacting `POST /community-reports` (`hidden`) + IAM-protected `/moderate` |
| 25 | Anonymous trend page (no small counts) | `shipped` | DynamoDB Streams -> `TrendIngest` -> S3 + Glue/Athena + `GET /trends` (`min_count >= 5`) |
| 26 | Offline-capable low-bandwidth PWA | `shipped` | CloudFront + `manifest.webmanifest` + Service Worker (`web/sw.js`) |
| 27 | Abuse protection per route | `shipped` | Regional AWS WAFv2 + API Gateway throttling (`20 req/s`, burst `40`) |
| 28 | Operations dashboard and cost alarm | `shipped` | CloudWatch Dashboard (`Shagun-dev-ops`), X-Ray, Budgets, SNS |
