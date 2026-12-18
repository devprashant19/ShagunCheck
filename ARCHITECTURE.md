# Shagun Check Architecture

Shagun Check separates untrusted APK parsing from the public internet and keeps verdicts inside deterministic Python rules (`analyzer/rules.py`). Models explain, transcribe, or draft reports only after deterministic code decides; they cannot change a verdict.

```mermaid
flowchart LR
  User["Phone / Elder Browser (PWA < 300 KB)"] -->|"1. Local SHA-256 + Checks"| Edge["CloudFront OAC + WAFv2 + API Gateway"]
  Edge -->|"2. Lookup / Scans / Rescue / Chain"| Api["Api Container Lambda"]
  Api -->|"Presigned S3 POST (1-day TTL)"| Uploads["S3 Uploads Bucket"]
  Api -->|"Burst Queue"| SQS["SQS ScanQueue + DLQ"]
  SQS -->|"Trigger"| SFN["Step Functions Flow"]
  SFN -->|"Zero Internet (nat_gateways=0)"| Iso["Isolated VPC Analyze Container"]
  Uploads -->|"S3 Malware Scan"| GD["GuardDuty Malware Protection"]
  Iso -->|"Verdict + Ref ID"| DDB["DynamoDB Single Table"]
  Api -->|"Voice / Transcribe / Vision"| AI["Polly + Transcribe + Translate + Bedrock Guardrails"]
  Api -->|"T3 Atomic Consume"| DDB
  Api -->|"T4 Token Edges"| AppSync["AppSync Events (IAM)"]
  Api -->|"T5 Anon Stream"| Kin["Kinesis -> Firehose -> S3 -> Athena"]
```

For full AWS resource details, IAM boundaries, AgentCore Cedar policies, and evaluation isolation, see [docs/architecture.md](docs/architecture.md), [docs/aws-fit-audit.md](docs/aws-fit-audit.md), and [decisions.md](decisions.md).
