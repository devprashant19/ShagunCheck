# Architecture
    Phone (Offline-capable PWA) -> CloudFront (OAC) -> S3 (Site, BLOCK_ALL)
    Phone -> Browser SHA-256 -> POST /scans/lookup (skip upload on CACHE# hit)
    Phone -> WAFv2 (IP rate limit) -> API Gateway (throttle, IAM auth on /drafts/* & /moderate) -> Container Lambda Api -> S3 Presigned POST (Uploads, CloudFront CORS, 1-day expiry)
    Api -> SQS ScanQueue (+ ScanDlq) -> Lambda QueueWorker -> Step Functions Flow:
        Analyze (container Lambda, PRIVATE_ISOLATED VPC, nat_gateways=0, S3 + DynamoDB VPC Endpoints, official signer check + dex/permission repack fingerprint)
        -> CheckTag (GuardDutyMalwareScanStatus Wait/Poll loop with 6-check timeout)
        -> Finish (IND# cert/repack/dex/host linking, EventBridge NewCampaignDetected -> SNS, Bedrock Guardrail summary, DynamoDB SCAN# + CACHE#)
    DynamoDB Streams (NEW_IMAGE) -> TrendIngest -> S3 Trends -> Glue/Athena scan_events (anonymized counts >= 5)
    Api Auxiliary Tools:
      - POST /reports/pdf -> fpdf2 + uharfbuzz + NotoSansDevanagari -> S3 expiring GET URL
      - DELETE /scans/{id} -> removes S3 object + SCAN# item immediately
      - POST /checks/text, /checks/link (0 outbound requests), /checks/upi -> deterministic scam_text.py
      - POST /checks/screenshot -> Bedrock Nova Lite Vision + WordGuardrail OCR (user confirms)
      - POST/GET /checks/voice-intake + /voice-triage -> Amazon Transcribe + fixed decision tree
      - POST /voice (Polly Kajal) · POST /translate (Amazon Translate + 30d DynamoDB cache)
      - POST/GET /helper-links (HMAC + TTL) · POST/GET /community-reports (+ IAM /moderate)
    Operator -> SampleIngest Lambda -> Secrets Manager -> MalwareBazaar -> S3 Samples (<set>/<sha256>.zip) -> Isolated Analyze (pyzipper)
    Operator -> AgentCore Runtime -> AgentCore Gateway (IAM SigV4 MCP) -> Cedar PolicyEngine (ENFORCE) -> AgentTools -> DraftApproval SFN (.waitForTaskToken)

## Data (Single DynamoDB Table)
| pk | sk | Holds |
|---|---|---|
| `SCAN#<id>` | `RESULT` | verdict, rules, links (with strength), explanation, sha256, guardduty_status; 24h TTL |
| `CACHE#<sha256>#<rules_version>` | `RESULT` | cached static facts (without filename) and result; 24h TTL |
| `SIGNER#<package>` | `META` | verified official package certificates & sources |
| `IND#<cert\|repack\|dex\|host>#<val>` | `<sha256>` | indicator links across flagged samples |
| `ALERTED#IND#<kind>#<val>` | `SENT` | atomic deduplication gate for EventBridge new-campaign alerts |
| `DRAFT#<id>` | `REPORT` | takedown draft + SFN `task_token` + `approved` boolean |
| `HELPER#<token>` | `VIEW` | expiring read-only relative helper view; TTL |
| `COMMUNITY#ALL` | `ITEM#<id>` | PII-redacted scam report (`approved=False` until moderated) |
| `TR#<hash>#<lang>` | `TXT` | cached machine translation; 30d TTL |
| `TREND#ALL` | `VERDICT#<v>` | anonymous aggregate verdict counters (`>= 5` threshold enforced on read) |
