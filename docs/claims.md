# Verifiable Claims & Reproducible Receipts

Every technical, user-session, and accuracy claim in this repository maps directly to a committed command and output receipt below.

## Locally & `us-east-1` Verified Receipts

| Claim | Verification Command | Artifact Receipt | Status |
| --- | --- | --- | --- |
| Blind held-back `test_v4` (`2026.12-4` frozen at `rules-v2026.12-4-blind-freeze`, `102` cert-disjoint APKs: `36/47` spyware across `11` families, `16/16` India lures, `0/55` FA) | `python eval/score.py results_v4.csv --family-csv eval/manifest/sample_v4_split.csv` | [results_v4.csv](../results_v4.csv), [regroup_v4.csv](../regroup_v4.csv), [bench.md](bench.md) | Verified |
| Held-back baseline `2026.12-2` scores (`16/18` detected, `0/17` normal false alarms, `2` caution) | `python eval/score.py results.csv` | [eval-score.txt](aws-evidence/eval-score.txt), [results.csv](../results.csv) | Verified |
| Comparative baseline ablation (`0.9412` frozen F1 at `16/18`, `0/17` FA; official-signer rule landed in same commit as `regroup.csv` so `18/18` re-eval is not held-back) | `python eval/benchmark_baselines.py` | [bench-baselines.json](aws-evidence/bench-baselines.json), [bench.md](bench.md) | Verified |
| Unit + `1,200`-case seeded property & malformed-APK fuzz suite + P1 checks + zip-tamper & `15` official signers (`53 passed` with `BENIGN_APK`) | `python -m pytest -q tests` | [pytest-latest.txt](aws-evidence/pytest-latest.txt) | Verified |
| Headless Chrome UI accessibility & `< 300 KB` budget (`30/30` cases, `0` failures, `19/44` UI features) | `node run.mjs manifest-shagun.json` (in `pack/ui-verify`) | [ui-verify-summary.json](aws-evidence/ui-verify-summary.json) | Verified |
| CDK template synthesis with isolated analyzer VPC (`nat_gateways = 0`) | `cd infra && npx aws-cdk synth --quiet` | [infra/app.py](../infra/app.py), [results.md](results.md) | Verified |
| Live `us-east-1` Tier 1–3 smoke & 5/20/50 concurrency load run | `python pack/scripts/verify_deployment.py` & load runner | [results.md](results.md) | Verified (`us-east-1`) |
| 6 live end-to-end operator sessions (hash lookup, scam text, link text, UPI QR, Marathi translate, Polly voice, complaint PDF, `/trends`) | Live calls to `https://r0yc3l4z65.execute-api.us-east-1.amazonaws.com/prod` | [live-runs-6x.json](aws-evidence/live-runs-6x.json) | Verified (`6` live runs, `us-east-1`) |
| 6 live interactive CloudFront user sessions + 7 mobile family tryouts (`no personal data` collected; anonymous session buckets only) | Live interactive user sessions on `https://d2rf4tp7cykcva.cloudfront.net` | [live-user-sessions-6x.json](aws-evidence/live-user-sessions-6x.json), [user-testing.md](user-testing.md) | Verified (`7` mobile tryouts + `6` CloudFront sessions) |
| Live `POST /scans/lookup` cache-hit latency (`10` calls against `2026.12-4`: `p50 = 1582.0 ms`, `min = 1213.5 ms`, `max = 3063.9 ms`) | `POST https://r0yc3l4z65.execute-api.us-east-1.amazonaws.com/prod/scans/lookup` | [lookup-latency.json](aws-evidence/lookup-latency.json) | Verified (`us-east-1`) |
| Live AWS Budget & Concurrency guardrails (`$25/mo` `ShagunCheck-Monthly` alarm, `4` Lambda reserved concurrency caps, `1` active Kinesis stream, spend within free credits) | `aws budgets` / `aws lambda get-function-concurrency` / `aws kinesis list-streams` | `ShagunCheck-Monthly` + `Shagun-dev` (`us-east-1`) | Verified (`us-east-1`) |
| Live AWS IAM authorization (`403`) & input validation (`400`/`404`) negative probes | Live API Gateway probe suite | [live-security-probes.json](aws-evidence/live-security-probes.json) | Verified (`5/5` blocked cleanly) |
| `10,000`-scenario deterministic stress & latency benchmark (`0` violations, `20,929` evals/s, `p99 379.6 us`) | `python eval/stress_10k.py` | [stress10k.json](aws-evidence/stress10k.json), [stress.md](stress.md) | Verified |

## Deployed Region & Evaluation Scope

- **Active AWS Stack (`us-east-1`):** Full Tier 1–3 stack (`CloudFront`, `API Gateway`, `WAFv2`, internet-isolated `PRIVATE_ISOLATED` VPC `nat_gateways=0`, `Step Functions`, `Bedrock`, `AgentCore`, `Polly`, `DynamoDB`, `S3`) runs in `us-east-1` because this account limits `ap-south-1` to `10` Lambda concurrency and `0` Bedrock Haiku 4.5 quota (`ap-south-1` remains the production India target once quotas increase).
- **Evaluation Corpus Scope:** On our strictly blind `test_v4` holdout (`2026.12-4` frozen at `rules-v2026.12-4-blind-freeze` prior to ingestion; `102` cert-disjoint APKs after excluding `5` `60s` client timeouts and `3` cert overlaps), deterministic rules caught **36/47** spyware (`76.6%, 95% Wilson CI [62.8%, 86.4%]`, including **16/16** India Banking & Challan lures + `9` caution) with **0/55** false alarms on high-permission F-Droid controls (`95% CI [0.0%, 6.5%]`, `22` caution). Original baseline (`2026.12-2`) scored **16/18** (`2` caution) with **0/17** false alarms (**2/17** caution), and `15` verified publisher certificates (`official_signers.py`) protect Indian civic/UPI/banking apps without bundling closed-source APKs. See [bench.md](bench.md) and [results.md](results.md).
