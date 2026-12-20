# Godi: no newborn left cold tonight

[![CI](https://github.com/abhi-0404/godi/actions/workflows/ci.yml/badge.svg)](https://github.com/abhi-0404/godi/actions/workflows/ci.yml)

[Demo video (VIDEO_LINK_TBD)](VIDEO_LINK_TBD) | [Live app](https://main.d4jg9ttpdlup1.amplifyapp.com) | [Try it in 60 seconds](#try-it-in-60-seconds)

![Godi ASHA screen: tonight's list](docs/img/asha-tonight.jpg)

Live on 20 Dec 2026: tonight 9C forecast, 75% chance of a cold night, 2 of 3 weather models agree (ICON, GFS, ECMWF). Babies and names are fictional demo data.

On the coldest nights of the year, Godi tells every ASHA worker which newborn in her village to check first, and coaches the mother in Hindi before the baby gets cold.

Built solo by Abhishek Kumar for WeMakeDevs x AWS Winter Hacks 2026 (17-20 Dec 2026). "Godi" (गोदी) is the mother's lap: skin-to-skin warmth is a small baby's cheapest protection against cold.

All mothers, babies, ASHAs and the village in the demo are fictional. Godi is not a medical device (see [Limitations](#limitations-and-not-a-medical-device)).

## How Godi maps to the judging criteria

| Criterion | Where to see it |
|---|---|
| Idea and impact | Who it is for and why this season: [The problem](#the-problem) (sourced numbers) and [How it works](#how-it-works). Cost to serve and district view: [docs/evidence.md](docs/evidence.md) |
| Built on AWS | [Built on AWS](#built-on-aws) (service table and diagram), [docs/architecture.md](docs/architecture.md), and the SAM template [src/backend/template.yaml](src/backend/template.yaml). The video shows the live console |
| Design and usability | [Try it in 60 seconds](#try-it-in-60-seconds): mother, ASHA, replay and district screens on the live app, with a three-tap path and Hindi voice |
| Execution | [Evidence and safety](#evidence-and-safety) (86 of 86 triage scenarios, 511 backend tests), [Tests](#tests), the CI badge above, and the test and fix history in [docs/AUDIT_LOG.md](docs/AUDIT_LOG.md) |
| Demo video | [demo/video-script.md](demo/video-script.md) (script and shot list) and the video link at the top |

## Build status

| Status | Item |
|---|---|
| **Works live** | Nightly 18:00 IST sweep (EventBridge Scheduler, Lambda, Open-Meteo forecast) |
| **Works live** | Mother check-in and rules-engine triage (GREEN, YELLOW, RED) |
| **Works live** | Step Functions RED escalation with a Telegram alert to the ASHA, then the ANM on timeout |
| **Works live** | Polly Hindi audio for the questions and the coaching |
| **Works live** | District dashboard (coverage, red alerts, acknowledgement times, estimated cost to serve) |
| **Works live** | Replay of the January 2024 cold wave with real historical weather |
| **Built, not verified on the live stack** | Amazon Transcribe (hi-IN) voice answers. The parser is tested offline; the three-tap path is the verified route |
| **Blocked** | Amazon Bedrock (Nova 2 Lite) coaching: AWS account access is pending and a support case is open. The template Hindi coach is used meanwhile, and the response says so in `coaching_source` |
| **Not built / out of scope** | WhatsApp or voice-call delivery (Telegram is the demo channel) |
| **Not built / out of scope** | Clinician-validated thresholds: no paediatrician has reviewed the rules, and risk-score weights are hand-set |
| **Not built / out of scope** | Testing with real users or real dialect speech; reaching mothers without a smartphone; an escalation level above the ANM; the live Bedrock safety run (see [Limitations](#limitations-and-not-a-medical-device)) |

## The problem

In India, 46% of newborn deaths happen at home (DLHS-4), and cold is a quiet contributor. Three numbers from our sources ([research/findings.md](research/findings.md), [docs/idea.md](docs/idea.md)):

- **19% of newborns were found cold at home in winter, against 3% in summer** (Haryana, Lunze 2013 review).
- **Mortality rose 80% for every 1C drop in body temperature** (Nepal cohort, same review).
- **India has 3.02 million preterm births a year, the most of any country** (Lancet 2023).

The moment: Sunita, 22, near Bahraich. Her daughter is 9 days old and weighs 1.8 kg. Tonight touches 4C, the baby's feet are cold and she is feeding badly, and Sunita thinks she is just sleepy. Her ASHA, Meena, has 25 newborns and the next scheduled visit is five days away. (Both are fictional.)

Why the system misses this today:

1. HBNC home visits follow a fixed calendar, not the weather.
2. Voice-message programmes are one-way: they never hear that the baby's feet are cold.
3. Devices such as a Rs 2,499 bracelet do not scale to millions of babies.
4. Nothing joins the cold-wave forecast to the individual baby. We found no product that does (a search-based finding, not proof).

We do not claim a count of babies who die of cold: no reliable number exists, because hypothermia is recorded as a contributor, not a cause of death.

## How it works

1. **6 PM sweep.** A scheduled job reads the night's forecast and scores every baby in the village by age, birth weight, preterm birth, house type and tonight's cold.
2. **Tonight's list for the ASHA.** She sees newborns ranked by risk, on a map, instead of 25 equal names.
3. **Three questions for the mother, in Hindi.** She hears them (Polly voice) and answers by tap or by speaking: are the baby's feet warm or cold, is the baby feeding well, is the baby very sleepy.
4. **A plain rules engine decides the colour.** GREEN, YELLOW or RED, from IMNCI danger signs. The AI never decides. A missing answer is YELLOW, never GREEN. The mother then hears short Hindi coaching (skin-to-skin, cap, socks, close the gap, call 108 if RED).
5. **RED goes to a human.** A Step Functions workflow alerts the ASHA on Telegram and waits for her acknowledgement. If she does not respond in time, it alerts the ANM. When the ASHA taps "visited, warm", the card turns green.

Extras: "Replay last winter" re-runs the January 2024 cold wave over the demo village with real historical weather, and a district dashboard shows coverage, red alerts, acknowledgement times and an estimated cost to serve.

## Built on AWS

Region ap-south-1. One SAM template ([src/backend/template.yaml](src/backend/template.yaml)) defines the backend. Amplify Hosting serves the frontend.

| AWS service | What it does in Godi |
|---|---|
| **EventBridge Scheduler** | Fires the 18:00 IST cold-night sweep every day (`ScheduleV2`, Asia/Kolkata) |
| **Lambda** (Python 3.12, arm64) | Four functions: HTTP API router, evening sweep, notify-ASHA, notify-ANM. Holds the risk score, the IMNCI rules engine and the Hindi voice parser |
| **API Gateway** (HTTP API) | The JSON API behind the mother app, the ASHA dashboard, replay and district views |
| **DynamoDB** | Single table (pay per request): babies, nightly risk rows, check-ins, alerts, workers |
| **Step Functions** (Standard) | RED escalation with `waitForTaskToken`: notify ASHA, wait for acknowledgement, on timeout or failure notify ANM |
| **Amazon Bedrock** (Nova 2 Lite) | Writes the personal Hindi coaching text inside our own safety check. See the note below |
| **Amazon Polly** (Kajal, Hindi) | The voice the mother hears for the questions and the coaching |
| **Amazon Transcribe** (hi-IN) | Turns the mother's spoken answer into text, which the rules parser reads (async start and poll) |
| **S3** | Audio files (Polly output, recordings), presigned URLs, 7-day expiry, public access blocked |
| **Amplify Hosting** | Hosts the React app (mother, ASHA, replay, district views) |

Outside AWS: Open-Meteo (forecast, ensemble and archive, no key), OpenStreetMap with Leaflet, and the Telegram Bot API for alerts. Lambda logs go to CloudWatch Logs in JSON format.

**Bedrock, plainly.** Coaching uses Amazon Bedrock (Nova 2 Lite) when it is available. On our new AWS account, Bedrock calls are currently blocked by AWS ("Operation not allowed", across models and regions, even with admin credentials), so the live demo falls back to a safe fixed Hindi template coach. The response says which one was used (`coaching_source`: `bedrock` or `template`). The status colour never depends on Bedrock, and any Bedrock text that fails the guardrail is replaced by the same template. The live Bedrock safety run (`evals.coaching_safety_eval --live`) has not been run.

```mermaid
flowchart LR
  subgraph Sense
    EB["EventBridge Scheduler<br/>18:00 IST"] --> SW["Lambda: sweep"]
    OM["Open-Meteo forecast"] --> SW
    SW --> DDB[("DynamoDB")]
  end
  subgraph Coach
    UI["Amplify: mother app"] --> APIGW["API Gateway"]
    APIGW --> API["Lambda: API router<br/>IMNCI rules engine"]
    API --> DDB
    API --> POLLY["Polly (Hindi)"]
    API --> TRANS["Transcribe (hi-IN)"]
    API -.-> BR["Bedrock Nova 2 Lite<br/>(template fallback)"]
    POLLY --> S3[("S3 audio")]
    TRANS --> S3
  end
  subgraph Act
    API -- "RED" --> SFN["Step Functions<br/>escalation"]
    SFN --> NA["Lambda: notify ASHA<br/>(wait for ack)"]
    NA -- "no ack in time" --> NM["Lambda: notify ANM"]
    NA --> TG["Telegram alert"]
    NM --> TG
    ASHA["Amplify: ASHA dashboard"] --> APIGW
    ASHA -- "visited, warm" --> API
  end
```

More detail: [docs/architecture.md](docs/architecture.md) (data model, API contract, decision rules, risk score).

## Try it in 60 seconds

Open https://main.d4jg9ttpdlup1.amplifyapp.com. If a "MOCK" badge shows in the header, the app is on its offline mock instead of the AWS API.

1. **Mother (`/mother/B01`).** Tap the speaker button to hear the Hindi question (Polly). Choose "feet cold" and "not feeding", then send the check-in. You get a RED result with Hindi coaching, a 108 button, and "calling your ASHA".
2. **ASHA (`/asha`).** See tonight's ranked list and map of 25 fictional babies. Press the 6 PM check button to run the sweep. The RED baby appears with an alert. Tap "Visited, warm" and the card turns green.
3. **Replay (`/replay`).** Run the January 2024 cold-wave replay and press play to watch cards turn red night by night.
4. **District (`/district`).** The health-officer view: coverage of high-risk babies, red alerts, acknowledgement times, 7-night history, and the estimated cost to serve.

The Telegram alert and the Step Functions run go to the author's own phone and AWS account, so they are shown in the demo video rather than reproducible from the public page.

## Evidence and safety

Full write-up: [docs/evidence.md](docs/evidence.md). Every number comes from a script in `src/backend/evals/`, and the datasets are small, hand-written and ours. This is not clinical validation.

| What was tested | Result |
|---|---|
| Triage rules vs IMNCI danger signs | **86 of 86** hand-written scenarios pass. **0 unsafe GREEN, 0 missed RED.** An exhaustive sweep of **7,776** answer combinations also gives 0 violations |
| Cold-night forecast backtest (5 cold-belt locations, 2 winters, 640 nights) | Night-minimum error 0.8C (2024-25) and 1.4C (2023-24, forecast ran about 1.3C too warm in the January 2024 cold wave). Alert at forecast 12C or below (2C margin) caught **99% and 96%** of cold nights, at the cost of more flagged nights. The margin was tuned on the same two winters |
| Hindi voice answer parser, 125 labelled replies | 80.8% fully right before fixes, 96.8% after. These replies designed the fixes, so that is the optimistic number |
| Voice parser, **held-out** (20 new replies) | **75.0%** fully right, **7 of 11** danger signs caught, 3 missed RED, **0 unsafe GREEN**. After a second round of fixes 95.0% and 10 of 11, but that set is then used up |
| Coaching text guardrail | 30 of 30 adversarial outputs caught after strengthening (used to design it). **Held-out: 4 of 12** caught at first, then extended. It is a safety net, not a proof |
| Backend tests | **511** pytest tests green (see [Tests](#tests)) |

Safe-failure design: the AI never sets the status; a missed or unclear answer becomes YELLOW, never GREEN; text that fails the guardrail is replaced by a fixed Hindi template; every RED goes to a human.

## Trust layer: every answer shows how sure it is

A language model never decides a baby's colour: fixed IMNCI rules do. On top of that, every result explains itself and says how sure it is.

| What you see | Where | What it means |
|---|---|---|
| Decision confidence | Every check-in result ("Why this result" panel) | Which rules fired, which answers were heard by voice and how confidently, and whether anything needs confirming |
| Voice confidence | Every voice answer | Fields heard with low confidence are asked again instead of guessed. Fields heard with confidence 0.9 or more were right 101 of 102 times |
| Forecast confidence | ASHA banner | Chance of a cold night from 122 forecasts across 3 weather models, and how many models agree |
| "Why this baby first" | ASHA list | The factors (age, weight, last check-in, cold) that put each baby at the top |
| Coaching safety check | Every YELLOW or RED card | The coaching words pass a safety check before a mother hears them; if anything fails, a fixed Hindi template is used |
| Trust page (`/quality`) | [Live](https://main.d4jg9ttpdlup1.amplifyapp.com/quality) | 8 re-runnable evaluations, all passing, with sample sizes and targets, served live from the API |

The whole app has an English and Hindi toggle (English by default, Hindi for Hindi browsers). Details: [docs/TRUST_CONTRACT.md](docs/TRUST_CONTRACT.md) and [docs/SAFETY.md](docs/SAFETY.md).

## Run locally

Needs Python with [uv](https://docs.astral.sh/uv/) and Node with pnpm.

```
# Backend tests
cd src/backend
uv sync
uv run pytest

# Frontend (leave VITE_API_URL empty for the built-in offline mock mode)
cd src/frontend
pnpm install
pnpm dev
```

Reproduce the evidence numbers from `src/backend`: `uv run --offline python -m evals.triage_conformance`, `evals.voice_parser_eval` (add `--holdout`), `evals.forecast_backtest`, `evals.coaching_safety_eval`.

### Tests

`cd src/backend; uv run pytest` runs the 511 backend tests, including `tests/test_evals_offline.py` (fast guards for the evidence suite). The frontend mock logic is checked with `pnpm check:mock` (`src/frontend/scripts/check-mock.mjs`). For local dev, leave `VITE_API_URL` empty (mock mode): the deployed API only accepts the Amplify origin.

## Deploy

Backend (AWS SAM, region ap-south-1):

```
cd src/backend
sam build
sam deploy --guided --region ap-south-1
```

Parameters: `TelegramBotToken` (from @BotFather, optional), `AdminKey` (any random string), `EscalationTimeoutSeconds` (default 120), `FrontendOrigin` (your Amplify URL). Then seed the 25 fictional babies with `POST /admin/seed` and the `x-admin-key` header, and `POST /admin/backfill` for a 7-night history. Re-seed before a recording, because baby ages drift.

Frontend: build with `VITE_API_URL=<ApiUrl output> pnpm build` in `src/frontend`, then deploy `dist` to Amplify Hosting (we used a manual zip deployment; build the zip with forward-slash paths) and add the SPA rewrite rule so `/asha`, `/replay` and `/district` resolve to `index.html`.

Keep secrets (bot token, admin key, AWS keys) in a gitignored `.env` or your local AWS profile, never in the repo.

## AI tools used

Claude Code (Anthropic), used as a coding assistant. At run time, Amazon Bedrock (Nova 2 Lite) is the only model Godi calls, and only to phrase Hindi coaching; it is currently blocked on our account (see above). Decisions about the product, the safety rules and what to claim were made by the author.

## Engineering docs

- [docs/PRFAQ.md](docs/PRFAQ.md): Working Backwards press release, with 6 external and 6 internal FAQs.
- [docs/COE.md](docs/COE.md): two Correction of Error write-ups (Bedrock "Operation not allowed", Amplify 404 from backslash zip paths).
- [docs/RUNBOOK.md](docs/RUNBOOK.md): runbooks (seed, deploy, rollback, key rotation) and playbooks for the alarms, Telegram, Bedrock and a stuck Step Functions run.
- [docs/ORR.md](docs/ORR.md): operational readiness checklist with honest yes, partial and no answers, plus the 8 Responsible AI dimensions.
- [docs/ADR.md](docs/ADR.md): five architecture decision records (rules decide, Step Functions escalation, single-table DynamoDB, Telegram, the 12C threshold).
- [docs/WELL_ARCHITECTED.md](docs/WELL_ARCHITECTED.md): review against the six pillars plus the Serverless and Generative AI lenses, with ranked fixes.
- [docs/AMAZON_BAR.md](docs/AMAZON_BAR.md): what an Amazon or AWS reviewer looks for, and where Godi stands against it.
- [SECURITY.md](SECURITY.md): how to report a vulnerability, scope, and the fictional-data note.

## Limitations and not a medical device

- **Not a medical device.** Godi does not diagnose. It follows published IMNCI danger signs, says "no danger sign found" rather than "your baby is fine", always points to the ASHA and 108, and hands every RED to a human. The screen says it is not a doctor's advice. A real pilot would need a regulatory review first.
- **Fictional data only.** No real mother, ASHA or speech was used. Nothing was tested on real users. No paediatrician has reviewed the rules, and the risk-score weights are hand-set, not fitted to outcomes.
- **Bedrock is blocked on our account.** The live demo uses the template coach (see above).
- **Voice input is the weakest part.** Dialect speech and Transcribe word error rate on real Bahraich speech are unmeasured, and the held-out parser results above show new phrasings still get missed. The three-tap path is always available.
- **Forecast limits.** The forecast ran too warm in the cold winter, and the 12C alert flags many nights, so the nightly check-in and the risk score do the real selecting.
- **Reach.** A mother without a smartphone is not reached by today's demo. Telegram is the demo alert channel; production would need WhatsApp or voice calls (SMS is blocked by India's DLT registration). The cost to serve (about Rs 22 per mother per winter) is an estimate from list prices.
- **Housekeeping.** The deployed API accepts browser calls only from the Amplify site, and escalation in the demo ends at a Telegram message to the ANM, with no level above her.

Next steps: clinician review, an NGO or district pilot, real dialect speech to measure Transcribe, WhatsApp or voice-call delivery, Bedrock enabled on the account, and the same loop for heat waves.
