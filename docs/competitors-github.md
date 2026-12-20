# Competitor scan: GitHub repos for WeMakeDevs Winter Hacks 2026

Scan date: 20 Dec 2026 (final day of the build window). Method: GitHub repository search pages and the GitHub search API, read through WebFetch (a summarizing model), then README fetches of the strongest repos. GitHub reported about 195 results for "winter hacks" + aws created on or after 17 Dec 2026, and 56 for "wemakedevs winter" created on or after 1 Dec. Only the first page of each was read, so this is a sample, not a census.

Confidence: README facts for the "verified" table are high (read from the repo page). The "seen in search only" list is low-medium (description and topics only, README not opened). Polish is my 1-5 judgment from README evidence (live URL, video, CI, tests, service depth, README hygiene), not a judge score.

## A. Verified by reading the README

| # | Repo | Idea (one line) | AWS services actually used (per README) | Demo video | Live URL | Polish |
|---|---|---|---|---|---|---|
| 1 | https://github.com/akshat333-debug/Raat-Rescue-Ops | Cold-night rescue ops for Delhi: spotters report homeless people, crews dispatched, morning report | Lambda, API Gateway, Bedrock via Strands Agents, Transcribe (hi-IN), Polly (Kajal), Location Service, Rekognition (face blur), Cognito, AppSync, SES, S3, EventBridge Scheduler, SAM, Amplify, CloudWatch dashboard, GitHub Actions OIDC deploy | https://youtu.be/8S9RHk5p8I8 (3:00, narrated, captioned) | https://main.dfj1qn8mebo0c.amplifyapp.com | 5 |
| 2 | https://github.com/ADITYASINGH1206/paala-pehredaar | Frost-night guard for potato and mustard farmers, Telegram bot plus web, Jan 2023 replay and "judge mode" | Step Functions (waitForTaskToken), EventBridge Scheduler, Lambda, Bedrock Nova Lite + Guardrail, Polly hi-IN, Transcribe (blocked by org policy, not demoed), DynamoDB, S3, Cedar, Cognito, Location, API Gateway, CloudWatch, X-Ray, Powertools, SAM, Amplify, Budgets | https://youtu.be/6VoAYXVVOAU (2:57) | https://main.dxcgs0xh6jl9c.amplifyapp.com (API in ap-southeast-2) | 5 |
| 3 | https://github.com/Shanu-Kumawat/cleartail | Predicts fog-driven flight delay cascades at Indian airports from live NOAA METAR | Step Functions Standard (2 waitForTaskToken gates, X-Ray), Bedrock (Gemma 3 27B), Verified Permissions (Cedar), Polly, S3, DynamoDB, API Gateway, Lambda (arm64), EventBridge, SNS, CloudWatch, Amplify, CDK (ap-southeast-2) | None in README yet | https://cleartail-iqbzlt.amplify.app | 4.5 (494 Python tests, CI, 7/7 live smoke; duplicated About block) |
| 4 | https://github.com/kanak2004140/andaaz-se | Spoken Hindi/Hinglish family recipes turned into structured recipes with real quantities, read aloud, translated | Amplify, Lambda Function URL, S3, Transcribe, Bedrock Nova Lite, Polly (Kajal), Translate (6 languages), DynamoDB, SAM, CloudWatch Logs | None in README | https://main.d38fyhrw2f0des.amplifyapp.com | 4 (live pipeline script, seeded demo data, Android build notes) |
| 5 | https://github.com/Rember-toko/fogmesh | Crowd-sensed fog and smog digital twin (Bengaluru, Delhi-Agra highway) | Amplify, API Gateway, Lambda, DynamoDB, SQS, EventBridge, Step Functions, Location Service, S3. "bedrock" topic is not explained in README | https://youtu.be/0TNC6o0jGkg | https://main.d1rfgvkfz9rlof.amplifyapp.com | 4 (benchmarks doc, video and link up top) |
| 6 | https://github.com/depuc8/garmahat | Cold-wave response network for Patna (WhatsApp, voice, dispatch) | Lambda, DynamoDB, Step Functions, SNS, SQS, End User Messaging Social (WhatsApp, blocked by Meta account), Transcribe, Polly, S3, AppSync, API Gateway, Cognito, Amplify, KMS, Secrets Manager, Location, EventBridge, CloudWatch, CDK. Bedrock built but not enabled | No video link (demo script doc only) | None listed | 4 (broadest AWS surface, but no video or URL and one blocked channel) |
| 7 | https://github.com/vikassharma270907-alt/kohrarelay | Rescue train connections broken by winter fog, bilingual family-relay feature | 12 services in ap-south-1: Amplify, API Gateway HTTP, AppSync Events (WebSocket), EventBridge Scheduler, Lambda, DynamoDB, Step Functions, Bedrock Nova via Strands, Polly, S3, SNS, CloudWatch. Cedar via cedarpy (in-app, not an AWS service) | None in README | None in README | 4 (52 tests, 30-case backtest in EVALUATION.md; placeholder left in AI disclosure) |
| 8 | https://github.com/navaneet-mathad/winter | Cold-wave rescue app, 79 Indian cities, 13 languages, AI triage | Bedrock Nova Lite via Strands, Rekognition, Transcribe, S3 presigned POST, DynamoDB (streams, GSI, TTL), Lambda, API Gateway, SAM, EventBridge Scheduler, SNS, Cognito, CloudWatch, X-Ray, Amplify | None in README | None in README | 3.5 (placeholder "Add your names here", contradictory limitations section) |
| 9 | https://github.com/OswaldShilo/secret-fred | Secret Santa with private wishlists, don't-pair rules, verifiable draw | CloudFront, EC2, API Gateway, Lambda, DynamoDB, Cognito, KMS, SES, SSM, S3 (artifacts), GitHub Actions OIDC | "Coming soon" | https://d1ac0c5tbxnpt.cloudfront.net | 3.5 (CI, lint, typecheck, link check; naming inconsistent Fredrick/Fred/Santa; Astro + Three.js) |
| 10 | https://github.com/prathamd69/ember | Winter relief logistics, atomic blanket claims, invariant available+reserved+delivered=donated | Planned: Amplify/S3, API Gateway, Lambda, DynamoDB + Streams, SNS, Step Functions, Bedrock (optional), SAM | None | None | 2.5 (README describes plan, no evidence of deploy) |

