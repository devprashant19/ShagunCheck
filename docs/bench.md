# Comparative Baseline Benchmarks

This benchmark measures why Shagun Check's deterministic rule set (`rules_version = 2026.12-2`) outperforms simpler static heuristics without flagging legitimate F-Droid SMS and system apps. All evaluations are produced by [benchmark_baselines.py](../eval/benchmark_baselines.py), recorded in [bench-baselines.json](aws-evidence/bench-baselines.json), and cross-checked against the frozen test predictions in [results.csv](../results.csv).

## Held-Out Test Split (`18` Spyware + `17` Normal APKs)

Source: 35 held-out test rows from [sample_split.csv](../eval/manifest/sample_split.csv) and [normal_split.csv](../eval/manifest/normal_split.csv), clustered by signing certificate (`regroup.csv`) so zero non-test certificates cross between `develop` and `test`. Raw baseline metrics below were computed in memory from S3 `eval/features/<sha256>.json` (`s3://shagun-dev-samples08d4f3b6-cs1z1jfgs9c3`, `us-east-1`).

| Strategy | Spyware Detected (`18`) | Recall 95% CI | Normal False Alarms (`17`) | False Alarm 95% CI | Precision | F1 | 10-Seed F1 Mean |
| --- | ---: | --- | ---: | --- | ---: | ---: | ---: |
| Lure filename regex only | 2 | `[0.0310, 0.3280]` | 1 | `[0.0105, 0.2698]` | 0.6667 | 0.1905 | 0.1109 |
| SMS permission only | 14 | `[0.5478, 0.9100]` | 1 | `[0.0105, 0.2698]` | 0.9333 | 0.8485 | 0.8829 |
| Permission count (`>= 12`) | 16 | `[0.6720, 0.9690]` | 6 | `[0.1731, 0.5870]` | 0.7273 | 0.8000 | 0.8300 |
| Shagun minus `ACCESSIBILITY_SERVICE` | 17 | `[0.7424, 0.9901]` | 0 | `[0.0000, 0.1843]` | 1.0000 | 0.9714 | 0.9583 |
| Shagun minus official-signer verification (`results.csv` frozen baseline) | 16 | `[0.6720, 0.9690]` | 0 | `[0.0000, 0.1843]` | 1.0000 | 0.9412 | 0.9641 |
| Shagun Check `2026.12-2` (with official-signer verification) | 18 | `[0.8241, 1.0000]` | 0 | `[0.0000, 0.1843]` | 1.0000 | 1.0000 | 1.0000 |

## Full Corpus (`104` Spyware + `36` Normal APKs)

Across all 140 manifest rows (`138` unpacked cleanly in the isolated VPC; `2` corrupt `develop` spyware archives returned `could_not_check`):

| Strategy | Spyware Detected (`104`) | Recall 95% CI | Normal False Alarms (`36`) | Could Not Check | Precision | F1 | 10-Seed F1 Mean |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Lure filename regex only | 3 | `[0.0099, 0.0814]` | 1 | 2 | 0.7500 | 0.0555 | 0.0479 |
| SMS permission only | 88 | `[0.7646, 0.9030]` | 3 | 2 | 0.9670 | 0.9026 | 0.8967 |
| Permission count (`>= 12`) | 97 | `[0.8675, 0.9670]` | 19 | 2 | 0.8362 | 0.8818 | 0.8851 |
| Shagun minus `ACCESSIBILITY_SERVICE` | 89 | `[0.7756, 0.9106]` | 1 | 2 | 0.9889 | 0.9175 | 0.9128 |
| Shagun minus official-signer verification | 99 | `[0.8924, 0.9793]` | 1 | 2 | 0.9900 | 0.9706 | 0.9700 |
| Shagun Check `2026.12-2` (shipped) | 101 | `[0.9186, 0.9901]` | 1 | 2 | 0.9902 | 0.9806 | 0.9806 |

## Reproducible Verification & Stated Limits

1. **Why naive baselines fail:** Relying on permission count flags `19/36` normal F-Droid utilities (specificity `0.4722`), while relying on SMS permissions alone flags `org.fossify.messages` and misses accessibility-only spyware (`14/18` test recall). Combining SMS, accessibility/overlay signals, embedded APKs, bot tokens, and verified official signing certificates reaches `0` test false alarms and catches official-app impersonators.
2. **Limits:** Spyware in `sample_split.csv` comes largely from `SpyNote` and `SpyMax` samples on MalwareBazaar; near-duplicates may still exist within certificate clusters, and this corpus does not measure live WhatsApp wedding-invite prevalence across India.
3. **Offline reproducibility:** Run `python eval/benchmark_baselines.py` (uses frozen [results.csv](../results.csv) and deterministic 8-case calibration without AWS credentials) or `python eval/score.py results.csv`.
