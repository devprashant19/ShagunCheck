# Shagun Check

> **Fake wedding-card APKs spread through trusted family contacts. Shagun Check verifies the file in an internet-isolated AWS VPC (`nat_gateways=0`), speaks the verdict in Hindi, and helps warn the sender without leaking anyone's contacts.**

![AWS Serverless](https://img.shields.io/badge/AWS-Serverless%20%2B%20Isolated%20VPC-034f46) ![Blind v4 102 APKs](https://img.shields.io/badge/blind%20v4-36%2F47%20(16%2F16%20India%20lures)-16a34a) ![Normal False Alarms 0/55](https://img.shields.io/badge/normal%20false%20alarms-0%2F55-16a34a) ![UI Verification 30/30](https://img.shields.io/badge/UI%20checks-30%2F30-2563eb) ![Page Weight Under 300 KB](https://img.shields.io/badge/first%20load-%3C300%20KB-64748b) ![License MIT](https://img.shields.io/badge/license-MIT-034f46)

- **Live AWS demo:** [d2rf4tp7cykcva.cloudfront.net](https://d2rf4tp7cykcva.cloudfront.net) *(Live AWS CloudFront + API Gateway deployment)*
- **Short demo video (< 3 min):** [https://youtu.be/E6-OOKeLAYg](https://youtu.be/E6-OOKeLAYg) *(2m 54s submission film: wedding APK story, live demo, Reverse Family Trace, real user tryouts & isolated AWS architecture)*
- **Full technical walkthrough (~7 min):** [https://youtu.be/5WxEE6crzn8](https://youtu.be/5WxEE6crzn8) *(7m 40s in-depth engineering, blind v4 eval & AWS architecture walkthrough)*
- **GitHub repository:** [github.com/devprashant19/ShagunCheck](https://github.com/devprashant19/ShagunCheck)
- **Live accuracy, API & OpenAPI:** [/accuracy.html](https://d2rf4tp7cykcva.cloudfront.net/accuracy.html) · [Live Trends API (`GET /trends`)](https://r0yc3l4z65.execute-api.us-east-1.amazonaws.com/prod/trends) · [openapi.yaml](openapi.yaml)

## Links for Judges

| Resource | Direct Link | What It Covers |
| --- | --- | --- |
| **Live Web App (CloudFront)** | [d2rf4tp7cykcva.cloudfront.net](https://d2rf4tp7cykcva.cloudfront.net) | Deployed Hindi/English PWA (`< 300 KB`), Elder Mode, Scam Lab, `1930` Recovery, Trace & Proof charts |
| **Short Demo Video (< 3 min)** | [youtu.be/E6-OOKeLAYg](https://youtu.be/E6-OOKeLAYg) | Winter Hacks submission film (`2:54`): wedding APK flow, Polly `1930`, Reverse Trace, real user tryouts, AWS isolation & `v4` proof |
| **Full In-Depth Walkthrough (~7 min)** | [youtu.be/5WxEE6crzn8](https://youtu.be/5WxEE6crzn8) | Deep technical tour (`7:40`): `analyzer/rules.py`, Cedar `-32002 DENY`, VPC `nat_gateways=0`, `AppConfig`, 242-APK eval |
| **GitHub Repository** | [github.com/devprashant19/ShagunCheck](https://github.com/devprashant19/ShagunCheck) | Full source code, CDK stacks, tests, evaluation harness, and commit history |
| **Live Accuracy Page** | [d2rf4tp7cykcva.cloudfront.net/accuracy.html](https://d2rf4tp7cykcva.cloudfront.net/accuracy.html) | Public measured detection rates, zero-alarm baseline counts & evaluation scope |
| **Live API Gateway Endpoint** | [r0yc3l4z65.execute-api.us-east-1.amazonaws.com/prod/trends](https://r0yc3l4z65.execute-api.us-east-1.amazonaws.com/prod/trends) | Active AWS API Gateway backend (`GET /trends` live JSON · full routes in `openapi.yaml`) |
| **OpenAPI Contract** | [openapi.yaml](openapi.yaml) | Exact request/response schemas and route definitions |
| **Architecture & Design Decisions** | [ARCHITECTURE.md](ARCHITECTURE.md) · [docs/architecture.md](docs/architecture.md) · [decisions.md](decisions.md) | Isolated VPC (`nat_gateways=0`), AgentCore Cedar `ENFORCE`, AppSync/Firehose, GuardDuty & tradeoff ledger |
| **Feature Status Matrix (62 Planned)** | [docs/features.md](docs/features.md) | Exact `shipped` / `partial` / `not built` status across `P0`, `P1`, and `P2` |
| **Evaluation, Baselines & Stress** | [docs/results.md](docs/results.md) · [docs/bench.md](docs/bench.md) · [docs/stress.md](docs/stress.md) · [results_v4.csv](results_v4.csv) · [results.csv](results.csv) | Blind `v4` (`102` APKs: `36/47`, **`16/16` India lures**, `0/55` FA) + `2026.12-2` baseline (`16/18`, `0/17`) + `50` concurrent |
| **Live User Runs & JSON Receipts** | [docs/user-testing.md](docs/user-testing.md) · [docs/claims.md](docs/claims.md) · [docs/aws-evidence/](docs/aws-evidence/) | `7` mobile family tryouts + `6` live CloudFront sessions, `6` API runs, `5` IAM probes & receipts |

> **Start here**
>
> - **Problem:** During India's wedding and festive season, attackers rename SpyNote-style APKs to files like `Wedding_Invitation.apk` or `Electricity_Bill.apk`. Once installed, the app reads bank OTPs via `READ_SMS` and forwards itself to the victim's contacts.
> - **What Shagun Check does:** Computes a SHA-256 hash on the phone first (`POST /scans/lookup`) to skip unnecessary uploads, inspects unknown APKs inside an internet-isolated AWS VPC (`nat_gateways=0`), runs deterministic Python rules (`analyzer/rules.py` — no AI model decides verdicts), reads the verdict aloud via Amazon Polly, and creates a one-time sender Rescue Card (`T1`–`T5`, `T8`) without storing phone numbers, names, or contacts.
> - **Proof, Limits & Region Disclosure:** Verified across **7 mobile family tryouts (`4` elders + `3` relatives — no personal data, contacts, or phone numbers collected)** + **6 live interactive CloudFront user sessions** + **6 end-to-end AWS API runs** + **5 IAM negative probes** ([docs/user-testing.md](docs/user-testing.md)). On our **strictly blind `test_v4` holdout (`rules-v2026.12-4-blind-freeze`, `102` cert-disjoint APKs)**, deterministic rules (`2026.12-4`) caught **`36/47`** multi-family spyware (`+9 caution`, **`16/16` Indian Banking & Challan lures**) with **`0/55`** false alarms on high-permission F-Droid controls (`95% Wilson CI [0.0%, 6.5%]`, `22/55 caution`), building on the original `2026.12-2` frozen baseline (**`16/18`** SpyNote/SpyMax, **`0/17`** F-Droid false alarms; `18/18` re-eval excluded). Verified publisher certificates now cover **`15` Indian civic, UPI, banking & messaging apps** (`analyzer/official_signers.py`). First-time uncached scans can take up to **2 minutes** (`21s` p50 at 5 users, `65s` at 20, `149s` p95 at 50), mitigated via browser SHA-256 lookup (`1.58s` p50 measured in [lookup-latency.json](docs/aws-evidence/lookup-latency.json)), the deterministic **Practice File (`T8`)**, and instant offline `1930` steps. Account stays within AWS credits (`$25/mo` `ShagunCheck-Monthly` budget alarm, Lambda reserved concurrency caps, and orphaned Kinesis stream cleanup applied via AWS CLI — see [cost-concurrency-guardrails.json](docs/aws-evidence/cost-concurrency-guardrails.json)). Live AWS runs in **`us-east-1`** because this account limits `ap-south-1` to `10` Lambda concurrency and `0` Bedrock Claude Haiku 4.5 quota (CDK templates remain `ap-south-1`-ready once Mumbai quotas rise). See [At a glance](#at-a-glance) and [docs/claims.md](docs/claims.md).
> - **Try it:** Open the live `us-east-1` preview at [d2rf4tp7cykcva.cloudfront.net](https://d2rf4tp7cykcva.cloudfront.net), or run locally via [Quick Start](#quick-start).

**If you have 60 seconds:**

1. Open [d2rf4tp7cykcva.cloudfront.net](https://d2rf4tp7cykcva.cloudfront.net) (or build `web/` locally with `cd web; npm install; npm run build`)
2. Tap **Practice File (`T8`)** first (deterministic, instant) or **Live Hash-Skip Demo** (`1.58s` p50 live DynamoDB hit); allow up to `2 minutes` for a first-time uncached `.apk` upload in the isolated VPC container
3. Open **Who sent this? (`T1`)** -> **Rescue Card (`T2`)** -> **Single-Use Rescue Link (`T3`)**
4. Read the evaluated test-set metrics in [docs/results.md](docs/results.md), baseline comparisons in [docs/bench.md](docs/bench.md), and evidence receipts in [docs/claims.md](docs/claims.md)

[![Shagun Check overview: Hindi-first hero, accuracy counters, and family APK protection](docs/evidence/ui/overview.jpg)](docs/evidence/ui/overview.jpg)

## At a glance

| The result | The work behind it | How you can check it |
|---|---|---|
| **36 / 47** blind multi-family spyware (**`16 / 16` India lures**, `9` caution) | Rules (`2026.12-4`) frozen & tagged before ingesting `test_v4` (`102` cert-disjoint APKs, `results_v4.csv`; plus `16/18` `2026.12-2` baseline) | [results_v4.csv](results_v4.csv), [eval/score.py](eval/score.py), [docs/bench.md](docs/bench.md) |
| **0 / 55** blind normal false alarms (**`95% CI [0.0%, 6.5%]`**, `22` caution) | Unseen high-permission `<= 8 MB` F-Droid controls + **`15` verified official Indian/messaging certs** (`SIGNER#` + `official_signers.py`) | [eval/manifest/normal_v4_split.csv](eval/manifest/normal_v4_split.csv), [docs/results.md](docs/results.md) |
| **50 / 50** concurrent scans with **0** errors (`us-east-1` preview) | Load tested `a2dp.Vol_169.apk`: `21.47s` p50 (`5` users), `65.22s` (`20`), `149.47s` p95 (`50`) — mitigated by SHA-256 hash-first cache + offline `1930` steps | [docs/results.md](docs/results.md) |
| **30 / 30** headless UI checks pass (`19 / 44` UI features) | Tested on Chrome across `360x640`, `412x915`, `768x1024` in light & dark mode, `< 300 KB` initial load, `0` external calls | [TESTING.md](TESTING.md), [docs/evidence/ui/](docs/evidence/ui) |
| **56 passed** (`BENIGN_APK` set; `55 passed, 1 skipped` w/o) + clean `cdk synth` | `moto` unit & integration coverage, `1,200`-case fuzz suite, `10,000` stress runs, `?parent=` Trace `T3`–`T8`, `AppConfig`-sync, & `AI_DEGRADE`/`mp4` checks | [tests/](tests), [docs/stress.md](docs/stress.md), [docs/claims.md](docs/claims.md) |
| **7 mobile family tryouts (4 elders + 3 relatives) + 6 live user sessions** & `5/5` IAM probes | Mobile tryouts across Elder Mode/Practice upload, UPI QR, Link/Message checks, Polly voice & `1930` card (**no personal data, contacts, or phone numbers collected**; anonymous session buckets only; UI rated simplistic and smooth; `1930` card needed brief initial explanation) + `6` live CloudFront flows, `6` API runs, PDF, `/trends`, IAM | [docs/user-testing.md](docs/user-testing.md), [docs/bench.md](docs/bench.md) |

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

- **P0 Core Product (`14/14` `shipped` — verified across `pytest`, `cdk synth`, `ui-verify` (`30/30`), `7` mobile family tryouts, and `6` live CloudFront + AWS API user sessions):** `F1`, `F2`, `F4`, `F6`, `F7`, `T1`, `T2`, `T3`, `T4`, `T5`, `T8`, `F34`, `F42`, `F48`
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

## Live User Verification, Region & Evaluation Limits

- **Live User Testing (`7` Mobile Family Tryouts + `6` Live CloudFront Sessions):** Tested live on mobile phones across **4 elders** (Round 1, Dec 19, 2026) and **3 additional relatives** (Round 2, Dec 19, 2026) exercising Elder Mode + direct practice APK verification on AWS, post-update responsive mobile UI, UPI QR Explainer, Link Warning, Scam Message Paste, Amazon Polly voice, and the `1930` Rescue Card — **no personal data collected** (zero names, contacts, or phone numbers stored; only anonymous aggregate trend/spread session buckets). Non-technical testers found the UI simplistic and smooth, while `1930` needed brief introductory explanation (since resolved with an in-app bilingual callout). Complements the **6 live CloudFront sessions** (`1280x800` desktop & `412x915` mobile) and **6 end-to-end API runs** documented in [docs/user-testing.md](docs/user-testing.md), [live-user-sessions-6x.json](docs/aws-evidence/live-user-sessions-6x.json), and [live-runs-6x.json](docs/aws-evidence/live-runs-6x.json).
- **Cost & Uptime Guardrails (Within Free Credits):** In CDK ([infra/app.py](infra/app.py)), API Gateway enforces rate throttling (`20 req/s`, burst `40`) alongside WAFv2 IP rules. Post-deploy operational guardrails applied via **AWS CLI** add a `$25 USD/month` `ShagunCheck-Monthly` AWS Budgets alarm (`Actual > 50%`, `Forecasted > 80%` email alerts; forecasted `$7.89`), Lambda Reserved Concurrency caps (`Api: 30`, `Analyze: 25`, `Finish: 15`, `AgentTools: 10`), and single active Kinesis stream (`3` orphaned rollback shards deleted) — verified in [cost-concurrency-guardrails.json](docs/aws-evidence/cost-concurrency-guardrails.json).
- **Blind `test_v4` (`2026.12-4`) & Baseline (`2026.12-2`) Scope:** Before ingesting `test_v4`, `RULES_VERSION = 2026.12-4` was frozen & tagged at `rules-v2026.12-4-blind-freeze`. Across `102` cert-disjoint held-out APKs (`5` of `110` staged APKs timed out at 60s client read; `3` cert overlaps excluded via [regroup_v4.csv](regroup_v4.csv)), rules detected **`36/47`** multi-family spyware (`76.6%, 95% Wilson CI [62.8%, 86.4%]`, **`16/16` India banking & challan lures**, `+9 caution`) and triggered **`0/55`** false alarms on high-permission F-Droid controls (`95% CI [0.0%, 6.5%]`, `22/55 caution`). Original baseline (`2026.12-2`, [results.csv](results.csv)) scored **`16/18`** spyware and **`0/17`** false alarms (`2/17 caution`), while `15` verified publisher certificates (`mParivahan`, `DigiLocker`, `mAadhaar`, `Fossify Messages`, `UMANG`, `IRCTC`, `Paytm`, `Paytm Business`, `Google Pay`, `HDFC PayZapp`, `WhatsApp`, `Telegram`, `Signal`, `Truecaller`, `Google Messages`) protect Indian civic/banking binaries without bundling closed-source APKs.
- **Scan Latency & Judge Demo Note:** First-time uncached APK checks through Step Functions can take up to **2 minutes** (`21.47s` p50 at `5` concurrent, `65.22s` p50 at `20`, `149.47s` p95 at `50`). For judging, use **Practice File (`T8`)** first (deterministic, instant) or **Live Hash-Skip Demo** (`1.58s` p50 live DynamoDB hit measured across 10 calls in [lookup-latency.json](docs/aws-evidence/lookup-latency.json); demo cache hash kept active on `2026.12-4`); airplane-mode `1930` steps render offline immediately.
- **Multi-Hop Trace & Deployed Region (`us-east-1`):** Clicking **Warn Family** appends an ephemeral `?parent=<16-hex>` token so relatives checking their copy record an anonymous edge (`POST /chain/edge`, returning `appsync_published` & `spread_queued` status) with zero personal data. Live `GET /prod/chain` and `GET /prod/spread` currently display `5` sequential multi-hop `?parent=` verification edges (`2026-12-20`, `sessions=5` clearing the anonymity gate; saved in [live-trace-chain.json](docs/aws-evidence/live-trace-chain.json)) alongside `practice=true` canary runs; organic WhatsApp group forwards await wider family adoption. Live AWS runs in `us-east-1` because this account limits `ap-south-1` to `10` Lambda concurrency and `0` Bedrock Claude Haiku 4.5 quota; `infra/app.py` configures Mumbai (`ap-south-1`) Bedrock prefixes conditionally once account limits are increased.
- **Video Walkthroughs:** Watch both the [3-min Submission Film (`2:54`)](https://youtu.be/E6-OOKeLAYg) and [7-min Deep-Dive (`7:40`)](https://youtu.be/5WxEE6crzn8) linked at the top of this README.

## Credits & Licences

- **`androguard`** (Apache-2.0) — APK manifest, permission, DEX, and signing-certificate inspection in [analyzer/extract.py](analyzer/extract.py)
- **`MalwareBazaar` (abuse.ch)** — SHA-256 malware sample research index ingested only into a private S3 bucket by [ingest/handler.py](ingest/handler.py) under MalwareBazaar API terms
- **`Zimperium`** — public Android spyware and banking-trojan behavioural indicators referenced for static permission/manifest heuristics
- **`F-Droid`** — open-source benign Android APKs listed in [eval/manifest/normal_split.csv](eval/manifest/normal_split.csv)
- **Additional open packages:** `fpdf2` (LGPL-3.0) + `uharfbuzz` (Apache-2.0) + `Noto Sans Devanagari` (OFL-1.1) for Hindi Complaint PDFs; `moto` (Apache-2.0) for mocked AWS tests; `React`, `Vite`, `lucide-react`, and `axe-core` for the frontend PWA

## AI Tools Used

- **Google Antigravity (coding agent):** Used across architecture design iteration, scaffolding AWS CDK infrastructure ([infra/app.py](infra/app.py)), generating deterministic rule/fuzz/stress tests (`tests/`, `eval/`), building React PWA UI components (`web/`), assembling documentation, and running verification + HyperFrames (`video/`) pipelines under human review and audit.
- **Nano Banana (Gemini image generation):** Generated the three editorial cyber-shield and scam-awareness illustrations displayed in the React UI and walkthrough videos.
- **OpenAI Whisper (`faster-whisper` `small.en`):** Used locally in the demo video pipeline for word-level voiceover alignment and caption timing.
- **Amazon Bedrock & AWS AI Services (runtime & operator tier):**
  - `Amazon Bedrock Nova Micro` & `Nova Lite` (`us.amazon.nova-micro-v1:0` / `apac.amazon.nova-micro-v1:0` and `us.amazon.nova-lite-v1:0` / `apac.amazon.nova-lite-v1:0`) behind `AWS::Bedrock::Guardrail` for family explanation rewording and screenshot text extraction.
  - `Anthropic Claude Haiku 4.5` (`us.anthropic.claude-haiku-4-5-20251001-v1:0` / `apac.anthropic.claude-haiku-4-5-20251001-v1:0`) via **Strands Agents SDK** on **Amazon Bedrock AgentCore Runtime** (governed by Cedar `PolicyEngine` in `ENFORCE` mode) for operator campaign drafts.
  - `Amazon Polly` (`Kajal` neural voice), `Amazon Transcribe`, and `Amazon Translate` for Hindi/regional accessibility. Verdicts remain 100% deterministic in Python code ([analyzer/rules.py](analyzer/rules.py)).
