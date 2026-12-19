# Documentation Index

| Document | Audience & Purpose |
|---|---|
| [README.md](../README.md) | Problem, 60-second walkthrough, verified metrics, feature status across all 62 items, limits, and credits |
| [ARCHITECTURE.md](../ARCHITECTURE.md) | System boundaries, internet-isolated VPC design, Trace privacy model, and Mermaid data-flow diagram |
| [TESTING.md](../TESTING.md) | Unit tests, `cdk synth`, MalwareBazaar/F-Droid scoring script, headless UI checks, and live AWS checks |
| [features.md](features.md) | Row-by-row status (`shipped`, `partial`, `not built`) for all 62 planned P0, P1, and P2 features |
| [results.md](results.md) | Held-back test-set accuracy (`results.csv`), `us-east-1` Tier 1–3 checks, and 5/20/50 load timings |
| [bench.md](bench.md) | Comparative 6-baseline ablation with 95% Wilson CIs and 10-seed bootstraps |
| [stress.md](stress.md) | 10,000-scenario deterministic stress and latency invariant receipts |
| [user-testing.md](user-testing.md) | 7 mobile family tryouts (`4` elders + `3` relatives), 6 live CloudFront sessions, 6 API runs, negative IAM probes, and DynamoDB/S3 data storage map |
| [claims.md](claims.md) | Verifiable claims table linking every metric to local receipts and unverified boundaries |
| [architecture.md](architecture.md) | Detailed AWS resource topology and data-flow diagram |
| [aws-fit-audit.md](aws-fit-audit.md) | Mapping of Shagun Check protections to AWS primitives and deliberate exclusions |
| [environment.md](environment.md) | Every environment variable read by CDK, Lambdas, evaluation, and verification scripts |
| [decisions.md](../decisions.md) | Architectural and engineering decisions with trade-offs |
| [openapi.yaml](../openapi.yaml) | HTTP API contract for uploads, scans, lookup, rescue links, anonymous chain, spread, PDF, and triage |
