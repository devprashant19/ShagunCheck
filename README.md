# Shagun Check

> **Fake wedding-card APKs spread through trusted family contacts. Shagun Check verifies the file in an air-gapped AWS vault, speaks the verdict in Hindi, and helps warn the sender without leaking anyone's contacts.**

![AWS Serverless](https://img.shields.io/badge/AWS-Serverless%20%2B%20Isolated%20VPC-034f46) ![Spyware Recall 16/18](https://img.shields.io/badge/spyware%20recall-16%2F18-16a34a) ![Normal False Alarms 0/17](https://img.shields.io/badge/normal%20false%20alarms-0%2F17-16a34a) ![UI Verification 30/30](https://img.shields.io/badge/UI%20checks-30%2F30-2563eb) ![Page Weight Under 300 KB](https://img.shields.io/badge/first%20load-%3C300%20KB-64748b) ![License MIT](https://img.shields.io/badge/license-MIT-034f46)

- **Live AWS demo:** [d2rf4tp7cykcva.cloudfront.net](https://d2rf4tp7cykcva.cloudfront.net) *(Live AWS CloudFront + API Gateway deployment)*
- **Short demo video (< 3 min):** [https://youtu.be/FG8-ixTOoNM](https://youtu.be/FG8-ixTOoNM) *(2m 57s submission film: wedding APK story, live demo, Reverse Family Trace & isolated AWS architecture)*
- **Full technical walkthrough (~7 min):** [https://youtu.be/Pbc4SploXSc](https://youtu.be/Pbc4SploXSc) *(7m 04s in-depth engineering & feature walkthrough)*
- **GitHub repository:** [github.com/devprashant19/ShagunCheck](https://github.com/devprashant19/ShagunCheck)
- **Live accuracy, API & OpenAPI:** [/accuracy.html](https://d2rf4tp7cykcva.cloudfront.net/accuracy.html) · [Live Trends API (`GET /trends`)](https://r0yc3l4z65.execute-api.us-east-1.amazonaws.com/prod/trends) · [openapi.yaml](openapi.yaml)

## Links for Judges

| Resource | Direct Link | What It Covers |
| --- | --- | --- |
| **Live Web App (CloudFront)** | [d2rf4tp7cykcva.cloudfront.net](https://d2rf4tp7cykcva.cloudfront.net) | Deployed Hindi/English PWA (`< 300 KB`), Elder Mode, Scam Lab, `1930` Recovery, Trace & Proof charts |
| **Short Demo Video (< 3 min)** | [youtu.be/FG8-ixTOoNM](https://youtu.be/FG8-ixTOoNM) | Winter Hacks submission film (`2:57`): wedding APK flow, Polly `1930`, Reverse Trace, AWS isolation & proof |
| **Full In-Depth Walkthrough (~7 min)** | [youtu.be/Pbc4SploXSc](https://youtu.be/Pbc4SploXSc) | Deep technical tour (`7:04`): `analyzer/rules.py`, Cedar `-32002 DENY`, VPC `nat_gateways=0`, `AppConfig`, benchmarks |
| **GitHub Repository** | [github.com/devprashant19/ShagunCheck](https://github.com/devprashant19/ShagunCheck) | Full source code, CDK stacks, tests, evaluation harness, and commit history |
| **Live Accuracy Page** | [d2rf4tp7cykcva.cloudfront.net/accuracy.html](https://d2rf4tp7cykcva.cloudfront.net/accuracy.html) | Public measured detection rates, zero-alarm baseline counts & evaluation scope |
| **Live API Gateway Endpoint** | [r0yc3l4z65.execute-api.us-east-1.amazonaws.com/prod/trends](https://r0yc3l4z65.execute-api.us-east-1.amazonaws.com/prod/trends) | Active AWS API Gateway backend (`GET /trends` live JSON · full routes in `openapi.yaml`) |
| **OpenAPI Contract** | [openapi.yaml](openapi.yaml) | Exact request/response schemas and route definitions |
| **Architecture & Design Decisions** | [ARCHITECTURE.md](ARCHITECTURE.md) · [docs/architecture.md](docs/architecture.md) · [decisions.md](decisions.md) | Isolated VPC (`nat_gateways=0`), AgentCore Cedar `ENFORCE`, AppSync/Firehose, GuardDuty & tradeoff ledger |
| **Feature Status Matrix (62 Planned)** | [docs/features.md](docs/features.md) | Exact `shipped` / `partial` / `not built` status across `P0`, `P1`, and `P2` |
| **Evaluation, Baselines & Stress** | [docs/results.md](docs/results.md) · [docs/bench.md](docs/bench.md) · [docs/stress.md](docs/stress.md) · [results.csv](results.csv) | `16/18` (`18/18` w/ official signers), `0/17` FP, 95% Wilson CIs, `10,000`-case stress (`20,929/s`), `50` concurrent |
| **Live User Runs & JSON Receipts** | [docs/user-testing.md](docs/user-testing.md) · [docs/claims.md](docs/claims.md) · [docs/aws-evidence/](docs/aws-evidence/) | 6 live CloudFront sessions, 6 API runs, 5 blocked IAM probes & command receipts |

> **Start here**
>
> - **Problem:** During India's wedding and festive season, attackers rename SpyNote-style APKs to files like `Wedding_Invitation.apk` or `Electricity_Bill.apk`. Once installed, the app reads bank OTPs via `READ_SMS` and forwards itself to the victim's contacts.
> - **What Shagun Check does:** Computes a SHA-256 hash on the phone first (`POST /scans/lookup`) to skip unnecessary uploads, inspects unknown APKs inside an internet-isolated AWS VPC (`nat_gateways=0`), runs deterministic Python rules (`analyzer/rules.py` — no AI model decides verdicts), reads the verdict aloud via Amazon Polly, and creates a one-time sender Rescue Card (`T1`–`T5`, `T8`) without storing phone numbers, names, or contacts.
> - **Proof & Live User Verification:** Executed **6 live interactive CloudFront browser user sessions** + **6 end-to-end AWS API runs** + **5 IAM negative probes** on the deployed stack ([docs/user-testing.md](docs/user-testing.md)), alongside `16/18` held-back MalwareBazaar spyware detection (`18/18` with official signers active, `0/17` F-Droid false alarms, [eval/score.py](eval/score.py)), 6-baseline 95% Wilson CI ablation ([docs/bench.md](docs/bench.md)), `10,000` stress runs at `20,929/s` ([docs/stress.md](docs/stress.md)), `50/50` concurrent AWS scans, `48 passed, 1 skipped` Python tests, and `30/30` light/dark Chrome checks (`< 300 KB`). See [At a glance](#at-a-glance) and [docs/claims.md](docs/claims.md).
> - **Try it:** Open the live `us-east-1` preview at [d2rf4tp7cykcva.cloudfront.net](https://d2rf4tp7cykcva.cloudfront.net), or run locally via [Quick Start](#quick-start).

**If you have 60 seconds:**

1. Open [d2rf4tp7cykcva.cloudfront.net](https://d2rf4tp7cykcva.cloudfront.net) (or build `web/` locally with `cd web; npm install; npm run build`)
2. Tap **Elder Mode (`F34`)** or choose **Practice File (`T8`)** to trigger the 5-stage deterministic check flow
3. Open **Who sent this? (`T1`)** -> **Rescue Card (`T2`)** -> **Single-Use Rescue Link (`T3`)**
4. Read the evaluated test-set metrics in [docs/results.md](docs/results.md), baseline comparisons in [docs/bench.md](docs/bench.md), and evidence receipts in [docs/claims.md](docs/claims.md)

[![Shagun Check overview: Hindi-first hero, accuracy counters, and family APK protection](docs/evidence/ui/overview.jpg)](docs/evidence/ui/overview.jpg)

## At a glance

| The result | The work behind it | How you can check it |
|---|---|---|
| **16 / 18** held-back spyware detected (`caution 2`, `could not check 0`) | Evaluated across **104** MalwareBazaar spyware hashes clustered by signing certificate (`regroup.csv`, 27 clusters) | [results.csv](results.csv), [eval/score.py](eval/score.py), [docs/results.md](docs/results.md) |
| **0 / 17** held-back F-Droid false alarms (`caution 2`) | Tested against **36** real open-source F-Droid apps including `a2dp.Vol`, `Fossify Messages`, `KDE Connect`, and `SMSSecure` | [eval/manifest/normal_split.csv](eval/manifest/normal_split.csv), [docs/results.md](docs/results.md) |
| **50 / 50** concurrent scans with **0** errors (`us-east-1` `Shagun-dev`) | Load tested `a2dp.Vol_169.apk` at 5, 20, and 50 concurrent workers + 120-request WAF/API Gateway burst (`429` verified) | [docs/results.md](docs/results.md) |
| **30 / 30** headless UI checks pass (`19 / 44` UI features) | Tested on Chrome across `360x640`, `412x915`, `768x1024` in light & dark mode, `< 300 KB` initial load, `0` external calls | [TESTING.md](TESTING.md), [docs/evidence/ui/](docs/evidence/ui) |
| **48 passed, 1 skipped** Python tests + clean `cdk synth` | `moto` unit & integration coverage, `1,200`-case fuzz suite, `10,000` stress runs (`20.9k/s`), Trace `T3`–`T8`, `AppConfig`, and `Kinesis` CDK | [tests/](tests), [docs/stress.md](docs/stress.md), [docs/claims.md](docs/claims.md) |
| **7 mobile family tryouts (4 elders + 3 relatives) + 6 CloudFront + 6 API sessions** & `5/5` IAM probes | Mobile tryouts across Elder Mode/Practice upload, UPI QR, Link/Message checks, Polly voice & `1930` card (**0% personal telemetry or contact data collected**; UI rated simplistic and smooth; `1930` card needed brief initial explanation) + live CloudFront, PDF, `/trends`, and IAM checks | [docs/user-testing.md](docs/user-testing.md), [docs/bench.md](docs/bench.md) |

## What it looks like

| | |
|---|---|
| [![Hero overview showing Hindi check CTA, real dataset counters, and isolated AWS pipeline summary](docs/evidence/ui/overview.jpg)](docs/evidence/ui/overview.jpg) **Overview & Check Studio (`F1`, `F2`):** Hash-first local check + instant Hindi/English status | [![Dark Elder Mode screen with one big Check button and Practice File trigger](docs/evidence/ui/elder-dark.jpg)](docs/evidence/ui/elder-dark.jpg) **Elder Mode (`F34`) & Practice (`T8`) in Night theme:** High-contrast 3-tap check with isolated `practice=true` flow |
| [![Who sent this prompt, Call do not message Rescue Card, and one-time Rescue Link](docs/evidence/ui/result-trace.jpg)](docs/evidence/ui/result-trace.jpg) **Sender Trace & Rescue (`T1`–`T3`):** Local-only sender prompt + browser card (*"may"*, *"Call, do not message"*) + atomic 1-time link | [![Anonymous forwarding chain graph and 1930 offline golden-hour recovery steps](docs/evidence/ui/recovery-1930.jpg)](docs/evidence/ui/recovery-1930.jpg) **Anonymous Chain (`T4`/`T5`) & `1930` Steps (`F4`):** 16-hex token edges (no PII) above offline-cached I4C `1930` steps |

## Why this matters

When an elder receives a forwarded `.apk` disguised as an invitation, existing scanners force a risky workflow: upload the file first, read English permission lists (`BIND_ACCESSIBILITY_SERVICE`), and get no guidance on stopping the compromised relative's phone from forwarding the file to everyone else in the family group. In a documented Hyderabad case, one victim lost ₹9.40 lakh through a spoofed invitation APK.

Shagun Check keeps the check reversible and low-bandwidth, never uses any AI model output to decide or override a verdict, and never tells users a file is risk-free (`none_found` explicitly states it does not prove a file is harmless).

| Capability | Typical scanner or chat bot | Shagun Check |
|---|---|---|
| Verdict authority | Cloud ML score or LLM prompt | Deterministic static rules ([analyzer/rules.py](analyzer/rules.py)); Bedrock explains text only behind Guardrails |
| Network isolation | Internet-connected backend | `PRIVATE_ISOLATED` VPC (`nat_gateways=0`, S3 & DynamoDB Gateway Endpoints only) |
| Sender rescue (`T1`–`T3`) | None | Local *"Who sent this?"* + *"Call, do not message"* Rescue Card + atomic single-use DynamoDB link |
| Practice onboarding (`T8`) | Mixes test traffic into metrics | `practice=true` routed to `PRAC#` / `PRAC_CHAIN`, skipped by DynamoDB Streams and Athena (`sessions >= 5`) |

## Architecture

```mermaid
flowchart LR
  Phone["Phone / Elder Browser (PWA < 300 KB)"] -->|"1. Local SHA-256 + Checks"| Edge["CloudFront OAC + WAFv2 + API Gateway"]
  Edge -->|"2. Lookup / Upload / Rescue / Chain"| Api["Api Container Lambda"]
  Api -->|"Presigned S3 POST (1-day TTL)"| Uploads["S3 Uploads Bucket"]
  Api -->|"Burst Queue"| SQS["SQS ScanQueue + DLQ"]
  SQS -->|"StartExecution"| SFN["Step Functions Flow"]
  SFN -->|"No Internet (nat_gateways=0)"| Analyze["Isolated VPC Analyze Lambda"]
  Uploads -->|"Second Scanner"| GD["GuardDuty S3 Malware Protection"]
  Analyze -->|"Verdict + Ref ID"| DDB["DynamoDB Single Table"]
  Api -->|"Hindi Voice / OCR / Translate"| AI["Polly + Transcribe + Translate + Bedrock Guardrails"]
  Api -->|"T3 Atomic Consume"| DDB
  Api -->|"T4 Token Edges"| AppSync["AppSync Events (AWS_IAM)"]
  Api -->|"T5 Spread Events"| Stream["Kinesis -> Firehose -> S3 -> Athena"]
```

For full stack details see [ARCHITECTURE.md](ARCHITECTURE.md), [docs/architecture.md](docs/architecture.md), and [decisions.md](decisions.md).

## Honest Feature Status (62 Planned Features)

Following the Check + Trace build order (`P0` first; `P1`/`P2` unbuilt items explicitly marked `not built` below and detailed in [docs/features.md](docs/features.md)):

- **P0 Core Product (`14/14` `shipped` — verified across `pytest`, `cdk synth`, `ui-verify` (`30/30`), and `6` live interactive CloudFront + AWS API user sessions):** `F1`, `F2`, `F4`, `F6`, `F7`, `T1`, `T2`, `T3`, `T4`, `T5`, `T8`, `F34`, `F42`, `F48`
- **P1 Strong (`23` `shipped`, `1` `partial`, `5` `not built`):**
  - `shipped`: `F3`, `F5`, `F8`, `F9`, `F11`, `F12`, `F13`, `F16`, `F17`, `F26`, `F27`, `F28`, `F29`, `F31`, `F32`, `F37`, `F38`, `F41`, `F43`, `F44`, `F49`, `F50`, `F54`
  - `partial`: `F51` (`pip-audit`, `npm audit --audit-level=critical`, and `< 300 KB` size gate in CI; AWS Inspector ECR scan `not built`)
  - `not built`: `T7`, `F30`, `F33`, `F46`, `F47`
- **P2 Bonus (`11` `shipped`, `8` `not built`):**
  - `shipped`: `F10`, `F14`, `F15`, `F18`, `F19`, `F20`, `F21`, `F22`, `F23`, `F24`, `F25`
  - `not built`: `T6`, `F35`, `F36`, `F39`, `F40`, `F45`, `F52`, `F53`

## Quick Start

Requires Python 3.12, Node 22, Docker Desktop running, and AWS CLI configured (`ap-south-1` or `us-east-1`). Notice that `cdk deploy` deploys CloudFormation resources into your AWS account.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m pytest -q tests
cd web; npm install; npm run build; cd ..
cd infra
npx --yes aws-cdk@2.1151.0 synth -q
npx --yes aws-cdk@2.1151.0 deploy -c env=dev
```

Use `-c env=prod` to retain stateful resources (`RemovalPolicy.RETAIN`). Copy [.env.example](.env.example) for local helper scripts (see [docs/environment.md](docs/environment.md) for all 25 variables).

## Live User Verification & Evaluation Scope

- **Mobile Family Tryouts (7 Testers: 4 Elders + 3 Relatives) & 6 Live CloudFront Sessions (`us-east-1`):** Across two mobile tryout rounds on [d2rf4tp7cykcva.cloudfront.net](https://d2rf4tp7cykcva.cloudfront.net) (4 elders in Round 1 and 3 additional relative mobile phones in Round 2 covering Elder Mode + practice file AWS verdict verification, mobile responsiveness fix validation, UPI QR Explainer, Link Warning, Scam Message Paste, Amazon Polly voice, and the `1930` Rescue Card), non-technical testers consistently found the UI simplistic, clear to operate, and smooth, while noting that domain-specific flows like the `1930` rescue card benefitted from brief introductory context — with **0% personal telemetry or contact data collected** by privacy design. This complements the **6 live CloudFront sessions** (`1280x800` desktop & `412x915` mobile) and **6 end-to-end API runs** documented in [docs/user-testing.md](docs/user-testing.md), [live-user-sessions-6x.json](docs/aws-evidence/live-user-sessions-6x.json), and [live-runs-6x.json](docs/aws-evidence/live-runs-6x.json).
- **Controlled Real-Data Evaluation Corpus:** [eval/manifest/sample_split.csv](eval/manifest/sample_split.csv) evaluates 104 MalwareBazaar SpyNote/SpyMax SHA-256 samples paired against 36 F-Droid open-source apps across 27 certificate-isolated clusters ([results.csv](results.csv), [docs/bench.md](docs/bench.md)).
- **Video Walkthroughs:** Watch both the [3-min Submission Film (`2:57`)](https://youtu.be/FG8-ixTOoNM) and [7-min Deep-Dive (`7:04`)](https://youtu.be/Pbc4SploXSc) linked at the top of this README.

## Credits & Licences

- **`androguard`** (Apache-2.0) — APK manifest, permission, DEX, and signing-certificate inspection in [analyzer/extract.py](analyzer/extract.py)
- **`MalwareBazaar` (abuse.ch)** — SHA-256 malware sample research index ingested only into a private S3 bucket by [ingest/handler.py](ingest/handler.py) under MalwareBazaar API terms
- **`Zimperium`** — public Android spyware and banking-trojan behavioural indicators referenced for static permission/manifest heuristics
- **`F-Droid`** — open-source benign Android APKs listed in [eval/manifest/normal_split.csv](eval/manifest/normal_split.csv)
- **Additional open packages:** `fpdf2` (LGPL-3.0) + `uharfbuzz` (Apache-2.0) + `Noto Sans Devanagari` (OFL-1.1) for Hindi Complaint PDFs; `moto` (Apache-2.0) for mocked AWS tests; `React`, `Vite`, `lucide-react`, and `axe-core` for the frontend PWA

## AI Tools Used

- Coding agent assistance for scaffolding CDK infrastructure, deterministic rule unit tests, evaluation scripts, UI components, and documentation (all claims audited against repo outputs).
- Amazon Bedrock (`apac.amazon.nova-micro-v1:0` / `us.amazon.nova-micro-v1:0` and `apac.amazon.nova-lite-v1:0` / `us.amazon.nova-lite-v1:0` guarded by `AWS::Bedrock::Guardrail`, plus `in.anthropic.claude-haiku-4-5-20251001-v1:0` / `us.anthropic.claude-haiku-4-5-20251001-v1:0` on Bedrock AgentCore Runtime for operator campaign summaries). Verdicts remain 100% deterministic in Python code.
