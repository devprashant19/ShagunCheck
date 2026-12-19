# Verifiable Claims & Reproducible Receipts

Every technical and accuracy claim in this repository maps to a committed command or artifact below. Unverified targets (such as the `ap-south-1` CloudFront deployment awaiting AWS account verification) are separated explicitly.

## Locally & `us-east-1` Verified Receipts

| Claim | Verification Command | Artifact Receipt | Status |
| --- | --- | --- | --- |
| Held-back test split scores (`16/18` detected, `0/17` normal false alarms, `2` caution) | `python eval/score.py results.csv` | [eval-score.txt](aws-evidence/eval-score.txt), [results.csv](../results.csv) | Verified |
| Comparative 6-baseline ablation (`0.9412` frozen F1, `1.0000` with `official_signers`, `18/18` test, `101/104` corpus) | `python eval/benchmark_baselines.py` | [bench-baselines.json](aws-evidence/bench-baselines.json), [bench.md](bench.md) | Verified |
| Unit + `1,200`-case seeded property & malformed-APK fuzz suite + P1 checks (`48 passed, 1 skipped`) | `python -m pytest -q tests` | [pytest-latest.txt](aws-evidence/pytest-latest.txt) | Verified |
| Headless Chrome UI accessibility & `< 300 KB` budget (`30/30` cases, `0` failures, `19/44` UI features) | `node run.mjs manifest-shagun.json` (in `pack/ui-verify`) | [ui-verify-summary.json](aws-evidence/ui-verify-summary.json) | Verified |
| CDK template synthesis with isolated analyzer VPC (`nat_gateways = 0`) | `cd infra && npx aws-cdk synth --quiet` | [infra/app.py](../infra/app.py), [results.md](results.md) | Verified |
| Live `us-east-1` Tier 1–3 smoke & 5/20/50 concurrency load run | `python pack/scripts/verify_deployment.py` & load runner | [results.md](results.md) | Verified (`us-east-1`) |
| 6 live end-to-end operator sessions (hash lookup, scam text, link text, UPI QR, Marathi translate, Polly voice, complaint PDF, `/trends`) | Live calls to `https://r0yc3l4z65.execute-api.us-east-1.amazonaws.com/prod` | [live-runs-6x.json](aws-evidence/live-runs-6x.json) | Verified (`6` live runs, `us-east-1`) |

## Account-Gated / Unverified Items

- **`ap-south-1` (`345243241455`) live stack (`CloudFront` + `Bedrock`):** `CDKToolkit`, secrets, monthly budget, and 3 ECR container images are pushed, while `CloudFront` and `Bedrock` creation wait on AWS account verification (`403 AccessDenied`). Listed as unverified for `ap-south-1` until post-verification deploy finishes.
- **Population-level wedding lure prevalence:** The held-back spyware corpus comes from MalwareBazaar (`SpyNote`/`SpyMax`), not scraped live WhatsApp wedding messages. See [bench.md](bench.md).
