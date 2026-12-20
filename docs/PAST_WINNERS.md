# Past winners: what won, and how Godi compares (20 Dec 2026)

Decision it feeds: what Godi (this repo) should still change tonight, before the founder records the video and submits. Basis for scoring is the Winter Hacks rules page, not opinion.

Method and limits (read first):
- Read the actual GitHub README or Builder Center write-up for 6 of 6 winners except **CampusEvac**: its repo (https://github.com/AfreenInnovates/campus) returned 404 and its live host did not resolve, so CampusEvac facts are thin.
- **Video openings: not obtainable.** The YouTube pages returned only titles (no transcript, no description, no duration), and the transcript site returned 403. Nothing below claims what any video says in its first 15 seconds. What I can say about openings comes from the first lines of the write-ups (quoted).
- Pages were read through a summarising fetch tool, so numbers are as reported by that tool from the cited URL. Confidence is high where a README or write-up states the number.
- No organiser or judge has published a reason why any project won. Every "why it won" below that is not a direct quote is labelled inference.

---

## 1. The six winners

### 1.1 Suraksha (1st, First Commit, Ship It track, Rs 2 lakh + $3,000)
- Team StarBugs, 3 students (MSRIT). Repo https://github.com/harshendram/firstcommit-hack . Live https://suraksha.d2dqtm6sqego9a.amplifyapp.com/ . Video https://youtu.be/XVr34XeXvlE (title "Suraksha - First Commit Hackathon Submission (Ship It Track Winners)"). Write-up https://builder.aws.com/content/3K6QreXLWTeYnxti5yYqH3ycr91/suraksha-an-agentic-companion-that-stays-quiet-until-it-matters . Winners page https://www.wemakedevs.org/aws/first-commit/projects
- **Pitch:** README "Family care for an aging parent, without watching her." Hook line above the fold: "Most days, Suraksha says nothing at all. That's the point."
- **Persona:** Amma, 72, Bengaluru, talks to a tablet in Hindi/Hinglish and wears a watch; children Rahul and Priya are the family audience.
- **Video opening:** not retrievable.
- **AWS (high confidence):** Amplify, Cognito, API Gateway HTTP, Lambda containers (API, worker, escalation), Bedrock Nova 2 Lite agent with tool calls, Transcribe, Polly, DynamoDB single table, Cedar ConsentGuard on every tool call, EventBridge 1-minute sweep, Step Functions `waitForTaskToken` family escalation, CloudTrail, CloudWatch, Secrets Manager, KMS, CDK. Shown in the write-up as an "Architecture in one pass" section, plus a diagram image in the README (below the fold).
- **README order:** The problem, Who it's for, What Suraksha does (Example moments), Architecture (AWS-first), AWS services, Product surfaces, Repository layout, Deployed, Local development, Team, Limitations, License. Above the fold: title, tagline, 5 tech badges (Next.js, AWS, Bedrock, Wear OS, Cedar), links to build story, architecture, runbook.
- **Write-up order:** The problem, What Suraksha is, Why we built it on AWS, Architecture in one pass, Hard parts we actually hit, What we would do next, Closing, Teammates.
- **Evidence:** thin. No test count, no accuracy, no pilot. Real hardware (Galaxy Watch plus tablet), a smoke script over every reply schema, demo timings measured with a real Lambda cold start.
- **Trust:** Cedar consent templates, "The model does not invent policy. Code does."; answers must "cite records returned this turn, or say not sure, or say private"; Amma is asked before family is called; "No silent LLM fallbacks", Bedrock down returns `llm_unavailable` and the UI says so; failsafe "notify every child" on `States.ALL`; family screens always show 112; no confidence scores.
- **Organiser comment:** the WeMakeDevs recap says it is "the only one of the three winners built for somebody who is not the user" (the recap author's view, not attributed to judges): https://www.wemakedevs.org/blogs/first-commit-hackathon-recap-and-whats-next
- **Weaknesses it won despite (from its own write-up):** Lambda concurrency capped at 10 on a new account so voice cold starts; secrets seeded by hand ("a green deploy and a red product"); an IAM cycle forced broader task-token permissions; some public endpoints accepted; family Q&A shipped late; no test count, no metrics.

### 1.2 Beacon Night Shift (2nd, First Commit, Build It track, Rs 1.5 lakh + $2,000)
- Solo, team CoffeAndCode. Repo https://github.com/Prashant-thakur77/Beacon . Live (Lambda URL, us-east-1) https://6die6lduac6ipxkeg73nxsuvpu0yzkim.lambda-url.us-east-1.on.aws/ . Video https://www.youtube.com/watch?v=a3SxZHvIkCo (title "Beacon Night Shift, the on-call agent that fixes the 3 AM page with your voice"). The README links a 4:48 film, so it was longer than our 3:00 limit (First Commit apparently had a different limit; unverified).
- **Pitch:** "A voice on-call agent for AWS that fixes a 3 AM page on a spoken command, verifies the fix, and ends the night with a pull request."
- **Persona:** a backend engineer on a team of 1 to 5 running production on AWS (a four-person Bengaluru startup serving New York; the single DevOps hire at a 30-person SaaS). The user is the builder's own peer, so no "someone else" angle.
- **Video opening:** not retrievable.
- **AWS:** Bedrock Nova 2 Lite (root cause, voice agent), Nova 2 Multimodal Embeddings (log reduction), Strands Agents SDK, Powertools, Step Functions (verified remediation loop), CloudTrail plus EventBridge (change ledger), Transcribe, Polly, Lambda, DynamoDB, SNS, S3, CloudFront, CloudWatch as the verification oracle, plus EC2/ECS/RDS as the demo "patient". Also AssemblyAI for the voice path. Shown in a "Where AWS fits" table and an architecture diagram.
- **README order (the best-structured one):** title and hook; above the fold CI, release, license, Python, "Built on AWS" badges plus links to live console, 4:48 film, deck, SRT captions, architecture, business case; **"Judge this in 90 seconds"** (5 steps); demo GIF; screenshots; "Try it in two minutes, no AWS account"; What it does in one incident; Built on AssemblyAI; **"Tests that speak"**; Architecture; Two faults, three actions, one allowlist; **Safety model (12 numbered controls)**; Who it is for and what it is worth (persona, market, competitors, why now); Where AWS fits; Run it; Repository map; Development; Production notes; License.
- **Evidence:** 405 tests plus 6 voice and 5 phone scenarios; verified recovery in 2.4 to 5.5 minutes on a live account; confidence gate refuses approvals below 85% (film shows 75% then 74% refused); per-word confidence (a 95% approval with weakest word at 40.1 s); $2 per verified remediation business case.
- **Trust (strongest of all six):** the exact phrase "approve fix <n>" is checked against the raw transcript, "Yes" alone never grants consent; allowlist of 3 actions with schema match; dry-run before approval and before execution; approval consumed atomically; two IAM roles (voice agent has no writes); recovery must be confirmed by the alarm; expiring revocable "Sleep Contracts"; DTMF can never approve; kill switch.
- **Weaknesses it won despite:** not hosted in ap-south-1; a lablab.ai entry with the same name exists for an AssemblyAI hackathon (possible reuse, unverified; https://lablab.ai/ai-hackathons/assemblyai-voice-agent-hackathon/coffeandcode/beacon-night-shift-on-call-agent-you-can-interrupt ); depends on a third-party voice API; developer-pain idea with no vulnerable human user.

### 1.3 CampusEvac (3rd, First Commit, Best UI, Rs 1 lakh + $1,000)
- Team 3 BUILDS, 3 students. Live https://main.d3skpx6qxc85hh.amplifyapp.com/ (host did not resolve when I tried). Repo https://github.com/AfreenInnovates/campus (404). Video https://www.youtube.com/watch?v=FhgTfCz0ou8 (title only: "first commit hackathon").
- **Pitch (organiser recap wording):** a two-player browser fire-drill game; one player is in a smoke-filled building in first person, the other guides from overhead; "Neither can finish alone, which is how it ends up training the warden role that drills rarely cover."
- Persona, tests, evidence, AWS services, safety: **not found**. Treat as a design-and-novelty win, a separate route to a prize. The Winter announcement uses it as the model for a "winter safety game": https://www.wemakedevs.org/blogs/announcing-winter-hacks

### 1.4 The Vayu Project (Air track winner, Environmental Hacks, Rs 2 lakh + $2,000)
- Solo, Harsh Kumar. Repo https://github.com/hrsh-kr/the-vayu-project (MIT). Live https://d3lmq1mze2gup3.cloudfront.net . Video id `Pz4peN0KGp4` (link only from the winners page thumbnail; the README links a YouTube video). Write-up https://builder.aws.com/content/3KZptnsls9p0kveqVHy6FGCWdWP/do-we-walk-to-school-today-one-answer-for-one-place-in-delhis-air-built-on-aws . Winners page https://www.wemakedevs.org/aws/env/projects
- **Pitch:** "One clear answer for the air at the places you care about." Write-up title: "Do we walk to school today? One answer for one place in Delhi's air."
- **Persona:** an unnamed parent deciding whether to walk to school. **Opening of the write-up (quoted):** "It is 8 am on 21 October 2025, the morning after Diwali, in South Delhi. The nearest monitor with a fresh reading, Lodhi Road, 3.8 km from a home near R K Puram, read PM2.5 at 980 ug/m3." A dated, located, numbered scene.
- **AWS (high):** CloudFront, S3, API Gateway HTTP with JWT authorizer, one Node 22 arm64 Lambda, DynamoDB (cache plus conditional-write daily caps), EventBridge Scheduler, Bedrock Nova Micro behind a Guardrail, Polly, Cognito, Secrets Manager, Parameter Store, CloudWatch, SNS, X-Ray, Step Functions (built and tested, "not live"), CDK TypeScript, Powertools. Shown as a request-path diagram, a 6-screen collage, and a service table with real settings (rate 25/s burst 50, 256 MB, 10 s, cache lifetimes).
- **README order:** hook scene and sample answer; Why it is different; Try it in two minutes; What it does (table of screens); I built the hardware too; It is all real data; Where AWS fits; **The rules it holds**; **What is built, and what is not**; Known limits; Data and credits; Privacy; Cost; Run it; Repository map; Documents; AI in the app; Licence. Above the fold: live link, recorded-days link, YouTube link, Builder post link, feature collage, 10 topic tags. No status badges.
- **Evidence:** 1,285 automated tests via one `make prove` (plus `cdk synth` and a check that the deployed bundle holds no made-up data); 22 of 24 station-days matched the monitors' own stage; median Lambda 1.5 s, p99 5.2 s; ~7,000 monitors; ~$4.50 per month idle, ~$0.0008 per assistant question (from list prices); own ESP32 plus SPS30 sensor, airflow measured by hand (191 cfm, "not CADR").
- **Trust:** "Code decides, AI only words"; numbers in model text must exist in the supplied facts or plain wording is sent; Hindi never goes to the model; Guardrail on question and answer; 220 token cap, 6 s timeout, SSM kill switch; readings over 6 hours old give no advice; every number labelled Live, Estimate or Measured; `docs/safety.md` maps each rule to its enforcing code and test; CDK assertion tests fail the build on safety rules; "There has been no pilot."
- **Weaknesses it won despite:** no pilot or user test; no named person; first deploy's CloudFormation rollback failed; number check proves provenance, not placement; Web Bluetooth only on Chrome/Mac; write-up has no video link.

### 1.5 WristHeat (Heat and Water track winner, Environmental Hacks, Rs 2 lakh + $2,000)
- Team SHER, 4. Repo https://github.com/varad-oss/wristheat (MIT). Live https://vvs0o13cs4.execute-api.ap-south-1.amazonaws.com/ . Video id `km2n0f3IRJk` (the write-up still said "[YOUTUBE LINK, to be added]"). Write-up https://builder.aws.com/content/3KYZIqiseHRSfzaBh86upmYBAU1/we-almost-got-bitten-by-a-snake-yet-the-hard-part-was-streaming-the-heart-rate
- **Pitch:** "Heat strain for every wearer, not one number for everyone." Write-up opens: "A city gets one number. Heatstroke happens to one person."
- **Persona:** Varad (solo test on a Galaxy Watch5 Pro) and Kabir, a simulated trainee, with a supervisor as second recipient.
- **AWS (high, 14 services, ap-south-1, one CDK stack):** API Gateway HTTP, 8 Lambdas (Python 3.12 arm64), 6 DynamoDB tables, Step Functions with task tokens (ack wait, recovery wait; code snippet and graph screenshot in the write-up), EventBridge Scheduler, SNS plus Polly (English and Hindi audio), Cognito, Secrets Manager, CloudWatch, Powertools, X-Ray, Bedrock Nova Lite for incident wording with template fallback.
- **README order:** title and pitch; "research prototype, not a medical device" banner; links table (video, Builder blog, live site, public demo, estimate method, sign-in); landing screenshot; Why (sourced numbers: WHO 489,000 deaths per year, ILO 2.41 billion workers, India 2024 40,984 heatstroke cases); Two ways to use it; What it does; How it works (architecture diagram, AWS table); Repository layout; Quick start; **Honesty**; Data attribution; AI tools used; Known limits; Sources and licence. No badges, no GIF.
- **Write-up order:** opening line; What we built; The hardest problem (heart rate nobody would hand over); From heartbeats to GREEN/AMBER/RED; The escalation that waits for the body; Everything else on AWS; Demo day in numbers; Three things we'd tell ourselves on day one; What's next; Honest limits; Links, AI tools, credits.
- **Evidence:** 257 tests; 62,718 readings over 12 hours, median batch 24 ms (p95 39 ms); incident run with acknowledgement at 3 min 38 s and recovery at 8 min 58 s; real streaming from a real watch.
- **Trust:** "not a medical device"; core temperature is an estimated trend; heat data older than 45 minutes is dropped; RED must be acknowledged within 90 s or the backup is paged; incidents close only on confirmed recovery; SIMULATED labelled on every screen.
- **Weaknesses it won despite:** the write-up says **CloudFront and Bedrock were blocked on the new account** and the video link was missing at post time; validated with chest-strap heart rate, not wrist; own heuristic thresholds; one watch tested; group demo used simulated people. This is the direct precedent for Godi's blocked Bedrock.

### 1.6 JunkSnap (Waste and Energy track winner, Environmental Hacks, Rs 2 lakh + $2,000)
- Team OpenCode, 3 (Girish, Harshit, Hemang). Repo https://github.com/Girish-Garg/JunkSnap (AGPL-3.0). Live https://junksnap.coehemang.dev/ . Video https://youtu.be/cdspylgoFm4 (title "JunkSnap Aws Demo"). Write-up https://builder.aws.com/content/3KYKuL3ODZDI9rlxQkSkAYgKkep/junksnap-snap-a-waste-dump-get-it-on-the-map-send-the-right-office-a-letter
- **Pitch:** "Snap the junk. Prove it. Get it cleared." Then: residents photograph waste; JunkSnap blurs it, checks it with stacked models, maps it to ward, MLA and MP, and drafts a cited letter.
- **Persona:** none named ("Anyone in India" / "residents").
- **AWS (high, ap-south-1):** S3 plus KMS, SQS plus DLQ, EKS Auto Mode with Pod Identity, ECR, Rekognition (moderation, face and plate blur), Bedrock Nova Lite judge (Nova Pro fallback), Amazon Location Service, DynamoDB, CloudFront, ALB, Amplify, Cognito, Secrets Manager, CloudFormation. Shown as a 6-step report-flow diagram and a full architecture diagram.
- **README order:** title; Screens; How a report flows; Architecture; AWS services and why; Machine learning; Privacy; Run locally; Configuration; Deploy a stage; Repo layout; What is built; **Field run in Jodhpur**; Limits; Data sources; Docs; Team; AI tools used; Licence. Above the fold: 5 badges (demo video, live app, Android APK, licence, Built on AWS), a tour GIF, sample screen, YouTube link "under 3 minutes".
- **Write-up order:** The problem; What JunkSnap does; How a report flows through AWS; Why we picked Nova Lite as the judge; What went wrong and how we fixed it; The field test; What's next; Try it.
- **Evidence (the best of the six):** model chosen by test on 224 photos (Nova Lite 0.929, 1.5 s median, ~$0.17 per 1,000 photos); YOLO mAP50 0.537, SigLIP F1 0.969, meta-learner calibration error 0.019 vs 0.115; **real field run on 11 Oct: 121 reports from 4 people in about 2h20, 114 passed, 7 rejected, 44 open sites**; Android APK. No test counts.
- **Trust:** blur applied even when detection finds nothing ("never trusts found nothing"); originals in a private KMS bucket; a site is verified only after 10 different people back it; letter quotes verified word for word with a template fallback; drafts, "not legal advice"; nothing sent automatically; every model decision records model and version.
- **Weaknesses it won despite:** no accuracy measured on Jodhpur photos; zero sites verified; ward boundaries missing; Claude on Bedrock blocked until a form was filed so it switched to Nova; early bug created 11 duplicate sites; no named person; no test counts. Used Claude Code (disclosed).

### 1.7 Runners-up (context only)
First Commit: Magpie, FreshTrace, Expressive captions, Factcade (conventional AI copilot shapes, $1,000 each). Environmental Hacks: Dhuaan, Teesri Shikayat, Quench, ClearSky. Winner and runner-up links: https://www.wemakedevs.org/aws/first-commit/projects , https://www.wemakedevs.org/aws/env/projects

---

## 2. The winning formula (14 items)

Derived from the six above. "n of 5" counts the winners with readable evidence (CampusEvac excluded).

1. **A named person who is not the builder, in the first lines** (Amma; the Delhi parent at 8 am on a dated morning; Kabir plus supervisor; Beacon's on-call engineer is the exception). 4 of 5.
2. **A one-line pitch that is a promise or a principle**, not a feature list ("stays quiet until it matters", "Code decides, AI only words", "Snap the junk. Prove it. Get it cleared."). 5 of 5.
3. **Proof above the fold**: a live URL, a video link, a screenshot or GIF, and a try-it-in-2-minutes path. Beacon adds "Judge this in 90 seconds". 5 of 5.
4. **10 to 20 AWS services in ap-south-1, each tied to a job**, with a service-to-role table and a diagram; Step Functions `waitForTaskToken` or task tokens in 4 of 5 (Suraksha, Beacon, WristHeat, Vayu); IaC (CDK or CloudFormation) in 5 of 5. Bedrock is Nova Lite or Micro.
5. **Deterministic code decides, the model only words, and there is a fallback**; it is stated as a named design rule. 5 of 5.
6. **A human or consent gate before any action** (Cedar consent, "approve fix N" phrase, supervisor acknowledgement, 10 people to verify a site). 5 of 5.
7. **Confidence and provenance shown to the user**: Beacon's 85% gate with a visible 75%/74% refusal; Vayu's Live/Estimate/Measured labels and a 6-hour staleness cutoff; WristHeat's SIMULATED tags and estimated-trend wording; JunkSnap's calibration error. 4 of 5.
8. **Hard numbers with n and a source**: tests (1,285 / 405 / 257), model chosen by measurement (224 photos), latency p95, cost per unit. 4 of 5 give at least two.
9. **A real-world artifact**: hardware (ESP32, Galaxy Watch app), a real pilot (Jodhpur, 121 reports), live public data (OpenAQ), or a real Android app. 5 of 5 (Suraksha has the watch and tablet).
10. **An honest limits section and a "what broke" story**, including admitting the blocked service (WristHeat, JunkSnap). 5 of 5.
11. **A Builder Center write-up with problem, build, AWS role, hard parts, what next**; the organisers' own recap tells entrants to write "what broke, what you'd change". 4 of 5 (Beacon's was not found).
12. **A public repo with a README ordered: why, try it, AWS table, safety, built vs not built, limits, AI tools used**, plus a licence. 5 of 5.
13. **Cost per user or per call and a scale note**: Vayu ($4.50 idle, $0.0008 per question), JunkSnap ($0.17 per 1,000 photos), Beacon ($2 per remediation). 3 of 5.
14. **A demo video that shows AWS, under the event limit, with a link in the README**. The Winter rule is under 3:00, public or unlisted, opens signed out, and must show AWS: https://www.wemakedevs.org/aws/winter/rules . (Founder does this last.)

Observation (inference): every winner but CampusEvac is an agent or pipeline whose core is a rules engine with an LLM at the edge. Godi already has that shape. The differentiators among winners were evidence (pilot, tests, measured numbers) and published honesty, not the number of services.

---

## 3. Godi against the checklist

Evidence is from the repo as read at about 18:00 IST on 20 Dec: `README.md`, `docs/JUDGE_SCORE.md`, `docs/HANDOFF.md`, `docs/TRUST_CONTRACT.md`, `docs/WELL_ARCHITECTED.md`, `docs/AUDIT_LOG.md`, `src/backend/template.yaml`, the file tree. I did not run tests, open the live app, or confirm the repo visibility myself; the private-repo fact is from JUDGE_SCORE (404 signed out at 17:50).

| # | Item | Godi | Evidence |
|---|---|---|---|
| 1 | Named person, not the builder | **Has** | README "The moment": Sunita, 22, near Bahraich, 9-day-old daughter at 1.8 kg; ASHA Meena with 25 newborns. Marked fictional |
| 2 | Pitch as a promise | **Has** | "Godi: no newborn left cold tonight"; one-liner on the ASHA; "AI never decides" |
| 3 | Proof above the fold | **Partial** | Hero screenshot, live Amplify link, "Try it in 60 seconds". But the video link is `VIDEO_LINK_TBD`, the CI badge points at a repo that is private and has never run CI, and there is no "judge this in 90 seconds" block |
| 4 | 10+ AWS services, tied to jobs, diagram | **Partial** | 10 services, one SAM stack, ap-south-1, Step Functions `waitForTaskToken`, EventBridge 18:00 IST, X-Ray, dashboard, 3 alarms, PITR, throttling in `template.yaml`. Gaps: Bedrock blocked live; no Cognito, Guardrail or Cedar; diagram is Mermaid only (no exported image for the video) |
| 5 | Code decides, model words, fallback | **Has** | `rules.py`, `coach.py` template fallback proven live with Bedrock blocked; `coaching_source` field; missing answer is YELLOW |
| 6 | Human gate before action | **Has** | Every RED to ASHA with a task token, ANM on timeout; "visited, warm" closes it; live rehearsal logged in AUDIT_LOG |
| 7 | Confidence and provenance shown | **Partial** | Specified in TRUST_CONTRACT (per-field voice confidence, `needs_confirm`, `decision_confidence`, `why`, `/quality`), and `godi/quality.py` plus `test_trust_a.py`, `test_quality.py` exist. WELL_ARCHITECTED marks several items "in progress". I did not verify it is deployed or visible on screen. Forecast confidence (2 of 3 models agree) is live and in the README |
| 8 | Hard numbers with n | **Has** | 387 tests, 86 of 86 triage, 7,776-combination sweep, 640-night backtest, 125-reply parser plus a held-out 20 (75%), guardrail held-out 4 of 12, `/tonight` p95 676 ms, 75 live tests. Stronger and more honest than any winner |
| 9 | Real-world artifact | **Partial** | Real Open-Meteo forecast and 2024 cold-wave replay, real Telegram message to a real phone, live Amplify app. No pilot, no user test, no hardware; all data fictional |
| 10 | Honest limits and what broke | **Partial** | README "Build status" and "Limitations" are excellent. `demo/writeup.md` has a Limitations section but **no "what broke and what we changed" story** (Bedrock block, CORS, zip path bug, Lambda or IAM lessons) |
| 11 | Builder Center write-up | **Missing** | JUDGE_SCORE says cut the blog. A `demo/writeup.md` exists for the form. Not required for Winter prizes (the Winter page lists no blog prize), but 4 of 5 winners had one |
| 12 | Public repo, ordered README, licence | **Partial** | README order is strong and ends with "AI tools used". But repo private (hard fail if left), 8 commits all dated 17 Dec with 18-20 Dec work uncommitted, no LICENSE and no `.env.example` seen in the tree |
| 13 | Cost and scale note | **Has** | WELL_ARCHITECTED section 9 (about Rs 22 per mother per winter, 1k to 1M scale), live cost estimate on `/district` |
| 14 | Video with AWS shown | **Missing (founder)** | Script and captions exist (`demo/video-script.md`, `demo/captions.srt`); not recorded |

---

## 4. The 5 highest-impact additions for tonight (each under 30 min, agent-doable, no video)

Ranked by effect on the five criteria. All are within the "cut list" of JUDGE_SCORE (no new AWS service, no UI redesign).

1. **Publish properly (needs Abhishek's explicit message, 15 min).** Small true commits for 18-20 Dec work, add a LICENSE (MIT, as Vayu and WristHeat) and `.env.example`, push, make public, confirm the CI badge turns green, and confirm `curl https://api.github.com/repos/abhi-0404/godi` returns 200 signed out. A private repo is an eligibility failure; a visible 3-day commit history answers the "1-hour dump" signal. Every winner had a public repo.
2. **README "Judge this in 90 seconds" block plus a numbers strip at the top (20 min, doc-writer).** Copy Beacon's pattern: 5 numbered steps (open /mother/B01, tap two answers, see RED with the rule that fired and the confidence, open /asha, tap visited, open /quality or /district) with the exact URLs, then a 4-line strip: "387 tests, 86 of 86 triage, 0 unsafe GREEN, p95 676 ms". Move "Evidence and safety" above "How it works" if needed. Goal: a judge who only reads the first screen still sees person, proof and numbers (items 2, 3, 8).
3. **`docs/SAFETY.md`: every safety rule mapped to its enforcing code and its test (25 min, tester or reviewer agent).** Copy Vayu's `docs/safety.md`. A table: rule (never GREEN on a missing answer; AI never sets status; guard blocks medicine, dose, reassurance; RED always reaches a human; low-confidence voice never lowers risk) to file and function to test name to eval result. Name the principle "Rules decide, AI only words" and link it from README and the writeup. This is the single cheapest way to look like Vayu and Beacon on trust (items 5, 6, 7) and costs only grep and writing.
4. **Measured live numbers for the video and README (25 min, tester agent, uses the live stack).** Run 20 live check-ins and 3 full RED to Telegram to acknowledgement cycles; record p50 and p95 latency, RED-to-Telegram seconds, ack-to-card-green seconds, and the Step Functions execution ARNs into `docs/evidence.md` and `/quality`. WristHeat (p95 39 ms, ack 3m38s) and Beacon (2.4 to 5.5 minute recovery) won with exactly this kind of figure; Godi has the p95 for `/tonight` only. Re-seed afterwards (HANDOFF says ages drift).
5. **Add "What broke and what we changed" to `demo/writeup.md` and the README (15 min, doc-writer).** Four to six items with fix and lesson: Bedrock "Operation not allowed" on a new account and the support case, template fallback proven live; CORS pinned to the Amplify origin; Amplify zip with backslash paths 404 (use forward slashes); the voice parser held-out drop from 96.8% to 75%; the guardrail held-out 4 of 12. WristHeat and JunkSnap both won after disclosing a blocked Bedrock, so this converts the weakest point into a credibility point. Also state the AI tools used (already required) in one line near the top of the writeup.

Not on the list because the founder or other owners cover it: the demo video, captions, architecture PNG (JUDGE_SCORE item 4, still worth 20 min if an agent is free), and the Bedrock retry (10 minutes maximum per JUDGE_SCORE).

---

## 5. What the organisers said about judging

Sources: https://www.wemakedevs.org/aws/winter , https://www.wemakedevs.org/aws/winter/rules , https://www.wemakedevs.org/blogs/announcing-winter-hacks , https://www.wemakedevs.org/aws/env , https://www.wemakedevs.org/blogs/first-commit-hackathon-recap-and-whats-next , https://www.wemakedevs.org/aws/first-commit/judges

Facts (high confidence):
- **Order, no weights.** Idea and impact, Built on AWS, Design and usability, Execution, Demo video. No weights are published; scores are not published; the panel's decision is final.
- **Idea and impact:** "Tell us who it's for and why they'd use it this season." Env page: "A small problem solved well beats a big one solved vaguely."
- **Execution:** "One feature that runs beats five that almost do." It "doesn't need to be polished" (Winter page). Env: "We judge what you built, not what you spent."
- **Design and usability:** "Would someone who isn't on your team know what to do with it?" Announcement tip: "Test with someone who hasn't heard you explain the project."
- **Local and cloud builds are scored with the same criteria**, but "Using an AWS open-source project or AWS services is mandatory to win a prize." The video must show AWS; naming it in the writeup is not enough.
- **Judges score only what is submitted.** A feature that appears only in the writeup and not in the video does not count.
- **Announcement tips:** get one version running by the end of day one; test with someone who has not heard the pitch; keep the video under 3 minutes and explain where AWS fits; check it plays signed out.
- **Which winners the organisers name as models** in the Winter announcement: Vayu ("began with an everyday question... matched a place to a nearby monitor and showed the distance and reading time"), WristHeat ("alerted both the wearer and their supervisor"), CampusEvac (two-player browser game). They also name Suraksha for cold waves and Beacon as a fog-delay alert as sample ideas, so expect reskins.
- **The First Commit recap praises Suraksha** as the only winner built for someone other than its operator, and advises entrants to write blogs on "what broke, what you'd change", arguing this holds up better in interviews than code alone.
- **Interview shortlisting is separate from prize judging**; up to 10 students; "winning a prize is neither required nor enough".
- **Judges:** First Commit had 29 judges (engineers from Adobe, Qualcomm, Apple, Unity, Quantiphi, New Relic, founders, DevRels, one AWS Solutions Architect, one Amazon SDE). Winter judges are not named on the pages I could read. Inference: a mixed engineer and DevRel panel reads READMEs and watches videos quickly, so first-screen clarity and a visible AWS shot matter.

Not published anywhere I found: any reason a specific project won, any scoring rubric numbers, any judge quotes. The winners pages say only "Picked by the judges". Treat everything beyond the list above as inference.

---

## So what

1. Godi already matches the winners on shape (named person, rules decide, human gate, honest limits) and beats them on eval honesty. Its gaps are **packaging and proof of effort**: private repo, thin commit history, no video link, no "what broke" story.
2. A blocked Bedrock is survivable: WristHeat and JunkSnap won after disclosing the same. Show `coaching_source: template` deliberately and say so; do not claim Bedrock works.
3. Depth of AWS is not what separated winners (JunkSnap used EKS, Vayu used 15 services, Suraksha 15). Visible, measured behaviour of the core loop (RED to a human, acknowledged, closed) is. Godi's task-token loop is its equivalent of Suraksha's and WristHeat's escalation.
4. Do items 1 to 5 in section 4 in that order; items 2 to 5 are independent and can run in parallel with one agent each. None touches product behaviour, so none can break the live stack, except the measured-numbers run, which must end with a re-seed.
5. Open uncertainties: video openings were not retrievable, CampusEvac is thin, and no Winter Hacks entries were indexed (see `docs/competitors-web.md`), so the comparison is against past winners, not against tonight's field.
