# Architectural & Engineering Decisions

This log records verified architectural choices and enhancements implemented in **Shagun Check** on AWS.

---

## 1. AWS Region & Quota Alignment (`us-east-1`)
- **Decision:** Deploy the stack to `us-east-1` (`Shagun-dev`) with an AWS Resource Group (`ShagunCheck`) and an AWS Budget alert (`ShagunCheck-Monthly`, \$25/month).
- **Enhancement:** Provides a 400 concurrent Lambda execution limit (vs. 10 in `ap-south-1`) alongside active Bedrock (`us.amazon.nova-micro-v1:0`, `us.anthropic.claude-haiku-4-5-20251001-v1:0`) and Bedrock AgentCore Runtime, Gateway, and Policy Engine availability.
- **Cost Discipline:** Serverless pay-per-use primitives only (no NAT Gateways, no EC2 instances, no idle SageMaker endpoints).

## 2. Single-Origin Edge & Strict CORS
- **Decision:** Serve the frontend from a private S3 bucket (`BLOCK_ALL`, SSL enforced) through CloudFront with Origin Access Control (`REDIRECT_TO_HTTPS`), and restrict CORS on both API Gateway and the `Uploads` S3 bucket exclusively to the deployed CloudFront origin.
- **Enhancement:** Eliminates cross-origin upload abuse while keeping direct browser-to-S3 presigned `POST` uploads working without API Gateway payload overhead, protected by regional AWS WAFv2 (1,000 req/5 min IP rate limit) and API Gateway throttling (20 req/s, burst 40).

## 3. Air-Gapped Malware Analysis Sandbox
- **Decision:** Run `Analyze` as a Python 3.12 container Lambda inside a `PRIVATE_ISOLATED` VPC (`nat_gateways=0`, zero internet route) connected solely via AWS Gateway VPC Endpoints for **S3** and **DynamoDB**.
- **Enhancement:** Prevents any parsed APK payload or exploited parser from making outbound network connections, while permitting zero-egress S3 object reads and DynamoDB SHA-256 cache lookups.

## 4. Operator-Only Real-Sample Ingestion & Isolated AES Extraction
- **Decision:** Keep all MalwareBazaar API credentials in AWS Secrets Manager (`shaguncheck/malwarebazaar-auth-key`) and ingest raw AES-encrypted sample archives via an operator-only IAM-invoked Lambda (`SampleIngest`) into a private, non-served S3 bucket (`Samples`). Perform AES decryption (`pyzipper`) and static extraction strictly inside the isolated VPC `/tmp` directory, persisting only metadata JSON (`facts/<sha256>.json`).
- **Enhancement:** Ensures real malware samples never touch developer workstations or public endpoints while enabling repeatable evaluation on real SpyNote/SpyMax campaigns.

## 5. Deterministic Rules Engine, Certificate Grouping & Three-Tier Verdict
- **Decision:** Keep verdicts 100% deterministic in [analyzer/rules.py](analyzer/rules.py) (`RULES_VERSION = "2026.12-2"`), perform Union-Find grouping on non-test signing certificates before rule tuning so cloned samples never cross `develop`/`test`, exclude official AOSP public test-key SHA-256 hashes (`IGNORE_CERTS`), and introduce a `caution` tier (`CAUTION_THRESHOLD = 3`, `THRESHOLD = 6`) alongside `SCREEN_OVERLAY` and `STAGED_DROPPER` rules.
- **Enhancement:** Eliminated false alarms on legitimate SMS/notification-access apps in the held-back test set (`0/17` normal false alarms) while flagging `18/18` held-back SpyNote/SpyMax samples (`16/18` `danger_signs`, `2/18` `caution`).

## 6. Dual-Signal Detection with Amazon GuardDuty Malware Protection for S3
- **Decision:** Enable `AWS::GuardDuty::MalwareProtectionPlan` (`ENABLED` post-scan tagging) on the `incoming/` prefix of `Uploads`, and add a Step Functions polling loop (`CheckTag` + `Wait` with 6-check timeout) feeding `rules.merge_second_signal`.
- **Enhancement:** `THREATS_FOUND` forces `danger_signs` (verified live on AWS's EICAR antivirus test pattern in 11.42s), while `NO_THREATS_FOUND` or a polling timeout never weakens the deterministic static verdict.

## 7. Accessible Bilingual Recovery Guidance, Polly Voice & Bedrock Guardrails
- **Decision:** Build a high-contrast, large-text (20px+, 48px+ touch targets), keyboard-navigable Hindi and English web UI featuring a five-screen "I already installed it" wizard grounded in official Indian Cybercrime (`1930` / `cybercrime.gov.in`) guidance, a Web Share API family warning card (with clipboard fallback), an AWS Polly `Kajal` neural `POST /voice` endpoint, and optional Amazon Bedrock Nova Micro rewording protected by `AWS::Bedrock::Guardrail` (`WordGuardrail`).
- **Enhancement:** Makes emergency containment actionable for older and non-technical relatives while ensuring the guardrail blocks misleading reassurance terms and always falls back to fixed verified translations.

## 8. Governed Campaign Investigation via AgentCore Runtime, Gateway & Cedar Policy
- **Decision:** Host the Strands investigator agent on **Amazon Bedrock AgentCore Runtime** (`linux/arm64`), route tool calls via IAM SigV4 MCP to **AgentCore Gateway** (`AWS_IAM` authorizer, `ShagunTools` Lambda target), enforce **AgentCore Policy Engine** (`ENFORCE` mode) with scoped Cedar policies (`AgentCore::IamEntity`, `kind` in `["cert", "host"]`, non-empty `summary`), and restrict `AgentTools` DynamoDB IAM permissions with `dynamodb:LeadingKeys` conditions (`IND#*` Query, `DRAFT#*` PutItem).
- **Enhancement:** Mechanically prevents the agent from contacting external hosts, fabricating campaigns on single samples, or executing unauthorized actions under hostile prompt-injection inputs, with all allow/deny policy evaluations recorded in CloudWatch vended logs.

## 9. SHA-256 Fact Caching, SQS/DLQ Buffering & Operational Observability
- **Decision:** Cache extracted APK static facts (excluding filename) in DynamoDB by `sha256` and `RULES_VERSION` (24h TTL) while re-evaluating filename lure rules per upload, buffer `POST /scans` through SQS + DLQ (`QueueWorker`), publish a 5-widget CloudWatch Dashboard (`Shagun-dev-ops`) and SNS-backed CloudWatch Alarms, apply `RemovalPolicy.RETAIN` for `prod` data resources, and automate OIDC CI/CD deployment with manual production approval in `.github/workflows/deploy.yml`.
- **Enhancement:** Delivered `5/5`, `20/20`, and `50/50` concurrent end-to-end uploads with zero errors, preserves lure-name detection on cached APK payloads, and prevents burst throttling.
