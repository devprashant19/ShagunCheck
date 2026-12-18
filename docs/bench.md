# Comparative Baseline Benchmarks

This benchmark measures why Shagun Check's deterministic rule set (`rules_version = 2026.12-2`) outperforms simpler static heuristics without flagging legitimate F-Droid SMS and system apps. All evaluations are produced by [benchmark_baselines.py](../eval/benchmark_baselines.py), recorded in [bench-baselines.json](aws-evidence/bench-baselines.json), and cross-checked against the frozen test predictions in [results.csv](../results.csv).

## Held-Out Test Split (`18` Spyware + `17` Normal APKs)

Source: 35 held-out test rows from [sample_split.csv](../eval/manifest/sample_split.csv) and [normal_split.csv](../eval/manifest/normal_split.csv), clustered by signing certificate (`regroup.csv`) so zero non-test certificates cross between `develop` and `test`. Raw baseline metrics below were computed in memory from S3 `eval/features/<sha256>.json` (`s3://shagun-dev-samples08d4f3b6-cs1z1jfgs9c3`, `us-east-1`).

| Strategy | Spyware Detected (`18`) | Caution (`Spyware`) | Normal False Alarms (`17`) | Caution (`Normal`) | Precision | Recall | F1 | Specificity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lure filename regex only | 2 | 0 | 1 | 0 | 0.6667 | 0.1111 | 0.1905 | 0.9412 |
| SMS permission only | 14 | 0 | 1 | 0 | 0.9333 | 0.7778 | 0.8485 | 0.9412 |
| Permission count (`>= 12`) | 16 | 0 | 6 | 7 | 0.7273 | 0.8889 | 0.8000 | 0.6471 |
| Shagun minus `ACCESSIBILITY_SERVICE` | 17 | 1 | 0 | 1 | 1.0000 | 0.9444 | 0.9714 | 1.0000 |
| Shagun minus official-signer verification (`results.csv` frozen baseline) | 16 | 2 | 0 | 2 | 1.0000 | 0.8889 | 0.9412 | 1.0000 |
| Shagun Check `2026.12-2` (with official-signer verification) | 18 | 0 | 0 | 2 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

## Full Corpus (`104` Spyware + `36` Normal APKs)

Across all 140 manifest rows (`138` unpacked cleanly in the isolated VPC; `2` corrupt `develop` spyware archives returned `could_not_check`):

| Strategy | Spyware Detected (`104`) | Normal False Alarms (`36`) | Could Not Check | Precision | Recall | F1 | Specificity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lure filename regex only | 3 | 1 | 2 | 0.7500 | 0.0288 | 0.0555 | 0.9722 |
| SMS permission only | 88 | 3 | 2 | 0.9670 | 0.8462 | 0.9026 | 0.9167 |
| Permission count (`>= 12`) | 97 | 19 | 2 | 0.8362 | 0.9327 | 0.8818 | 0.4722 |
| Shagun minus `ACCESSIBILITY_SERVICE` | 89 | 1 | 2 | 0.9889 | 0.8558 | 0.9175 | 0.9722 |
| Shagun minus official-signer verification | 99 | 1 | 2 | 0.9900 | 0.9519 | 0.9706 | 0.9722 |
| Shagun Check `2026.12-2` (shipped) | 101 | 1 | 2 | 0.9902 | 0.9712 | 0.9806 | 0.9722 |

## Reproducible Verification & Stated Limits

1. **Why naive baselines fail:** Relying on permission count flags `19/36` normal F-Droid utilities (specificity `0.4722`), while relying on SMS permissions alone flags `org.fossify.messages` and misses accessibility-only spyware (`14/18` test recall). Combining SMS, accessibility/overlay signals, embedded APKs, bot tokens, and verified official signing certificates reaches `0` test false alarms and catches official-app impersonators.
2. **Limits:** Spyware in `sample_split.csv` comes largely from `SpyNote` and `SpyMax` samples on MalwareBazaar; near-duplicates may still exist within certificate clusters, and this corpus does not measure live WhatsApp wedding-invite prevalence across India.
3. **Offline reproducibility:** Run `python eval/benchmark_baselines.py` (uses frozen [results.csv](../results.csv) and deterministic 8-case calibration without AWS credentials) or `python eval/score.py results.csv`.
