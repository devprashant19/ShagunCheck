# 10,000-Scenario Stress & Invariant Benchmark

Evaluated by [stress_10k.py](../eval/stress_10k.py) (`seed = 20261219`) with results stored in [stress10k.json](aws-evidence/stress10k.json).

| Metric | Measured Result |
| --- | --- |
| Total seeded scenarios (`rules.evaluate`, `scam_text`, `evaluate_url`, `explain_upi`, `explain`) | `10,000` |
| Invariant violations (`"safe"` text leak, outbound URL request, failed PII redaction, missing UPI payee) | `0` |
| Total wall-clock runtime | `0.4778 s` |
| Throughput | `20,929.4` evaluations/sec |
| Per-scenario latency (`p50` / `p95` / `p99`) | `16.5 us` / `340.9 us` / `379.6 us` |
| Verdict distribution (`danger_signs` / `caution` / `none_found`) | `5,471` / `1,027` / `1,002` (`2,500` UPI checks) |

## Reproducibility

```powershell
python eval/stress_10k.py
```
