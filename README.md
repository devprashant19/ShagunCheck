# Shagun Check

Checks a forwarded Android `.apk` file for scam-app danger signs in **Hindi and English** before installation, and guides victims through the critical first hour if they already installed one. Static analysis only — files are never installed or executed.

- **Live Web App (AWS CloudFront, `us-east-1`):** https://d2rf4tp7cykcva.cloudfront.net
- **Architecture & AWS Fit:** [docs/architecture.md](docs/architecture.md) · [docs/aws-fit-audit.md](docs/aws-fit-audit.md) · [decisions.md](decisions.md)
- **Measured Evaluation & Load Results:** [docs/results.md](docs/results.md)

## Implemented AWS Stack

| Component | AWS Services & Verification |
|---|---|
| Edge & Web UI | S3 (`Site`) + CloudFront (`OAC`, HTTPS), bilingual Hindi/English UI, 5-step `1930` / `cybercrime.gov.in` recovery wizard, Web Share family warning card |
| API & Burst Buffer | Regional WAFv2 + API Gateway (`CloudFront`-only CORS) + Lambda (`Api`, `QueueWorker`) + SQS (`ScanQueue`, `ScanDlq`) + Polly (`POST /voice`, `Kajal` neural) |
| Air-Gapped Analyzer | Step Functions (`Flow`) + Container Lambda (`Analyze`) in `PRIVATE_ISOLATED` VPC (`nat_gateways=0`, S3 & DynamoDB Gateway Endpoints) + deterministic `analyzer/rules.py` (`2026.12-2`) |
| Second Signal | Amazon GuardDuty Malware Protection for S3 (`CfnMalwareProtectionPlan`) + Step Functions tag polling (`THREATS_FOUND` forces `danger_signs`) |
| Guarded Summarizer | Amazon Bedrock (`us.amazon.nova-micro-v1:0`) behind `AWS::Bedrock::Guardrail` (`WordGuardrail`) with fixed verified translations as primary/fallback |
| Campaign Investigator | Amazon Bedrock AgentCore Runtime (`arm64` Strands agent) + AgentCore Gateway (IAM SigV4 MCP) + Cedar PolicyEngine (`ENFORCE`) + scoped DynamoDB IAM (`IND#*` Query, `DRAFT#*` PutItem) |
| Real-Sample Pipeline | Secrets Manager (`shaguncheck/malwarebazaar-auth-key`) + `SampleIngest` Lambda -> private `Samples` S3 bucket -> isolated `pyzipper` AES extraction (`104` MalwareBazaar hashes) |
| Operations & CI/CD | DynamoDB `sha256` + `RULES_VERSION` caching, X-Ray tracing, CloudWatch Dashboard (`Shagun-dev-ops`), 4 SNS-wired Alarms, `prod` `RETAIN` policy, GitHub Actions OIDC deploy |

## Local Test & Deploy (Windows PowerShell / Linux)

Requires Python 3.12, Node 22, Docker Desktop (running), and AWS CLI configured for `us-east-1`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m pytest -q tests
node --check web/app.js
cd infra
npx --yes aws-cdk@2.1151.0 synth -q
npx --yes aws-cdk@2.1151.0 bootstrap
npx --yes aws-cdk@2.1151.0 deploy -c env=dev
```

Set `-c env=prod` for production (`RemovalPolicy.RETAIN` on DynamoDB, S3 buckets, SQS queues, and CloudWatch logs). Remove a dev stack with `npx aws-cdk destroy -c env=dev`.

## AI Tools Used
- Google Antigravity coding assistant (architecture verification, AWS CDK deployment, test automation, and documentation).
- Amazon Bedrock (`us.amazon.nova-micro-v1:0` behind `WordGuardrail` for optional plain-language summaries; `us.anthropic.claude-haiku-4-5-20251001-v1:0` on AgentCore Runtime for operator campaign investigation).