## B. Seen in search only (description and topics, README not opened)

| Repo | Idea | AWS signal | Notes |
|---|---|---|---|
| https://github.com/wakeupguruu/blanket-run | Route donated blankets and jackets to shelters | none visible | Crowded theme |
| https://github.com/deosofall/blanket-run | Real-time blanket coordination between collection points, shelters, volunteers | none visible | Duplicate name |
| https://github.com/ayushkumar9122006/blanket-run-winterhack | Blanket donations with safe claims and live updates | topics: aws, dynamodb, lambda, react, serverless, typescript | |
| https://github.com/manivelk036-boop/last-bundle-aws-winter-hacks-2026 | Reassign missed blanket pickups, verify each handoff once | not visible | |
| https://github.com/ayushi48/fog-mode | Late train endangers connection, suggests next option | "built on AWS" | Same concept as next two |
| https://github.com/101Vaibhav04/fog-mode | Early, explainable alerts for at-risk connections | not visible | |
| https://github.com/harshitasingh241106/fog-mode | "Winter Hacks submission" | not visible | |
| https://github.com/Rinitesh/station-split | Share cabs home after fog-delayed trains | topics: aws, lambda, cognito, dynamodb, serverless | |
| https://github.com/ARYAN10227/kohra | Hour-by-hour fog forecast for an expressway stretch, when a night bus can leave | topics: dynamodb, polly, lambda, sam | |
| https://github.com/SynthReaper/Kohra | Targeted fog warnings for NH-44 fleets, vision models plus Lambda | topics: aws-lambda, aws-sam, fastapi, react, threejs | 1 star |
| https://github.com/shawnmbindosh2006-ai/DRISHTI | Fog visibility monitoring and human-reviewed school bus dispatch | not visible | |
| https://github.com/PSriChandana/ClearSky | Suggest fog-clear playgrounds | not visible | |
| https://github.com/Priya-2704/RoadPulse | Live Uttarakhand hill-road status from voice notes | not visible | |
| https://github.com/yashraghav25/sangram | Connect people sleeping outdoors in Delhi to shelter beds | not visible | Overlaps Raat-Rescue-Ops |
| https://github.com/akashamalan/cold-night-ledger | Hindi cold-night warnings and a record of cold-related deaths | not visible | |
| https://github.com/Rusheel86/paala | Frost warnings for farmers by phone call | not visible | Overlaps paala-pehredaar |
| https://github.com/SuryaDev87/frost-guardian | Frost early-warning agent, Hindi alerts, family notifications | not visible | Overlaps paala-pehredaar |
| https://github.com/AnshulModi007/band-kamra | Carbon monoxide alerts for heater and angithi use in closed rooms | not visible | Distinct safety idea |
| https://github.com/RProject-29/LoadLens | Winter home load scheduler and city peak-load advisor | "on AWS" | |
| https://github.com/ReitardXd/Sunslot_winterhacks | Shadow-aware sunlight map and rooftop drying-slot scheduler | not visible | |
| https://github.com/Hemanth-katariya/dhoop-dekho | Predict when winter sun reaches your balcony (phone sweep, NOAA solar) | not visible | Created 20 Dec |
| https://github.com/YashAG17/sardi-saathi | Cold-season support on AWS | "on AWS" | |
| https://github.com/Cheetos-gif/wish-tree | Wish Tree | not visible | |
| https://github.com/cursorhigh/SealedSanta-AWS-WinterHacks | Secret Santa where nobody, even the organizer, sees draws | not visible | Created 19 Dec late |
| https://github.com/kaif771/apexcloud | Serverless Secret Santa with wishlists and exclusions | "serverless" | |
| https://github.com/shekh5/dadipedia | Cooking Q&A grounded in family recipe video clips | not visible | |
| https://github.com/omya3/andaaz-se , https://github.com/rookiemaniesh/andaaz-se , https://github.com/NakulHanchate/Andaaz-se-winter-hacks , https://github.com/rohansahu06/-ANDAAZ-SE-WeMakeDevs-Winter-Hacks-2026 | Same "Andaaz Se" recipe-quantity idea (video to frame-linked recipe, voice-first) | not read | Four more copies of the same idea |
| https://github.com/PRINCE-ANTHONY/aws-winter-hacks | untitled | none | 3 stars (highest seen) |
| https://github.com/VishwasSharma28/below-zero | "AWS winter hacks" | none | Created 20 Dec |
| https://github.com/JohnJoby2006/ReplayGuard , https://github.com/AnushaK6/Milkar | Off-theme (QA bug replay, event errands) | none | Ignore |

