# Shagun Check (`Check + Trace`)

Hindi-first serverless AWS application helping people in India check suspicious `.apk` files, scam messages, links, UPI QR codes, screenshots, and voice descriptions, act fast in the critical first hour (`1930` / `cybercrime.gov.in`), warn family, and trace forwarding chains without leaking private data. Static analysis only — files are never installed or executed.

- **Latest P0 & `ap-south-1` Build Verification:** `pytest` (`37 passed, 1 skipped`), `cdk synth` (`0` errors), and headless UI verification (`30/30` cases pass across `360x640`, `412x915`, `768x1024` in light and dark modes, `< 300 KB` initial payload, `0` external requests, `0` serious/critical accessibility violations).
- **Previous `us-east-1` Deployment (`Shagun-dev`):** https://d2rf4tp7cykcva.cloudfront.net (target `ap-south-1` stack awaits AWS new-account verification for CloudFront & Bedrock inference).
- **Documentation:** [docs/features.md](docs/features.md) · [docs/architecture.md](docs/architecture.md) · [docs/results.md](docs/results.md) · [docs/aws-fit-audit.md](docs/aws-fit-audit.md) · [decisions.md](decisions.md) · [openapi.yaml](openapi.yaml)

## P0 Core Product Architecture (`Shagun-dev`, Region-Aware `ap-south-1` / `us-east-1`)

| Component | AWS Services |
|---|---|
| Edge, Elder Mode & Offline PWA | Private S3 (`Site`) + CloudFront (`OAC`, HTTPS, `SECURITY_HEADERS`), React + TypeScript + Vite editorial PWA (`< 300 KB` first-load budget, `Cream` & `Night` themes, custom Raksha Shield SVG/ICO logo, interactive particle shield `<canvas>`, system Devanagari font stack, `sw.js`), `/accuracy.html`, `/trends.html` |
| API & Burst Buffer | Regional WAFv2 + API Gateway (`CloudFront`-only CORS, IAM auth on operator routes) + Container Lambda (`Api`) + SQS (`ScanQueue`, `ScanDlq`) + `QueueWorker` + `ref_id` / `X-Ref-Id` tracing (`F42`) |
| Air-Gapped APK & Practice Flow | Step Functions (`Flow`) + Container Lambda (`Analyze`) in `PRIVATE_ISOLATED` VPC (`nat_gateways=0`, S3 & DynamoDB Gateway Endpoints), `extract.py`, `rules.py`, `official_signers.py`, `links.py`, isolated `PRAC#` practice decoy simulation (`T8`) |
| Trace & Sender Rescue | Browser-only *"Who sent this?"* (`T1`), *"may" / "call, do not message"* Rescue Card (`T2`), atomic single-use DynamoDB TTL Rescue Links (`T3`), AppSync Events `AWS::AppSync::Api` IAM anonymous chain graph (`T4`), Kinesis Stream -> Firehose -> S3 `spread/` + Athena `ShagunSpreadCurve` (`sessions >= 5`, `T5`) |
| Guardrails, Voice, OCR & Monitoring | Amazon Polly (`Kajal` neural), Bedrock Guardrail (`WordGuardrail`), GuardDuty S3 Malware Protection, Bedrock AgentCore Runtime/Gateway/Cedar PolicyEngine, Step Functions `.waitForTaskToken` (`DraftApproval`), EventBridge `NewCampaignDetected` -> SNS, CloudWatch Dashboard, X-Ray, 5-minute Synthetics Practice Canary (`F48`), AWS Budget |

## Honest Feature Status (All 62 Features)

> Summary: **14/14 P0 shipped** (verified locally in tests/synth/UI; awaiting live `ap-south-1` deploy). Existing Tier 1–3 features (**F3, F5, F8, F9, F10, F11, F12, F13, F14, F15, F16, F17, F18, F19, F20, F21, F22, F23, F24, F25, F26, F27, F28**) are **shipped**; **F54** is **partial** (`< 300 KB` budget verified; SSML digit-by-digit helpline audio not built). **Unbuilt P1/P2 features are explicitly marked `not built` below** and in [docs/features.md](docs/features.md).

- **P0 (`shipped`):** `F1`, `F2`, `F4`, `F6`, `F7`, `T1`, `T2`, `T3`, `T4`, `T5`, `T8`, `F34`, `F42`, `F48`
- **P1 (`shipped`):** `F3`, `F5`, `F8`, `F9`, `F11`, `F12`, `F13`, `F16`, `F17`, `F26`, `F27`, `F28`
- **P1 (`partial`):** `F54` (`< 300 KB` size budget verified; Polly SSML digit-by-digit helpline audio `not built`)
- **P1 (`not built`):** `T7`, `F29`, `F30`, `F31`, `F32`, `F33`, `F37`, `F38`, `F41`, `F43`, `F44`, `F46`, `F47`, `F49`, `F50`, `F51`
- **P2 (`shipped`):** `F10`, `F14`, `F15`, `F18`, `F19`, `F20`, `F21`, `F22`, `F23`, `F24`, `F25`
- **P2 (`not built`):** `T6`, `F35`, `F36`, `F39`, `F40`, `F45`, `F52`, `F53`

## Local Verification & Deployment (Windows PowerShell / Linux)

Requires Python 3.12, Node 22, Docker Desktop (running), and AWS CLI configured for `ap-south-1` (or `us-east-1`).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m pytest -q tests
cd web; npm install; npm run build; cd ..
cd infra
npx --yes aws-cdk@2.1151.0 synth -q
npx --yes aws-cdk@2.1151.0 deploy -c env=dev
```

Use `-c env=prod` for production (`RemovalPolicy.RETAIN` on data buckets, tables, queues, and logs). Remove a dev stack with `npx aws-cdk destroy -c env=dev`.

## AI Tools Used
- Google Antigravity coding assistant (architecture, CDK infrastructure, deterministic rule testing, evaluation automation, and documentation).
- Amazon Bedrock (`apac.amazon.nova-micro-v1:0` / `us.amazon.nova-micro-v1:0` and `apac.amazon.nova-lite-v1:0` / `us.amazon.nova-lite-v1:0` behind `AWS::Bedrock::Guardrail` for optional calm rewording and screenshot text transcription; `in.anthropic.claude-haiku-4-5-20251001-v1:0` / `us.anthropic.claude-haiku-4-5-20251001-v1:0` on Bedrock AgentCore Runtime for operator campaign drafting). Deterministic code (`analyzer/rules.py` and `analyzer/scam_text.py`) decides every verdict.
