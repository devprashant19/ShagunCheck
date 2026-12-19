# Environment Variables

Copy [.env.example](../.env.example) for local scripts. Never commit a real `.env` file or secret value.

| Variable | Where Used | Purpose | Default / Example |
|---|---|---|---|
| `AWS_ACCESS_KEY`, `AWS_SECRET_KEY`, `AWS_ACCOUNT_REGION` | Local `.env` scripts | Isolated deployment and verification credentials for a target AWS account | `ap-south-1` |
| `AWS_REGION`, `AWS_DEFAULT_REGION` | `api/handler.py`, `agent/app.py`, `tests/` | Target AWS region for S3 regional endpoints, Polly, AppSync SigV4, and Bedrock | `ap-south-1` / `us-east-1` |
| `ALLOW_ORIGIN` | `infra/app.py`, `api/handler.py` | CloudFront HTTPS origin allowed by CORS headers | `https://<dist>.cloudfront.net` |
| `API_URL` | Live test / client override | Base API Gateway URL (`window.API` is injected via `/config.js` at deploy) | `https://<api>.execute-api.<region>.amazonaws.com/prod` |
| `TABLE` | `infra/app.py`, `api/`, `analyzer/`, `agent/` | Single DynamoDB table (`SCAN#`, `PRAC#`, `CACHE#`, `SIGNER#`, `IND#`, `RESCUE#`, `CHAIN`, `DRAFT#`) | Set by CDK |
| `BUCKET`, `UPLOADS_BUCKET` | `infra/app.py`, `api/`, `analyzer/`, `analyzer/retention.py` | Private uploads S3 bucket with 1-day lifecycle expiration and daily `RetentionAuditor` checks | Set by CDK |
| `SAMPLES_BUCKET` | `infra/app.py`, `analyzer/`, `ingest/` | Private operator-only research samples bucket (no public access or CORS) | Set by CDK |
| `TRENDS_BUCKET` | `infra/app.py`, `api/`, `analyzer/` | S3 bucket holding `events/`, Kinesis Firehose `spread/`, `retention-audit/`, and Synthetics `canary/` logs | Set by CDK |
| `QUEUE_URL` | `infra/app.py`, `api/handler.py` | SQS burst queue feeding `QueueWorker` and Step Functions | Set by CDK |
| `MACHINE`, `BATCH_MACHINE` | `infra/app.py`, `api/handler.py`, `api/sqs_worker.py` | Step Functions ARNs for single (`Flow`) and parallel `Map` batch (`BatchFlow`) APK inspection | Set by CDK |
| `APPROVAL_MACHINE` | `infra/app.py`, `api/handler.py` | Step Functions ARN for `.waitForTaskToken` draft approval (`DraftApproval`) | Set by CDK |
| `ALERT_BUS`, `ALERTS_TOPIC` | `infra/app.py`, `analyzer/handler.py`, `analyzer/retention.py` | EventBridge bus and SNS topic for deduplicated campaign, canary, and >24h retention alerts | `default` / Set by CDK |
| `APPCONFIG_APP`, `APPCONFIG_ENV`, `APPCONFIG_PROFILE` | `infra/app.py`, `analyzer/rules.py`, `api/handler.py` | AWS AppConfig rules application, live environment, and configuration profile IDs | Set by CDK |
| `FORCE_FAULT` | `analyzer/handler.py`, `tests/` | Test-only fault-injection flag (`"1"`) verifying failures route cleanly to `could_not_check` | Unset |
| `GUARDRAIL_ID`, `GUARDRAIL_VERSION` | `infra/app.py`, `analyzer/`, `api/` | Bedrock Guardrail ID and published version (`WordGuardrail`) | Set by CDK |
| `REWORD_MODEL_ID` | `infra/app.py`, `analyzer/handler.py` | Bedrock text model for optional family rewording (`apac.amazon.nova-micro-v1:0` in `ap-south-1`) | Set by `IsApSouth1` |
| `VISION_MODEL_ID` | `infra/app.py`, `api/handler.py` | Bedrock Vision model for screenshot transcription (`apac.amazon.nova-lite-v1:0` in `ap-south-1`) | Set by `IsApSouth1` |
| `MODEL_ID` | `infra/app.py`, `agent/app.py` | Bedrock model used by AgentCore Strands investigator (`in.anthropic.claude-haiku-4-5-20251001-v1:0` in `ap-south-1`) | Set by `IsApSouth1` |
| `GATEWAY_URL` | `infra/app.py`, `agent/app.py` | AgentCore MCP Gateway endpoint guarded by Cedar `PolicyEngine` | Set by CDK |
| `SPREAD_STREAM` | `infra/app.py`, `api/handler.py` | Kinesis Data Stream feeding Firehose -> S3 `spread/` (`T5`) | Set by CDK |
| `APPSYNC_HTTP_ENDPOINT` | `infra/app.py`, `api/handler.py` | AppSync Events HTTP publish host for `/shagun/chain` (`T4`) | Set by CDK |
| `IGNORE_CERTS` | `infra/app.py`, `api/`, `analyzer/` | Comma-separated AOSP public test keys excluded from certificate clustering | AOSP test/platform/shared/media keys |
| `OPERATOR_KEY` | `api/handler.py` (unit tests) | Test-only fallback header `x-operator-key` when API Gateway IAM identity is mocked | Unset in AWS prod/dev |
| `HELPER_SECRET` | `api/handler.py` | HMAC key for signing `/helper-links` and `/rescue-links` tokens (falls back to `TABLE`) | Optional |
| `MB_SECRET` | `infra/app.py`, `ingest/handler.py` | Secrets Manager secret name storing MalwareBazaar `Auth-Key` | `shaguncheck/malwarebazaar-auth-key` |
| `MB_AUTH_KEY` | `ingest/handler.py` | Local override for `MB_SECRET` during standalone ingest tests | Empty by default |
| `SAMPLE_ZIP_PASSWORD` | `analyzer/handler.py`, `eval/` | AES zip password used when reading MalwareBazaar research archives inside isolated VPC | `infected` |
| `BENIGN_APK` | `tests/` | Optional local path to an F-Droid APK for running the skipped extraction test (`test_extract_real_benign_apk`) | Unset by default |