## C. Patterns

- Crowded ideas (many near-duplicates): fog and train connections (fog-mode x3, kohra x3, kohrarelay, cleartail, fogmesh, station-split, ClearSky, DRISHTI), blanket/relief logistics (blanket-run x4, ember, last-bundle, garmahat), "Andaaz Se" recipe-from-video (at least 7 repos, likely a shared prompt or template), frost for farmers (paala x2, frost-guardian), Secret Santa (SealedSanta, apexcloud, secret-fred), Delhi homeless shelter (Raat-Rescue-Ops, sangram).
- Whitespace seen: carbon monoxide safety (band-kamra only), winter sun and balcony (two small repos), festive/celebration ideas are rare apart from Secret Santa. Most entries are social-good disaster relief; few are "make celebration fun".
- AWS depth of the leaders is high: Step Functions with waitForTaskToken, Cedar/Verified Permissions, Bedrock via Strands Agents, Polly Kajal Hindi voice, Transcribe hi-IN, Location Service, Rekognition face blur, AppSync, Cognito, SAM/CDK, GitHub Actions OIDC. Expect judges to have seen these combinations repeatedly.
- Hindi voice (Polly Kajal and Transcribe hi-IN) appears in at least 6 repos, so it no longer differentiates.
- Strongest repos share a recipe: 3:00 captioned YouTube video linked at top of README, live Amplify URL, "judge mode" or replay with real historic data, CI with a few hundred tests, honest limitations section, budget alarm.
- Recurring README defects even in top repos: duplicated About block, placeholders left in, shared demo password published, video missing. The video link missing in 7 of 10 verified repos at scan time (some may add it before the deadline).
- Region: most use ap-south-1 or ap-southeast-2 (Bedrock model availability likely the reason for ap-southeast-2).
- Deployed URLs are mostly *.amplifyapp.com; leaders ship a live deployment, not only code.

## D. Strongest five (ranked)

