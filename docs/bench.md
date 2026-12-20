# Comparative Baseline Benchmarks

This benchmark measures why Shagun Check's deterministic rule set (`rules_version = 2026.12-2`) outperforms simpler static heuristics without flagging legitimate F-Droid SMS and system apps. All evaluations are produced by [benchmark_baselines.py](../eval/benchmark_baselines.py), recorded in [bench-baselines.json](aws-evidence/bench-baselines.json), and cross-checked against the frozen test predictions in [results.csv](../results.csv).

## Held-Out Blind `test_v4` Split (`47` Multi-Family & India-Lure Spyware + `55` High-Permission Normal APKs, `2026.12-4`)

Rules (`RULES_VERSION = 2026.12-4`) were frozen and tagged at commit [`8fcabf6`](https://github.com/devprashant19/ShagunCheck/tree/rules-v2026.12-4-blind-freeze) (`rules-v2026.12-4-blind-freeze`) **before** any `test_v4` APK was ingested into S3. Out of `110` unseen APKs staged (`55` MalwareBazaar India banking/challan lures + multi-family trojans + `55` unseen high-permission `<= 8 MB` F-Droid controls), `105` finished within the 60s client read timeout and `3` shared a signing certificate with `develop` (`regroup_v4.csv`), yielding **`102` certificate-disjoint held-out APKs** (`results_v4.csv`, scored by `eval/score.py results_v4.csv --family-csv eval/manifest/sample_v4_split.csv`):

- **Overall spyware (`47` cert-disjoint):** **`36 / 47`** `danger_signs` (`76.6%`, `95% Wilson CI [62.8%, 86.4%]`) + `9` `caution` (`45 / 47 = 95.7%` flagged), `0` `could_not_check`.
- **Overall normal (`55` cert-disjoint high-permission F-Droid controls):** **`0 / 55`** false alarms (`0.0%`, `95% Wilson CI [0.0%, 6.5%]`), `22` `caution`, `0` `could_not_check`, **F1 = `0.8675`**.

| Family (`test_v4`) | Detected (`danger_signs`) | Caution | Total | Recall | 95% Wilson CI |
| --- | ---: | ---: | ---: | ---: | --- |
| `IndiaBankingLure` | 8 | 0 | 8 | 100.0% | `[67.6%, 100.0%]` |
| `IndiaChallanLure` | 8 | 0 | 8 | 100.0% | `[67.6%, 100.0%]` |
| `Coper` | 8 | 0 | 8 | 100.0% | `[67.6%, 100.0%]` |
| `Cerberus` | 7 | 0 | 8 | 87.5% | `[52.9%, 97.8%]` |
| `Ermac` | 2 | 0 | 2 | 100.0% | `[34.2%, 100.0%]` |
| `Crocodilus` | 1 | 0 | 1 | 100.0% | `[20.7%, 100.0%]` |
| `BTMobRat` | 1 | 1 | 2 | 50.0% | `[9.5%, 90.5%]` |
| `CoralCobra` | 1 | 1 | 2 | 50.0% | `[9.5%, 90.5%]` |
| `AhMyth` | 0 | 4 | 4 | 0.0% | `[0.0%, 49.0%]` |
| `AndroidMalware` | 0 | 2 | 3 | 0.0% | `[0.0%, 56.1%]` |
| `AndroRAT` | 0 | 1 | 1 | 0.0% | `[0.0%, 79.3%]` |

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

1. **Headline & Metric Honesty (`16 / 18` Detected, `0 / 17` False Alarms):** The official-signer rule, frozen predictions (`results.csv`), and certificate cluster file (`regroup.csv`) were committed together, so we cannot rigorously prove `18/18` on `shagun_2026_12_2` is purely held-back—quote **`16/18`** spyware detected (`+2` caution) and **`0/17`** normal false alarms (**`2/17` normal apps got `caution`**) as the conservative headline. Similarly, `10-seed` bootstrap F1 values on only `n=35` test rows carry wide confidence intervals (`[0.672, 0.969]`) and should not be read as high-precision generalization.
2. **Narrow Dataset Limits:** Spyware in `sample_split.csv` consists of MalwareBazaar `SpyNote` and `SpyMax` samples without wedding-invite filenames; normal apps in `normal_split.csv` are 36 open-source F-Droid apps with no closed-source mainstream or Indian banking apps. Near-duplicates may still exist within certificate clusters, and this corpus does not measure live WhatsApp wedding-invite prevalence across India.
3. **Why naive baselines fail:** Relying on permission count flags `19/36` normal F-Droid utilities (specificity `0.4722`), while relying on SMS permissions alone flags `org.fossify.messages` (`2/17` vs `0/17` for `danger_signs`). Combining SMS, accessibility/overlay signals, embedded APKs, bot tokens, and verified certificates keeps normal `danger_signs` at `0/17`.
4. **Offline reproducibility:** Run `python eval/benchmark_baselines.py` (uses frozen [results.csv](../results.csv) and deterministic 8-case calibration without AWS credentials) or `python eval/score.py results.csv`.
