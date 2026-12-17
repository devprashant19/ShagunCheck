# AWS Architecture Alignment

| Requirement | AWS Implementation | Status |
|---|---|---|
| Serverless static edge | Private S3 + CloudFront (OAC, HTTPS redirect) | Deployed in `us-east-1` |
| Public abuse & burst protection | Regional AWS WAFv2 + API Gateway throttling + SQS + DLQ (`QueueWorker`) | Deployed & load-tested (`50/50`, `0` errors) |
| Air-gapped APK analysis | Container Lambda in `PRIVATE_ISOLATED` VPC (`nat_gateways=0`, S3 & DynamoDB Gateway Endpoints) | Deployed & route-table verified |
| Second malware signal | GuardDuty Malware Protection for S3 (`CfnMalwareProtectionPlan`) + Step Functions polling | Deployed & verified on EICAR (`THREATS_FOUND`) |
| Persistence & SHA-256 caching | Single-table DynamoDB (24h scan/cache TTL, `IND#` indicator graph, `DRAFT#` reports, PITR) | Deployed & verified |
| Operator-only sample ingestion | Secrets Manager + `SampleIngest` Lambda -> private `Samples` S3 bucket + isolated `pyzipper` AES unzip | Deployed & tested on 104 MalwareBazaar hashes |
| Accessible voice & guarded rewording | Amazon Polly (`Kajal` neural `hi-IN`/`en-IN`) + Bedrock Nova Micro behind `WordGuardrail` | Deployed & verified |
| Governed investigator agent | Strands Agent on AgentCore Runtime (`arm64`) -> IAM SigV4 AgentCore Gateway -> Cedar PolicyEngine (`ENFORCE`) | Deployed & verified (`ALLOW`/`DENY` logged) |
| Traces, dashboard & alerting | X-Ray active tracing, 5-widget CloudWatch Dashboard (`Shagun-dev-ops`), 4 SNS-wired Alarms | Deployed & forced-alarm tested |

Deliberately excluded: LLM-decided verdicts (verdicts come strictly from deterministic `analyzer/rules.py`), Neptune (simple key lookups fit single-table DynamoDB), Cognito on the public checker (zero-signup emergency UX), EC2/NAT Gateways/SageMaker endpoints (serverless zero-idle cost).
