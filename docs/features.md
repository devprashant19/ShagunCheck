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
| 17 | Paste a message classifier (digital arrest, electricity, KYC, courier, lottery) | `not built` | Lambda deterministic rules |
| 18 | URL text-only link warning (zero outbound requests) | `not built` | Lambda |
| 19 | UPI QR explainer (receiving never needs PIN) | `not built` | Browser decode + Lambda |
| 20 | Screenshot OCR (`Bedrock Vision` + `Guardrail`, user confirms) | `not built` | Bedrock Vision + Guardrail |
| 21 | Voice triage (`Transcribe` + fixed decision tree) | `not built` | Amazon Transcribe |
| 22 | Additional Indian languages + machine-translated label | `not built` | Amazon Translate |
| 23 | Expiring helper link for a relative | `not built` | Signed token + DynamoDB TTL |
| 24 | Community report (hidden until moderated) | `not built` | API Gateway + DynamoDB |
| 25 | Anonymous trend page (no small counts) | `not built` | DynamoDB Streams + S3 + Athena |
| 26 | Offline-capable low-bandwidth PWA | `not built` | CloudFront + Service Worker |
| 27 | Abuse protection per route | `shipped` | Regional AWS WAFv2 + API Gateway throttling |
| 28 | Operations dashboard and cost alarm | `shipped` | CloudWatch Dashboard (`Shagun-dev-ops`), X-Ray, Budgets, SNS |