1. Raat-Rescue-Ops (https://github.com/akshat333-debug/Raat-Rescue-Ops): complete package. 3:00 captioned video, live URL, 144 tests plus CI deploy gate, 15+ AWS services all tied to a real workflow (voice note to Bedrock extraction to map routing to crew dispatch to SES report). Weak points: shared demo logins, overlaps with sangram, face-blur and Hindi voice are common.
2. paala-pehredaar (https://github.com/ADITYASINGH1206/paala-pehredaar): 2:57 video, live web and Telegram bot, Step Functions human-in-the-loop with Cedar scoping, Bedrock Guardrail, "Jan 2023 replay" for judges. Honest build-status table. Weak point: Transcribe blocked, frost-for-farmers also built by two others.
3. cleartail (https://github.com/Shanu-Kumawat/cleartail): deepest engineering (494 tests, CI, CDK, X-Ray, Verified Permissions gate, live METAR ingest). Weak points: no video yet, niche aviation audience, fog theme is saturated.
4. andaaz-se, kanak2004140 copy (https://github.com/kanak2004140/andaaz-se): distinctive, warm, festive-adjacent (family recipes), 10 AWS services including Translate, live URL, seeded demo data. Weak points: no video link, idea duplicated by 7+ repos.
5. fogmesh (https://github.com/Rember-toko/fogmesh): video and live URL, benchmarks doc, creative crowd-sensing digital twin. Weak points: Bedrock claimed but not explained, fog theme saturated.

Honorable mentions: garmahat (widest service surface, no video or URL), kohrarelay (12 services, backtest, no video or URL), navaneet-mathad/winter (Rekognition + Strands + 13 languages, no video or URL).

## E. Limits of this scan

- Search results are sorted by recent update and truncated by the fetch tool (about 100k of 165k characters read per page), so some repos were not seen.
- Stars are near zero everywhere, so GitHub stars say nothing about quality.
- Repos may still change before the 23:59 IST deadline: videos and URLs listed as missing may appear.
- "Polish" scores are my own inference from README evidence, not from running the apps.

## F. Deep dive (live apps and videos)

Pass date: 20 Dec 2026, about 18:30 IST. Method and limits, stated plainly:
- Tools were GitHub HTML pages and the GitHub commits API, read through WebFetch (a summarizing model). No headless browser was available.
- All six live apps are client-rendered single-page apps. WebFetch sees only the HTML `<title>`, so I could NOT see the first-30-seconds screen of any live app. For "first-time-user experience" I used the README's own judge path as a proxy. Treat the UX rows as README-derived, confidence medium.
- YouTube pages return only the title to WebFetch (no description, duration or transcript). Durations below are the rivals' own README claims. The one third-party field read directly was the oEmbed title and channel.
- Commit counts and dates are read from GitHub (high confidence). Earliest-commit dates were read from the last page of each history, so they are the true first commits.

Event-time rule: the product must start on or after 17 Dec 08:00 IST = 17 Dec 02:30 UTC.

### F1. Raat-Rescue-Ops (https://github.com/akshat333-debug/Raat-Rescue-Ops)
- Repo: 90 commits, MIT, `.github/workflows` (CI runs 144 unit tests plus web lint and build, and deploys on push to main), IaC is SAM (`backend/template.yaml`). 0 stars.
- Event-time: first commit 17 Dec 02:41 UTC (08:11 IST), 30 minutes after the start. Compliant, but note the first commit is a "Day 1: DUSIB occupancy scraper, backtest harness, geocode check" plus a plan and decision log (D-1 to D-74). Everything after is dated 17-20 Dec. Fine.
- Video: https://youtu.be/8S9RHk5p8I8. Title "Raat Rescue Ops: a cold-night rescue control room for Delhi | Winter Hacks on AWS | Team FrostByte", channel Akshat Agrawal (read via oEmbed). README claims 3 minutes. A commit says the video was produced by "headless screen recording, Sarvam voiceover, ffmpeg assembly", i.e. scripted and reproducible, not a hand-recorded screencast. Description and transcript not accessible.
- Live URL https://main.dfj1qn8mebo0c.amplifyapp.com: title only visible. README gives a "Try it in 2 minutes" path (report, dispatch, van, shelter) behind shared demo logins (`van-7`..`van-10`, `caretaker-1`, `coordinator-1`, password `Amazondemo1`, published in plain text). So a judge must log in with a README password.
- README top (this is the thing to copy): CI badge, live-app badge, demo-video badge, "Built on AWS" badge, "intake score 25/25", "144 tests passing" badge, MIT badge, one screenshot, then video and live links, a scope disclaimer ("staged prototype, fictional details"), a numbers table, and a **judging-criteria table that maps each criterion to a section or file**. Honest limitations list (landmark accuracy 14/23 vs 2/23 baseline, 25 team-recorded evaluation notes).
- Weak points: no AI-tools disclosure section in the README (the rules require one in the writeup); shared password published; README says the "204 bodies" figure is historical with no established cause.
- Verdict: still the strongest package. Not a rule violation.

### F2. paala-pehredaar (https://github.com/ADITYASINGH1206/paala-pehredaar)
- Repo: 79 commits, MIT, `.github` present (CI and PR template added at 04:56 UTC on day 1), IaC SAM (`infra/template.yaml`). 0 stars. 22+ commits in the 19-20 Dec window are merges of numbered PRs (up to #60), so it is a multi-person team with an issue-and-PR flow.
- Event-time: first commit 17 Dec 04:52 UTC (10:22 IST) "Add project plan, architecture, AWS setup and repo skeleton". Compliant.
- Video: https://youtu.be/6VoAYXVVOAU. Title "Paala Pehredaar (पाला पहरेदार) | AWS Winter Hacks". README says 2:57 (its thumbnail alt text says "3-minute demo", a tiny inconsistency). Description and transcript not accessible.
- Live URL https://main.dxcgs0xh6jl9c.amplifyapp.com: title "Paala Pehredaar · पाला पहरेदार, frost-night guard for farmers" (bilingual title). No login for web and Judge mode. README path "Try it in two minutes": scrolling homepage, **Judge mode** (runs a real Step Functions execution on the deployed stack, isolated from Telegram and the schedule), the escalation flow, and a **Jan 2023 replay**.
- README top: video thumbnail first, then a link row (video, live app, Judge mode, writeup, license), hero screenshot, a "The hard part" callout, a "Live" table, a build-status table with blocked items marked honestly (Transcribe blocked by org policy). AI-tools disclosure section present ("Claude used for planning, code, docs; commits carry a co-author trailer").
- Weak points and flags: a linked checklist titled "to score top on every judging criterion" reads as rubric-gaming; claims "everything declared in template.yaml" yet Amplify and Budgets are console-made; Co-authored-by Claude trailers appear in commits (fine for them, Godi's own rule is no AI attribution, so do not copy that).
- Verdict: the most judge-friendly entry: no login, one click to a live run.

### F3. cleartail (https://github.com/Shanu-Kumawat/cleartail)
- Repo: 67 commits, no license file seen, `.github/workflows` present, CDK `infra/`, tests spread across `policies/tests`, `lambdas/*/tests` (README claims 494). 0 stars.
- Event-time: first commit 17 Dec 09:01 UTC (14:31 IST) "chore: initialize ClearTail monorepo docs, team workflow, and agent guidelines", followed within 7 minutes by OpenAPI spec, Cedar policies, CDK skeleton and CI. Compliant, but the scaffold speed (7 commits in 7 minutes with an OpenAPI spec and 6 Cedar policies) suggests a generated scaffold from a prepared plan. Not a violation by itself.
- Video: **none in README at 18:30 IST** (re-checked). No YouTube link means no video score unless added before midnight.
- Live URL https://cleartail-iqbzlt.amplify.app: title "ClearTail . Fog-Proof Flight Cascade Radar". README opens with a tagline ("The departure board looks at your sky. ClearTail tracks your plane's previous sky.") and a delayed-flight scenario. Zero-login 3-tab React shell with replay fixtures per commit messages.
- Later commits mention "google photorealistic 3d tiles with gods-eye streaming" and "reconstruct real tail rotations from adsb archive": a visual wow factor (3D globe) plus real archive data. AI-tools disclosure commit present.
- Verdict: engineering leader, but unless a video lands it is capped. Watch for a late video.

### F4. fogmesh (https://github.com/Rember-toko/fogmesh)
- Repo: 46 commits, MIT, 2 stars, **no CI visible**, `infra/` CDK, tests via `npm test` (location not shown).
- Event-time: first commit 18 Dec 14:27 UTC (19:57 IST) with message "feat(core): corridor data, fusion model, warnings and scenario engine", then Lambda/CDK 6 minutes later and the driver PWA 8 minutes after that, all inside 90 minutes. That is about 36 hours after the start with a whole core engine in its first commit. **Possible red flag (low-medium confidence): the project may have been developed locally or elsewhere and committed late.** README does not say whether code predates the event. Judges who check history could ask.
- Other flags: trained models ("our fine-tuned D-FINE nano pothole detector", mAP 0.49 to 0.71) and datasets (DAWN is CC BY-NC 4.0 "evaluation only", Wikimedia clips with mixed licences). That is a 36-hour-old repo with model training: plausible only if the training happened elsewhere. `bedrock` topic is still not explained in the README.
- Video: https://youtu.be/0TNC6o0jGkg, title "FogMesh: See the fog before you drive into it". Duration not accessible.
- Live URL https://main.d1rfgvkfz9rlof.amplifyapp.com: title "FogMesh". README: 3 screenshots (route planning, turn-by-turn, dashcam analysis), a Mermaid architecture flowchart, "Honesty and privacy" section, CREDITS.md. No CI or badges.
- Verdict: visually the most "product-like" (PWA, dashcam analysis), but weakest on CI and has the history red flag.

### F5. garmahat (https://github.com/depuc8/garmahat)
- Repo: **273 commits**, MIT, CI badge to `.github/workflows/ci.yml`, CDK `infra/`, Makefile (`make test`, `make synth`). 0 stars. Heavy PR flow ("Merge #92 [judge-login] Public judge account on the staff sign-in page").
- Event-time: first commit 17 Dec 05:46 UTC (11:16 IST) "chore: initialise repository". Compliant, and the 273-commit history is the strongest "built during the event" evidence of the six.
- Video: **none**. Live URL: **none in README** (judge login was added in code, so a hosted app exists but the README does not link it). README says "Only maintainers with AWS credentials deploy". A judge cannot try it from the README.
- README top: badge row (CI, license, region, Python 3.13, React+TS, AI triage stub, Winter Hacks), then "What works today" status table. WhatsApp blocked by Meta, Bedrock built but model access not granted (deterministic StubLlmClient).
- Verdict: great engineering history, near-invisible to a judge. If they add the URL and video by midnight it jumps up, so watch it.

### F6. kohrarelay (https://github.com/vikassharma270907-alt/kohrarelay)
- Repo: GitHub page showed 4 commits, the API showed 6 (it is being pushed live), MIT, **no `.github` seen (no CI)**, CDK `infra/`, `pytest backend/tests` (52 claimed).
- **Event-time / history red flag:** root commit is 20 Dec 10:37 UTC (16:07 IST), i.e. the whole repo (12 AWS services, 52 tests, backtest) arrived in 6 commits within 70 minutes on the final day. Compliant on the date but looks like a late dump of work done elsewhere (same pattern as our own 17 Dec dump). A commit says "ignore auto-generated local .github and scripts tooling" (so CI was deliberately excluded).
- Video: none. **Live URL now present** (README updated since the first scan): https://main.d63d1fshq3nyp.amplifyapp.com, no login, a "Dec 17 Fog Night Replay" mode; live API in ap-south-1. No screenshots. AI-tools disclosure is a placeholder listing only "Antigravity".
- README top: a blockquote with the event, region ap-south-1, "$0.00/month idle cost", zero-login replay, then badges (tests, backtest false-negative rate, Cedar guard, idle cost). Headline numbers: recall 81.2% vs 18.8% naive, Brier 0.1832 vs 0.4333 on a 30-case synthetic backtest (honestly labelled synthetic).
- Verdict: strong evaluation story, no video, thin history. Not a threat unless a video lands.

### F7. New or newly-strong entries (GitHub search, pushed in the last 24 hours)
Search: `"winter hacks" aws` returned about 200 repos (138 pushed since 19 Dec 13:00 UTC), `wemakedevs winter` returned 41. First pages only.
- **AnshulModi007/band-kamra** (https://github.com/AnshulModi007/band-kamra): 33 commits, 46 stdlib tests (physics checked against an RK4 integration), demo video https://youtu.be/XGL8_s1Zgx4 (under 3 min), live web page (S3 website, http), Telegram bot https://t.me/Band_Kamra_bot, Lambda Function URL API, EventBridge Scheduler 22:30 IST, Polly Hindi voice notes, Secrets Manager, CloudWatch alarms, SNS. Open-Meteo for forecast. CO poisoning from coal angithi in closed rooms: a **cold-night safety idea with a real nightly reminder, closest in spirit to Godi.** Low AWS breadth but it has video, bot, tests and a clear user. Judge-simulator should consider it a top-10 contender and the most thematically close rival.
- **Ishan-Choudhary/GatePool** (https://github.com/Ishan-Choudhary/GatePool): 20 commits, video https://www.youtube.com/watch?v=RwzYb4HEuzc, live https://gatepool.amplify.app/, Cognito, Textract, SAM. Theme fit is weak (campus metro pooling, no winter reference). Not a threat on idea.
- **SynthReaper/Kohra** (https://synthreaper.github.io/Kohra/): GitHub Pages homepage (not on AWS), threejs plus fog vision. Low.
- **ayushi48/fog-mode** (https://main.dvf9ekhu670u4.amplifyapp.com): created 20 Dec 07:44 UTC, live URL now present. Fog duplicate. Low.
- **Rusheel86/paala** (https://main.d386j5dntxgc8c.amplifyapp.com): second frost-for-farmers entry with live URL. Low, overlapped by paala-pehredaar.
- Late creators on 20 Dec (all low): VishwasSharma28/below-zero, PSriChandana/ClearSky, Hemanth-katariya/dhoop-dekho (live Amplify URL), Agrim-07/AI-TUTOR (off theme).
- Nothing new that is clearly stronger than the top three. No newborn or ASHA overlap found.

### F8. Rule-compliance red flags in rivals (for context, not for us to act on)
| Rival | Flag | Confidence |
|---|---|---|
| fogmesh | First commit 18 Dec 19:57 IST containing a full core engine, plus trained ML models and third-party datasets, hours of work that probably predates the first commit | low-medium |
| kohrarelay | Entire project in 6 commits over 70 minutes on 20 Dec afternoon; CI deliberately excluded; AI disclosure placeholder | medium |
| Raat-Rescue-Ops | Plain-text shared password in README; no AI-tools disclosure in README | high |
| paala-pehredaar | "Score top on every criterion" checklist; Co-authored-by Claude trailers | high |
| cleartail, garmahat | No video link (cleartail) or no video and no URL (garmahat) at 18:30 IST, so currently unscored on the video criterion | high |
No rival has a commit before 17 Dec 08:00 IST in the histories I could read. All six first-commit dates are 17-20 Dec.

### F9. Steal list for Godi tonight (ranked by judge impact, each under 30 minutes)
1. **Judging-criteria table in the README** (Raat). A 5-row table, one row per rule criterion (idea and impact, built on AWS, design and usability, execution, demo video), each pointing to a section or file. Judges score only what is submitted, and this hands them the answer. 15 min.
2. **Badge row plus video and live-link row above the fold** (Raat, paala, fogmesh). Order: video thumbnail, then "Live app", then "Try it in 60 seconds", then the CI badge, then a one-screenshot hero. Godi's README has CI and a 60-second section but the video link position and thumbnail are still open. 15 min.
3. **A zero-login "Judge mode" that triggers the real Step Functions run** (paala). Godi has the RED check-in, so add one visible button on the ASHA page ("Run tonight's demo case") that does the real check-in and shows the execution waiting. Without that a judge cannot see the AWS money shot. Only do this if it is a button on top of the existing endpoint, not new infrastructure. 25 min. Risk: do it only if tested against the deployed URL, and reset B01 afterward.
4. **Build-status table with blocked items marked honestly** (paala, garmahat). A 6-row "What works / blocked / not built" table (Bedrock blocked, Transcribe, WhatsApp) near the top, with the same wording as the video. Three rivals do this and judges read it as maturity. 10 min.
5. **Real-data stat line plus fictional/staged disclaimer under the screenshot** (Raat, kohrarelay). One line: "tonight's forecast is 8.5C, 2 of 3 models agree, data is from Open-Meteo, cases are fictional". Plus the headline evaluation number (75% parser held-out) as a badge. 10 min.

Do-not-copy: shared plain-text passwords (Godi has none to leak, good), "score top" checklists, AI co-author trailers (against our own rule), a blank AI-tools disclosure (kohrarelay): make sure Godi's writeup has the AI-tools section filled.

### F10. What this changes in JUDGE_SCORE.md
- Cleartail Video 3 stays at 3 (still no link), garmahat and kohrarelay also have no video: the video criterion is where Godi can separate itself, if it lands.
- Add band-kamra to the rival table: Idea 7, AWS 6, Design 6, Execution 7 (46 tests, bot live), Video 7, Sum about 33.
- Godi's real disadvantage versus Raat and paala is visible proof in the first 30 seconds (judge mode, public repo, CI badge). Items 1 to 4 above fix most of it.

## Full census (20 Dec, 19:00)

Method: every GitHub repo created since 17 Dec 2026 that matches Winter Hacks searches, with each README downloaded and given an automatic evidence score: AWS services named, a YouTube link, a live AWS URL, a stated test count and CI. It is a keyword count, not a judge score. For the judge-style scores, see docs/JUDGE_SCORE.md.

- Repos found: **448**
- With a YouTube link: **67**
- With a live AWS URL: **138**
- With both: **40**
- Godi is 35th by evidence score (no video yet and the repo is private). No other repo builds anything for newborns or ASHA workers.
- The "Video" column follows the heuristic, except where we read the README and found only placeholder text (marked "placeholder"). "Services" is the number of AWS service names in the README, not services we checked.

| # | Repo | Idea | Services | Video | Live |
|---|---|---|---|---|---|
| 1 | [souvikDevloper/chaar-minute](https://github.com/souvikDevloper/chaar-minute) | Walking-distance CPR neighbour plus Hindi CPR voice coach | 22 | N (placeholder) | Y |
| 2 | [agneay/secret-santa-game](https://github.com/agneay/secret-santa-game) | Secret Santa as a multiplayer game | 18 | Y | Y |
| 3 | [khamirdesai/overcast-xi](https://github.com/khamirdesai/overcast-xi) | Go or no-go for winter cricket practice | 19 | N | Y |
| 4 | [akshat333-debug/Raat-Rescue-Ops](https://github.com/akshat333-debug/Raat-Rescue-Ops) | Cold-night homeless rescue tracking, Delhi | 16 | Y | Y |
| 5 | [AnushaK6/Milkar](https://github.com/AnushaK6/Milkar) | Shared task board for community events | 19 | N (placeholder) | Y |
| 6 | [AdithyaPrasad-pro/SardiSahayak](https://github.com/AdithyaPrasad-pro/SardiSahayak) | Winter helpline by phone, any language | 19 | Y | Y |
| 7 | [ADITYASINGH1206/paala-pehredaar](https://github.com/ADITYASINGH1206/paala-pehredaar) | Frost-night guard for potato and mustard farmers | 17 | Y | Y |
| 8 | [yashraghav25/sangram](https://github.com/yashraghav25/sangram) | Pavement to shelter bed, Delhi | 13 | Y | Y |
| 9 | [vangimallaroopeswarasaireddy/clear-air-window](https://github.com/vangimallaroopeswarasaireddy/clear-air-window) | Air-quality windows for campus cricket | 14 | Y | Y |
| 10 | [gogul098/frost-alert](https://github.com/gogul098/frost-alert) | Dusk frost call, scored each morning | 14 | Y | Y |
| 11 | [Vivan-Tejani/winter-hacks-elitehackers](https://github.com/Vivan-Tejani/winter-hacks-elitehackers) | Mid-day meal grain passes when cold closes schools | 14 | Y | Y |
| 12 | [azlanabyssal-cloud/relief-ledger](https://github.com/azlanabyssal-cloud/relief-ledger) | Blanket drive stock ledger | 12 | Y | Y |
| 13 | [RoshanXus/the-real-santa](https://github.com/RoshanXus/the-real-santa) | Post-festive gift swap with deposits | 18 | N | Y |
| 14 | [Prajin-K/Help-Serve](https://github.com/Prajin-K/Help-Serve) | Surplus food rescue | 14 | Y | Y |
| 15 | [MelvinDenish/dawnready](https://github.com/MelvinDenish/dawnready) | Fog and smog go or hold for dawn events | 17 | N (placeholder) | Y |
| 16 | [Bharath268pro/pala-alert](https://github.com/Bharath268pro/pala-alert) | Village frost alerts for farmers | 23 | N | N |
| 17 | [kanak2004140/andaaz-se](https://github.com/kanak2004140/andaaz-se) | Family recipes from an elder's voice | 14 | Y | Y |
| 18 | [Achyuth777/potluck-pledge](https://github.com/Achyuth777/potluck-pledge) | One-link potluck claims | 12 | Y | Y |
| 19 | [vikassharma270907-alt/kohrarelay](https://github.com/vikassharma270907-alt/kohrarelay) | Fog train-connection rescue plus family relay | 15 | N | Y |
| 20 | [summersuhas/KUHASA](https://github.com/summersuhas/KUHASA) | Fog risk for two-train journeys | 13 | N (placeholder) | N |
| 21 | [soham1105-tech/Frostline](https://github.com/soham1105-tech/Frostline) | Himalayan winter disaster intelligence | 18 | N | N |
| 22 | [ketarora/Pala-Winter-Hacks](https://github.com/ketarora/Pala-Winter-Hacks) | Field-level frost warnings | 9 | N (placeholder) | Y |
| 23 | [vivekyarra/pasli](https://github.com/vivekyarra/pasli) | Contactless breath counter for a coughing child | 12 | Y | Y |
| 24 | [ayushi48/fog-mode](https://github.com/ayushi48/fog-mode) | Late train, missed connection warning | 10 | N (placeholder) | Y |
| 25 | [YashAG17/sardi-saathi](https://github.com/YashAG17/sardi-saathi) | Winter needs board matched to shelters and NGOs | 11 | Y | Y |
| 26 | [Rusheel86/paala](https://github.com/Rusheel86/paala) | Frost warnings by phone call | 11 | Y | Y |
| 27 | [Jiyare06/winter-hacks](https://github.com/Jiyare06/winter-hacks) | Clear-air windows for outdoor activity | 14 | Y | Y |
| 28 | [suhanisingh2005/RailRelay](https://github.com/suhanisingh2005/RailRelay) | Train connection risk in fog | 13 | Y | Y |
| 29 | [anshporwal96-lab/barf-o-meter](https://github.com/anshporwal96-lab/barf-o-meter) | Himalayan road snow and ice watch | 14 | N | Y |
| 30 | [akshitabehls-ctrl/Winter_Hacks](https://github.com/akshitabehls-ctrl/Winter_Hacks) | Blanket Run donation logistics | 11 | Y | Y |
| 31 | [Yash-kitcoek/Winter-Hacks](https://github.com/Yash-kitcoek/Winter-Hacks) | Winter relief coordination | 9 | Y | Y |
| 32 | [01dhruvtripathi/shaadi-seating-solver](https://github.com/01dhruvtripathi/shaadi-seating-solver) | Winter wedding seating solver | 11 | Y | Y |
| 33 | [shekh5/dadipedia](https://github.com/shekh5/dadipedia) | Talk to a grandmother's cooking video | 11 | Y | N |
| 34 | [blezecon/winter-hacks26-aws](https://github.com/blezecon/winter-hacks26-aws) | Cooking videos to recipes | 17 | N | N |
| 35 | [**abhi-0404/godi**](https://github.com/abhi-0404/godi) | Cold-night newborn safety for ASHA workers (ours) | 13 | N | Y |
| 36 | [ShaikMuzzammil/Winter-Hacks-Hackathon](https://github.com/ShaikMuzzammil/Winter-Hacks-Hackathon) | Winter wedding seating planner | 13 | N | Y |
| 37 | [SantoshMalana/AGENT-TIME-MACHINE](https://github.com/SantoshMalana/AGENT-TIME-MACHINE) | Time-travel debugger for AI agents (off theme) | 11 | N | Y |
| 38 | [Manojcs47/drishtiroute](https://github.com/Manojcs47/drishtiroute) | Fog exposure route comparison | 10 | Y | Y |
| 39 | [mrstrange1708/kohra-saathi](https://github.com/mrstrange1708/kohra-saathi) | Fog co-driver for truck drivers | 16 | N | Y |
| 40 | [ka-mukherjee/paala](https://github.com/ka-mukherjee/paala) | Frost call before sunset | 15 | N | Y |
