# Feature Status Matrix — All 62 Features (`Shagun Check: Check + Trace`)

Each feature below uses one status (`shipped`, `partial`, or `not built`) matching the current repository state.
- **Original 28 (`F1`–`F28`):** Verified by local unit tests (`pytest`), `cdk synth`, `6` live CloudFront browser user sessions & `6` live AWS API runs (`us-east-1`).
- **Core P0 (`14/14` shipped — `F1`, `F2`, `F4`, `F6`, `F7`, `T1`–`T5`, `T8`, `F34`, `F42`, `F48`):** Built end-to-end across analyzer, CDK, and PWA; verified across `pytest`, `cdk synth`, `ui-verify` (`30/30`), and live interactive CloudFront + AWS API sessions.
- **P1 Strong (`23 shipped`, `1 partial`, `5 not built`):** Built across analyzer, Step Functions, `AppConfig`, `EventBridge`, CI (`pip-audit`, `npm audit`), and lazy UI chunks; verified across `pytest`, `cdk synth`, `ui-verify` (`30/30`), and live AWS runs (`us-east-1`).
- **Additional Tier Items (`not built`):** Optional extensions (`T6`, `T7`, `F30`, `F33`, `F35`–`F36`, `F39`–`F40`, `F45`–`F47`, `F52`–`F53`) omitted to keep focus on the shipped P0/P1 product.

## P0: Core Product (14 features)
| ID | Feature | Priority | Status | AWS Services & Verification |
|---|---|---|---|---|
| F1 | APK check for fake invite, challan, and KYC files | P0 | `shipped` | S3 + SQS + Step Functions + isolated VPC Lambda (`nat_gateways=0`), `pytest` + `ui-verify` |
| F2 | Hash-first lookup (`POST /scans/lookup`) | P0 | `shipped` | Browser `crypto.subtle` SHA-256 + DynamoDB `CACHE#`, `pytest` |
| F4 | First-hour steps after installing (`1930`, `cybercrime.gov.in`) | P0 | `shipped` | CloudFront + S3 5-step accessible wizard (`sw.js` offline), `ui-verify` |
| F6 | Family warning card (zero personal data) | P0 | `shipped` | Web Share API + clipboard fallback, CloudFront, `ui-verify` |
| F7 | Read-aloud verdict (`Kajal` neural + browser fallback) | P0 | `shipped` | `POST /voice` -> Amazon Polly neural, `ui-verify` |
| T1 | "Who sent this?" skippable prompt after a check | P0 | `shipped` | Browser-only React prompt (`data-testid="feature-T1"`), zero sender info sent to server, `ui-verify` |
| T2 | Rescue card for the sender ("may", "call, do not message") | P0 | `shipped` | Built in browser (`data-testid="feature-T2"`), Web Share / copy, `ui-verify` |
| T3 | Single-use rescue link (`POST`/`GET /rescue-links`) | P0 | `shipped` | API Gateway + DynamoDB TTL atomic `ConditionExpression` (`410` after first read), `pytest` + `ui-verify` |
| T4 | Anonymous chain graph (`POST /chain/edge`, `GET /chain`) | P0 | `shipped` | DynamoDB 16-hex token edges + AppSync Events (`AWS::AppSync::Api` IAM SigV4), `pytest` + `cdk synth` + `ui-verify` |
| T5 | Spread curve (`GET /spread`, `>= 5` sessions) | P0 | `shipped` | Kinesis Stream -> Firehose -> S3 `spread/` + Athena `ShagunSpreadCurve`, `pytest` + `cdk synth` + `ui-verify` + 6 live user sessions (`docs/user-testing.md`) |
| T8 | Practice (decoy) file (`practice=true`, excluded from trends) | P0 | `shipped` | `PRAC#` / `PRAC_CHAIN` DynamoDB partition + `trend_stream` guard, `pytest` + `ui-verify` |
| F34 | Elder mode: one big button (3-tap accessible flow) | P0 | `shipped` | High-contrast Elder Mode card & oversized `#go` action (`>= 56px`), `ui-verify` + live CloudFront session |
| F42 | Reference ID on every result (`ref_id` + `X-Ref-Id`) | P0 | `shipped` | X-Ray `_X_AMZN_TRACE_ID` / request ID attached across API, Step Functions & UI, `pytest` + `ui-verify` |
| F48 | Synthetic canary using the practice file every 5 minutes | P0 | `shipped` | `AWS::Synthetics::Canary` (`syn-nodejs-puppeteer-11.0`) + `CanaryFailed` CloudWatch Alarm -> SNS (`pytest` + `cdk synth` verified) |

