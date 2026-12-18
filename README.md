# Shagun Check

Hindi-first serverless AWS application helping people in India check suspicious `.apk` files, scam messages, links, UPI QR codes, screenshots, and voice descriptions, act fast in the critical first hour (`1930` / `cybercrime.gov.in`), and warn family. Static analysis only — files are never installed or executed.

- **Live Web App (AWS CloudFront, `us-east-1`):** https://d2rf4tp7cykcva.cloudfront.net
- **Accuracy & Trends Pages:** `/accuracy.html` · `/trends.html`
- **Documentation:** [docs/features.md](docs/features.md) · [docs/architecture.md](docs/architecture.md) · [docs/results.md](docs/results.md) · [docs/aws-fit-audit.md](docs/aws-fit-audit.md) · [decisions.md](decisions.md) · [openapi.yaml](openapi.yaml)

## Architecture Highlights on AWS (`us-east-1`)

> Deployed in `us-east-1` (`Shagun-dev`) because `ap-south-1` on this account is capped at `10` Lambda concurrent executions, throttles Nova Micro daily tokens, and lacks Haiku 4.5 quota (`us-east-1` provides `400` concurrency alongside active Bedrock & AgentCore).

| Component | AWS Services |
|---|---|
| Edge, Offline PWA & Transparency | Private S3 (`Site`) + CloudFront (`OAC`, HTTPS), React + TypeScript + Vite editorial UI (`Cream` & `Night` themes, custom Raksha Shield SVG/ICO logo, interactive particle shield `<canvas>`, sliding pill nav, `useCountUp` tiles, `manifest.webmanifest` + Service Worker `sw.js`), `/accuracy.html`, `/trends.html` |
| API & Burst Buffer | Regional WAFv2 + API Gateway (`CloudFront`-only CORS, IAM auth on operator routes) + Container Lambda (`Api`) + SQS (`ScanQueue`, `ScanDlq`) + `QueueWorker` |
| Air-Gapped APK & Repack Analyzer | Step Functions (`Flow`) + Container Lambda (`Analyze`) in `PRIVATE_ISOLATED` VPC (`nat_gateways=0`, S3 & DynamoDB Gateway Endpoints), `extract.py`, `rules.py`, `official_signers.py`, `links.py` |
| Second Malware Signal | Amazon GuardDuty Malware Protection for S3 (`CfnMalwareProtectionPlan`) + Step Functions tag polling |
| Victim Triage, PDF, Speech & Translation | Hindi/English `1930` recovery wizard, Complaint Pack PDF (`fpdf2` + `uharfbuzz` + `NotoSansDevanagari`, expiring S3 link), Amazon Polly (`Kajal` neural), Amazon Bedrock Nova Lite OCR (`WordGuardrail`), Amazon Transcribe, Amazon Translate (`mr`, `ta`, `te`, `bn`, `gu`), expiring Helper Links, Moderated Community Reports |
| Campaign Investigation & Approval | Bedrock AgentCore Runtime (`arm64` Strands agent) + AgentCore Gateway (`AWS_IAM` MCP) + Cedar PolicyEngine (`ENFORCE`) + Step Functions `DraftApproval` (`.waitForTaskToken`) + EventBridge `NewCampaignDetected` -> SNS |
| Anonymous Trends & Observability | DynamoDB Streams -> `TrendIngest` -> S3 (`Trends`) + Glue/Athena (`scan_events`), CloudWatch Dashboard (`Shagun-dev-ops`), X-Ray tracing, SNS Alarms, AWS Budget (`$25/mo`) |

## Local Verification & Deployment (Windows PowerShell / Linux)

Requires Python 3.12, Node 22, Docker Desktop (running), and AWS CLI configured for `us-east-1`.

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
- Amazon Bedrock (`us.amazon.nova-micro-v1:0` and `us.amazon.nova-lite-v1:0` behind `AWS::Bedrock::Guardrail` for optional calm rewording and screenshot text transcription; `us.anthropic.claude-haiku-4-5-20251001-v1:0` on Bedrock AgentCore Runtime for operator campaign drafting). Deterministic code (`analyzer/rules.py` and `analyzer/scam_text.py`) decides every verdict.
