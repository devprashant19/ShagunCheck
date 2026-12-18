# Testing & Verification

## 1. Automated Local Checks
Run the full Python unit suite (37 `moto`/unit tests + 1 skipped local-APK check), build the React PWA (`< 300 KB` initial budget), and synthesize the CDK template:

```powershell
.venv\Scripts\python.exe -m pytest -q tests
npm --prefix web run build
cd infra; npx --yes aws-cdk synth -q; cd ..
```

Observed results after the latest commit:
- `pytest -q tests`: `37 passed, 1 skipped in 14.31s` (`test_extract_real_benign_apk` skipped unless `BENIGN_APK` is set; `test_extract_computes_dex_and_repack_fingerprints` skips when `samples/benign/a2dp.Vol_169.apk` is absent).
- `cdk synth -q`: exit code `0` (`Shagun-dev`).
- `npm --prefix web run build`: exit code `0` (`index.html` + initial JS/CSS + hero WebP `< 300 KB`).

## 2. Static Evaluation Script (`eval/score.py`)
Scored against 104 MalwareBazaar spyware hashes (`eval/manifest/sample_split.csv`, clustered in `regroup.csv`) and 36 F-Droid open-source apps (`eval/manifest/normal_split.csv`):

```powershell
.venv\Scripts\python.exe eval/score.py results.csv
```

Latest recorded output in [docs/results.md](docs/results.md):
- `spyware: detected 16/18; caution 2; could not check 0`
- `normal: false alarms 0/17; caution 2; could not check 0`

## 3. Headless UI Verification
Checks `360x640`, `412x915`, and `768x1024` across `light` and `dark` (`prefers-color-scheme`) for tap targets `>= 44 px`, zero horizontal overflow, Hindi Devanagari rendering, `< 300 KB` initial load weight, zero external requests, and `axe-core` accessibility:
- Observed on built `web/dist`: `30/30` cases passed (`12/12` P0 UI features visible).

## 4. What Requires Live AWS Credentials
- Deploying `Shagun-dev` to `ap-south-1` (`cdk deploy`), running `PracticeCanary` (`F48`), AppSync Events live delivery (`T4`), Kinesis -> Firehose -> Athena `ShagunSpreadCurve` (`T5`), live `verify_deployment.py` burst throttling, and Bedrock Vision/Haiku inference (pending `345243241455` AWS account verification).