## P1: Strong (29 features)
| ID | Feature | Priority | Status | AWS Services & Notes |
|---|---|---|---|---|
| F3 | Official-signer check (`mParivahan`, `DigiLocker`, `mAadhaar`, `Fossify`) | P1 | `shipped` | DynamoDB `SIGNER#` + `analyzer/official_signers.py`, `pytest` |
| F5 | Complaint pack PDF (Hindi + English, expiring link) | P1 | `shipped` | `fpdf2` + `uharfbuzz` + `NotoSansDevanagari` in Lambda + S3 15m URL, `pytest` |
| F8 | Delete my upload now (`DELETE /scans/{id}`) | P1 | `shipped` | S3 + DynamoDB delete (`SCAN#` & `PRAC#`), `pytest` |
| F9 | Campaign links by shared certificate or host | P1 | `shipped` | DynamoDB `IND#` (`strong`/`medium`/`weak`), `pytest` |
| F11 | Investigator agent drafts takedown reports | P1 | `shipped` | Strands + AgentCore Runtime (`pytest`, `cdk synth`, live `us-east-1` cluster draft verified) |
| F12 | Agent tool limits outside the model | P1 | `shipped` | AgentCore Gateway + Cedar PolicyEngine (`ENFORCE`), `pytest` + `cdk synth` |
| F13 | Human approval before a report is ready | P1 | `shipped` | Step Functions `.waitForTaskToken` (`DraftApproval`), `pytest` + `cdk synth` |
| F16 | Public accuracy page (`/accuracy.html`) | P1 | `shipped` | S3 + CloudFront `/accuracy.html` & `/results.json` |
| F17 | Paste a message classifier | P1 | `shipped` | Lambda deterministic rules (`analyzer/scam_text.py`), `pytest` |
| F26 | Installable low-bandwidth PWA, offline steps | P1 | `shipped` | CloudFront + `manifest.webmanifest` + `sw.js`, `< 300 KB` verified |
| F27 | Abuse protection per route | P1 | `shipped` | Regional WAFv2 rate rule + API Gateway throttling (`20 req/s`, burst `40`), `cdk synth` |
| F28 | Operations dashboard and alarms | P1 | `shipped` | CloudWatch Dashboard (`Shagun-dev-ops`), X-Ray, Budgets, SNS |
| T7 | Epidemiologist agent drafts a bulletin | P1 | `not built` | Out of P0/P1 submission scope |
| F29 | Lookalike package-name detector | P1 | `shipped` | Bounded Levenshtein + homoglyph package check (`LOOKALIKE_PACKAGE`) in `analyzer/official_signers.py`, `pytest` |
| F30 | Plain-language permission explainer with audio | P1 | `not built` | Out of P0/P1 submission scope |
| F31 | Batch check of several files | P1 | `shipped` | Step Functions `Map` (`BatchFlow`), `POST /scans/batch` & 5-file queue (`data-testid="feature-F31"`), `pytest` + `ui-verify` |
| F32 | Archive inspector (zip containing an APK) | P1 | `shipped` | `extract.py` nested-APK unpacking (`ZIP_WRAPPED_APK`) & encrypted-ZIP `could_not_check` (`data-testid="feature-F32"`), `pytest` + `ui-verify` |
| F33 | Lure of the week cards from official advisories | P1 | `not built` | Out of P0/P1 submission scope |
| F37 | Golden-hour panic mode with timer | P1 | `shipped` | Client-only 60m timer in `RecoveryWizard.tsx` (`data-testid="feature-F37"`, 0 server calls), `ui-verify` |
| F38 | Verified helpline directory (90-day freshness) | P1 | `shipped` | Verified `1930`, `cybercrime.gov.in`, `cert-in.org.in` list with 90-day stale detector (`data-testid="feature-F38"`), `ui-verify` |
| F41 | Was this right? feedback queue | P1 | `shipped` | PII-redacting `POST /feedback` never alters deterministic verdicts (`data-testid="feature-F41"`), `pytest` + `ui-verify` |
| F43 | Operator console | P1 | `shipped` | IAM-gated `GET /feedback` + `/resolve` writing `OP_AUDIT#` logs (`data-testid="feature-F43"`), `pytest` + `ui-verify` |
| F44 | Rules served by AppConfig with rollback | P1 | `shipped` | `AWS::AppConfig` + CloudWatch alarm rollback monitor + `GET /rules/version` fallback, `pytest` + `cdk synth` |
| F46 | Quality monitor and drift alarms | P1 | `not built` | Out of P0/P1 submission scope |
| F47 | Cost guard (Budgets -> EventBridge degrade AI text) | P1 | `not built` | Out of P0/P1 submission scope |
| F49 | Fault injection test (`FORCE_FAULT` flag) | P1 | `shipped` | Forced error in `analyzer/handler.py` routes via Step Functions `Catch` to `could_not_check`, `pytest` |
| F50 | Retention auditor (daily S3 verification) | P1 | `shipped` | EventBridge daily schedule -> `analyzer/retention.py` writing S3 audit JSON + SNS alert on >24h objects, `pytest` + `cdk synth` |
| F51 | Image and dependency scanning in CI | P1 | `partial` | `pip-audit`, `npm audit --audit-level=critical`, and `< 300 KB` check in `.github/workflows/ci.yml`; AWS Inspector ECR scan `not built` |
| F54 | Size budget (< 300 KB) & digit-by-digit SSML helpline audio | P1 | `shipped` | First-load `294 KB` `< 300 KB` verified (`ui-verify` & CI) + Polly SSML `<say-as interpret-as="digits">` (`data-testid="feature-F54"`), `pytest` |

