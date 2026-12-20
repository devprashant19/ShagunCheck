# Testing & Verification

## 1. Automated Local Checks
Run the full Python test suite (`53 passed` with `BENIGN_APK` set, or `52 passed, 1 skipped` without local F-Droid APK), build the React PWA (`< 300 KB` initial budget), and synthesize the CDK template:

```powershell
$env:BENIGN_APK="samples/benign/a2dp.Vol_169.apk"
.\.venv\Scripts\python.exe -m pytest -q tests
cd web; npm run build; cd ..
.\.venv\Scripts\Activate.ps1; cd infra; npx --yes aws-cdk@2.1151.0 synth -q; cd ..
```

Observed results:
- `pytest -q tests` (`BENIGN_APK=samples/benign/a2dp.Vol_169.apk`): `56 passed` (unit + `1,200`-case property & malformed-APK fuzz suite + P1 checks + zip-tamper + `15` official publisher certs + `AppConfig`-sync & fallback tests).
- `cdk synth -q`: exit code `0` (`Shagun-dev`).
- `npm run build` (in `web/`): exit code `0` (`index-*.js` ~`280 KB`, total initial load `< 300 KB`).

## 2. Static Evaluation Scripts (`eval/score.py`)
1. **Blind Multi-Family & India Lure Holdout (`2026.12-4` frozen at `rules-v2026.12-4-blind-freeze`, `102` cert-disjoint APKs):**
```powershell
.\.venv\Scripts\python.exe eval/score.py results_v4.csv --family-csv eval/manifest/sample_v4_split.csv
```
Observed output:
- `spyware: detected 36/47 (76.6%, 95% Wilson CI [62.8%, 86.4%]); caution 9; could not check 0` (`16/16` Indian Banking & Challan lures)
- `normal: false alarms 0/55 (0.0%, 95% Wilson CI [0.0%, 6.5%]); caution 22; could not check 0`

2. **Frozen Baseline (`2026.12-2`, `35` cert-clustered held-out APKs across `104` SpyNote/SpyMax & `36` F-Droid apps):**
```powershell
.\.venv\Scripts\python.exe eval/score.py results.csv
```
Observed output:
- `spyware: detected 16/18 (88.9%, 95% Wilson CI [67.2%, 96.9%]); caution 2; could not check 0`
- `normal: false alarms 0/17 (0.0%, 95% Wilson CI [0.0%, 18.4%]); caution 2; could not check 0`

## 3. UI Layout & Accessibility Verification
Checks `360x640`, `412x915`, and `768x1024` across `light` and `dark` (`prefers-color-scheme`) for tap targets `>= 44 px`, zero horizontal overflow, Hindi Devanagari rendering, `< 300 KB` initial load weight, zero external requests, and `axe-core` accessibility:
- Observed on built `web/dist`: `30/30` cases passed (`19/44` UI features visible, `14/14` P0 shipped).

## 4. Live AWS Stack & Real User Validation (`Shagun-dev`, `us-east-1`)
- All Tier 1–3 services are deployed and verified live on `Shagun-dev` (`us-east-1`) within free AWS credits (`$25/mo` `ShagunCheck-Monthly` Budget alarm, Lambda reserved concurrency caps `Api:30/Analyze:25/Finish:15/AgentTools:10`, single active Kinesis stream): `AppConfig` rules delivery (`2026.12-4`), internet-isolated `PRIVATE_ISOLATED` VPC (`nat_gateways=0`), `GuardDuty` S3 Malware Protection, `PracticeCanary`, `AppSync Events`, `Kinesis -> Firehose -> Athena` (`ShagunSpreadCurve`), Bedrock `Nova` + Guardrails, `Claude Haiku 4.5` AgentCore Runtime + Cedar `ENFORCE`, `50/50` concurrent APK scans (`0` errors), measured `1.58s` p50 cache lookup ([lookup-latency.json](docs/aws-evidence/lookup-latency.json)), plus `7` real mobile family tryouts (`4` elders + `3` relatives, no personal data collected) and `6` live CloudFront user sessions ([docs/user-testing.md](docs/user-testing.md)). `ap-south-1` deployment remains parameterized in `infra/app.py` pending higher regional Lambda/Bedrock quotas.
