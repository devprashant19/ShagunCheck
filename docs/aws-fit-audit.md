# AWS Architecture Alignment

| Requirement | AWS Implementation | Status |
|---|---|---|
| Serverless static edge & offline PWA | Private S3 + CloudFront (OAC, HTTPS redirect) + Service Worker (`sw.js`) | Deployed in `us-east-1` |
| Public abuse & burst protection | Regional AWS WAFv2 + API Gateway throttling (`429` burst verified) + SQS + DLQ | Deployed & verified |
| Internet-isolated APK & repack analysis | Container Lambda in `PRIVATE_ISOLATED` VPC (`nat_gateways=0`, S3 & DDB Endpoints) | Deployed & verified (`us-east-1`) |
| Second malware signal | GuardDuty Malware Protection for S3 (`CfnMalwareProtectionPlan`) + SFN polling | Deployed & verified |
| Single-table DynamoDB & caching | 24h scan/cache TTL, `SIGNER#`, `IND#`, `DRAFT#`, `HELPER#`, `COMMUNITY#ALL`, `TR#`, `TREND#ALL` | Deployed & verified |
| Operator-only sample pipeline | Secrets Manager + `SampleIngest` Lambda -> private `Samples` S3 (`develop`/`test` + S3 key prefix `eval/features/*.json`) | Deployed & verified |
| Hindi PDF, Polly, Vision OCR, Transcribe, Translate | `fpdf2`+`uharfbuzz` S3 presigned PDF, Polly `Kajal`, Nova Lite + `WordGuardrail`, Transcribe, Translate | Deployed & verified |
| Governed investigator & approval flow | AgentCore Runtime -> IAM Gateway -> Cedar `ENFORCE` -> SFN `DraftApproval` (`.waitForTaskToken`) | Deployed & verified |
| Anonymous trend analytics & observability | DynamoDB Streams -> `TrendIngest` -> S3 `Trends` + Glue/Athena, EventBridge -> SNS, X-Ray, CloudWatch Dashboard & Alarms | Deployed & verified |

Deliberately excluded: LLM-decided verdicts, EC2/NAT Gateways/SageMaker endpoints, Cognito on public checking, outbound link probing (`network_requests = 0` on `/checks/link`), and unverified official certificates.