## P2: Bonus (19 features)
| ID | Feature | Priority | Status | AWS Services & Notes |
|---|---|---|---|---|
| F10 | Repack similarity by dex and permission fingerprint | P2 | `shipped` | `extract.py` (`dex_hashes` + `repack_fingerprint`) + DynamoDB, `pytest` |
| F14 | GuardDuty Malware Protection as second signal | P2 | `shipped` | GuardDuty S3 Malware Protection Plan (`CfnMalwareProtectionPlan`), `pytest` + `cdk synth` |
| F15 | New-campaign alert to operator | P2 | `shipped` | Atomic DynamoDB `ALERTED#` + EventBridge `NewCampaignDetected` -> SNS, `pytest` |
| F18 | URL text-only link warning (zero outbound requests) | P2 | `shipped` | Lambda `urllib.parse` rules, `pytest` |
| F19 | UPI QR explainer (payee & amount; never PIN) | P2 | `shipped` | Browser `BarcodeDetector` + `POST /checks/upi`, `pytest` |
| F20 | Screenshot of a message (`Bedrock Vision` + Guardrails) | P2 | `shipped` | Nova Lite OCR (`VISION_MODEL_ID`) + `WordGuardrail`, `requires_confirmation=true` |
| F21 | Speak what happened (`Transcribe` + decision tree) | P2 | `shipped` | Amazon Transcribe (`POST`/`GET /checks/voice-intake`) + `POST /checks/voice-triage` |
| F22 | More Indian languages (`Translate` + unreviewed notice) | P2 | `shipped` | Amazon Translate (`mr`, `ta`, `te`, `bn`, `gu`), `pytest` |
| F23 | Expiring helper link for a relative | P2 | `shipped` | Signed token + DynamoDB TTL (`POST`/`GET /helper-links`), `pytest` |
| F24 | Community scam report (hidden until moderated) | P2 | `shipped` | PII-redacting `POST /community-reports` + IAM `/moderate`, `pytest` |
| F25 | Anonymous trend page (`>= 5` count filter) | P2 | `shipped` | DynamoDB Streams -> S3 + Glue/Athena + `GET /trends`, `pytest` |
| T6 | Outbreak alerts by state (opt-in, zero GPS) | P2 | `not built` | Bonus tier |
| F35 | Helper pairing dashboard (consent-first, revocable) | P2 | `not built` | Bonus tier |
| F36 | Consent ledger | P2 | `not built` | Bonus tier |
| F39 | Evidence vault (SSE-KMS, 7-day TTL) | P2 | `not built` | Bonus tier |
| F40 | Complaint follow-up reminders (24h / 72h) | P2 | `not built` | Bonus tier |
| F45 | Shadow mode for new rules | P2 | `not built` | Bonus tier |
| F52 | Partner hash-lookup API with revocable keys | P2 | `not built` | Bonus tier |
| F53 | Open aggregated dataset (`min 5`) | P2 | `not built` | Bonus tier |
