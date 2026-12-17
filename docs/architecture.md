# Architecture
    Phone -> CloudFront (OAC) -> S3 (Site, BLOCK_ALL)
    Phone -> WAFv2 (IP rate limit) -> API Gateway (throttle) -> Lambda Api -> S3 Presigned POST (Uploads, CloudFront CORS, 1-day expiry)
    Api -> SQS ScanQueue (+ ScanDlq) -> Lambda QueueWorker -> Step Functions Flow:
        Analyze (container Lambda, PRIVATE_ISOLATED VPC, nat_gateways=0, S3 + DynamoDB VPC Endpoints)
        -> CheckTag (GuardDutyMalwareScanStatus Wait/Poll loop with 6-check timeout)
        -> Finish (indicator linking, Bedrock Guardrail summary, DynamoDB SCAN# + CACHE#)
        (on parse/extract error -> CheckTag -> Failed -> "could_not_check" or "danger_signs" if GuardDuty THREATS_FOUND)
    Api POST /voice -> Amazon Polly (Kajal neural hi-IN / en-IN)
    Operator -> SampleIngest Lambda -> Secrets Manager -> MalwareBazaar -> S3 Samples (AES zip) -> Isolated Analyze (pyzipper)
    Operator -> AgentCore Runtime (Strands, arm64) -> AgentCore Gateway (IAM SigV4 MCP) -> Cedar PolicyEngine (ENFORCE) -> AgentTools Lambda (DynamoDB Query IND# / PutItem DRAFT#)

## Data (one DynamoDB table)
| pk | sk | Holds |
|---|---|---|
| `SCAN#<id>` | `RESULT` | verdict, rules, explanation, sha256, guardduty_status; 24h TTL |
| `CACHE#<sha256>#<rules_version>` | `RESULT` | cached static facts (without filename) and result; 24h TTL |
| `IND#cert#<val>` / `IND#host#<val>` | `<sha256>` | link between flagged samples (`IGNORE_CERTS` excludes AOSP test keys) |
| `DRAFT#<id>` | `REPORT` | unapproved takedown draft (`approved=False`) |

## API
- `POST /uploads` -> `{scanId, upload: {url, fields}}`
- `POST /scans` `{scanId, name}` -> `202` (enqueues to SQS)
- `GET /scans/{id}` -> `{status: "running"}` or `{status: "done", result, explanation, reworded?, related, guardduty_status, cached}`
- `POST /voice` `{text, lang}` -> `{audio_b64, contentType: "audio/mpeg"}`

## Known Limits
No login on the public check, so WAFv2 IP rate limiting and API Gateway throttling protect the endpoint. A shared host can be a legitimate service and is weak evidence. Public AOSP test keys are excluded from cross-sample linking via `IGNORE_CERTS`.
