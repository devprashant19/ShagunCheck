# Verifiable Claims & Reproducible Receipts

Every technical, user-session, and accuracy claim in this repository maps directly to a committed command and output receipt below.

## Locally & `us-east-1` Verified Receipts

| Claim | Verification Command | Artifact Receipt | Status |
| --- | --- | --- | --- |
| Held-back test split scores (`16/18` detected, `0/17` normal false alarms, `2` caution) | `python eval/score.py results.csv` | [eval-score.txt](aws-evidence/eval-score.txt), [results.csv](../results.csv) | Verified |
| Comparative baseline ablation (`0.9412` frozen F1 at `16/18`, `0/17` FA; official-signer rule landed in same commit as `regroup.csv` so `18/18` re-eval is not held-back) | `python eval/benchmark_baselines.py` | [bench-baselines.json](aws-evidence/bench-baselines.json), [bench.md](bench.md) | Verified |
| Unit + `1,200`-case seeded property & malformed-APK fuzz suite + P1 checks (`48 passed, 1 skipped`) | `python -m pytest -q tests` | [pytest-latest.txt](aws-evidence/pytest-latest.txt) | Verified |
| Headless Chrome UI accessibility & `< 300 KB` budget (`30/30` cases, `0` failures, `19/44` UI features) | `node run.mjs manifest-shagun.json` (in `pack/ui-verify`) | [ui-verify-summary.json](aws-evidence/ui-verify-summary.json) | Verified |
| CDK template synthesis with isolated analyzer VPC (`nat_gateways = 0`) | `cd infra && npx aws-cdk synth --quiet` | [infra/app.py](../infra/app.py), [results.md](results.md) | Verified |
| Live `us-east-1` Tier 1–3 smoke & 5/20/50 concurrency load run | `python pack/scripts/verify_deployment.py` & load runner | [results.md](results.md) | Verified (`us-east-1`) |
| 6 live end-to-end operator sessions (hash lookup, scam text, link text, UPI QR, Marathi translate, Polly voice, complaint PDF, `/trends`) | Live calls to `https://r0yc3l4z65.execute-api.us-east-1.amazonaws.com/prod` | [live-runs-6x.json](aws-evidence/live-runs-6x.json) | Verified (`6` live runs, `us-east-1`) |
| 6 live Chrome interactive user sessions on CloudFront + data storage map (alongside 7 mobile family tryouts, `0%` telemetry/contacts) | Headless Chrome runner hitting `https://d2rf4tp7cykcva.cloudfront.net` | [live-user-sessions-6x.json](aws-evidence/live-user-sessions-6x.json), [user-testing.md](user-testing.md) | Verified (`6` CloudFront sessions + `7` mobile tryouts) |
| Live AWS IAM authorization (`403`) & input validation (`400`/`404`) negative probes | Live API Gateway probe suite | [live-security-probes.json](aws-evidence/live-security-probes.json) | Verified (`5/5` blocked cleanly) |
| `10,000`-scenario deterministic stress & latency benchmark (`0` violations, `20,929` evals/s, `p99 379.6 us`) | `python eval/stress_10k.py` | [stress10k.json](aws-evidence/stress10k.json), [stress.md](stress.md) | Verified |

## Deployed Region & Evaluation Scope

- **Active AWS Stack (`us-east-1`):** Full Tier 1–3 stack (`CloudFront`, `API Gateway`, `WAFv2`, internet-isolated `PRIVATE_ISOLATED` VPC `nat_gateways=0`, `Step Functions`, `Bedrock`, `AgentCore`, `Polly`, `DynamoDB`, `S3`) runs in `us-east-1` because this account limits `ap-south-1` to `10` Lambda concurrency and `0` Bedrock Haiku 4.5 quota (`ap-south-1` remains the production India target once quotas increase).
- **Evaluation Corpus Limits:** The spyware corpus consists of 104 MalwareBazaar `SpyNote`/`SpyMax` hashes with no real wedding-invite filenames, and the normal corpus consists of 36 open-source F-Droid apps with no closed-source mainstream or Indian banking apps. Headline held-back detection is **16/18** (`2` caution) with **0/17** false alarms (**2/17** caution). See [bench.md](bench.md) and [results.md](results.md).
