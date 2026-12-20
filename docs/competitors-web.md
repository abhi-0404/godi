# Competitors and past-winner signals (web research)

Date of research: 20 Dec 2026 (final day of the build window). Timebox: 15 min.
Decision it feeds: scope, demo and writeup choices for our Winter Hacks 2026 entry, judged on the five RULES.md criteria (idea and impact, built on AWS, design and usability, execution, demo video).

Method note: pages were read through a fetch tool that summarises pages, so figures below are as reported by that tool from the cited URL. Confidence is marked per finding. No em or en dashes are used.

---

## 1. Facts about our event (Winter Hacks, Bharat Builds Tour #03)

| Claim | Source | Confidence |
|---|---|---|
| 22,000+ builders registered. Tweets show a climb: 1,000, then 12,000+, then 22,000+ ("Winter Hacks is LIVE"). | https://x.com/WeMakeDevs/status/2133464713745101147 , https://x.com/WeMakeDevs/status/2133419415165128712 , https://x.com/WeMakeDevs/status/2131245088466768214 (X pages blocked on direct fetch; counts come from search snippets) | medium |
| Prizes: 1st $3,000 AWS credits; 2nd to 8th $1,000 each; ~Rs 10 lakh in credits total. 8 winning teams. Certificate for all submitters. No cash this time (First Commit paid cash). | https://www.wemakedevs.org/aws/winter , https://www.wemakedevs.org/aws/winter/rules | high |
| Up to 10 students (grad 2027 or 2028) fast-tracked to Amazon interviews. Prize judging and interview shortlisting are separate. "Ten is a ceiling, not a promise." | https://www.wemakedevs.org/aws/winter/rules | high |
| Theme is open: "winter" per page, with six sample ideas. Local builds are scored with the same criteria as cloud builds. | https://www.wemakedevs.org/blogs/announcing-winter-hacks | high |
| Sample ideas WeMakeDevs itself published (so expect many entries on them): (1) a shareable "notice that knows when it's old" for college office hours, (2) a blanket-drive pickup board, (3) a gully cricket highlight reel from one over, (4) Suraksha adapted for grandparents in cold waves, (5) Beacon Night Shift as a fog-delay alert, (6) a winter safety game inspired by CampusEvac. The event page also lists Fog Mode, Shaadi Seating Solver, Secret Santa Sorted. | https://www.wemakedevs.org/blogs/announcing-winter-hacks , https://www.wemakedevs.org/aws/winter | high |
| Judges score only submitted material. A feature not in the video does not count. Scores not published. Video must show AWS. AI coding tools allowed but must be listed in the writeup. Project must be started after the hackathon opens. | https://www.wemakedevs.org/aws/winter/rules | high |
| WeMakeDevs ran a call for judges for Winter Hacks ("select the top 10 students"). Judges are not named. | https://x.com/WeMakeDevs/status/2128782833288429917 (snippet only) | low |
| Unrelated event with a similar name: "WinterHack 2026: Christmas & New Year Edition", San Francisco AWS Builder Loft, 18 Dec. Not part of this competition. | https://builder.aws.com/content/3HlRySejrZdlarJb4mQqSgZFKo8/winter-hack-christmas-new-year-edition | high |

---

## 2. Winter Hacks competitors seen

Result: **I found zero indexed Winter Hacks 2026 submissions.** The event is live and closes at midnight IST tonight, and Builder Center write-ups for First Commit and Environmental Hacks appeared only 1 to 10 days after those events closed. The public project gallery (`/aws/winter/projects`) returned 404 (not published yet). Searches of LinkedIn, X, dev.to, Hashnode and Builder Center turned up no entries. Confidence this is "not yet indexed" rather than "none exist": high.

Inference on the crowd: with 22,000+ registrations and First Commit's ratio (13,667 sign-ups gave 4,270 teams and 1,180 submissions, about 8.6% of sign-ups), expect roughly **1,500 to 2,000 submissions**. Confidence: low, extrapolation only.

Competitors most likely to be strong (inference from what WeMakeDevs published and past patterns):
- **Reskins of past winners**: Suraksha for cold waves, Beacon Night Shift for fog delays. WeMakeDevs named these on its own page, so many students will build them. A reskin will look derivative to judges who wrote the page.
- **Sample-idea entries**: blanket drive board, office-hours notice, cricket highlight reel, Shaadi seating, Secret Santa. Low differentiation, easy to build in 4 days.
- **Strong repeat builders**: the Environmental Hacks winners are solo or small teams who shipped deep CDK stacks (see section 3). If they return, they set the execution bar: 8 to 10+ AWS services, tests, ap-south-1, safety guardrails.
- Competitor project to watch as a style benchmark: **SchemeLearn** (solo, jobs and schemes discovery, OpenSearch, Strands Agents, Cedar, SAM, frontend on Vercel). It did not place at First Commit, so a plain "discovery platform" shape is not enough. https://builder.aws.com/content/3Jb4ViqmxOa2zhglI9SXuTyjdhv/bharat-builds-tour-project-schemelearn (high)

---

## 3. Winners of Bharat Builds Tour #01 (First Commit, 17-20 Sep 2026, Bengaluru)

Stats: 13,667 sign-ups, 4,270 teams, 1,180 submitted projects, 1,400+ at the in-person day. Ten students got Amazon fast-track. Source: https://www.wemakedevs.org/blogs/first-commit-hackathon-recap-and-whats-next (high)

Winners page: https://www.wemakedevs.org/aws/first-commit/projects (high)

| Place | Project | Team | Idea type | AWS depth | Notes |
|---|---|---|---|---|---|
| 1st, Ship It (Rs 2 lakh + $3,000) | **Suraksha**, agentic companion for an ageing parent | StarBugs, 3 students (Ramaiah Institute of Technology) | Care for someone other than the operator; voice in Hindi/Hinglish; family alerted only when needed | Very deep: Amplify, Cognito, API Gateway HTTP, Lambda containers (API, worker, escalation), Bedrock Nova 2 Lite tool-calling agent, Transcribe, Polly, DynamoDB single table, Cedar consent check on every tool call, EventBridge 1-min sweep, Step Functions escalation chain, CloudTrail, CloudWatch, Secrets Manager, CDK | Real hardware (Galaxy Watch + tablet). Writeup was candid about hard parts (Lambda concurrency limits on new accounts, IAM inference-profile ARN, CloudFormation dependency cycle). Design principle: "fail loudly rather than silently fall back", model kept out of policy. Has a YouTube demo and a live Amplify URL. |
| 2nd, Build It (Rs 1.5 lakh + $2,000) | **Beacon Night Shift**, on-call agent for 3 AM outages | Solo (team CoffeAndCode) | Developer pain, agent that reads logs, finds the cause, proposes one allowlisted fix, dry-runs, waits for human approval, can learn standing grants | Bedrock plus local/open-source (Build It track) | Solo winner. Human-in-the-loop safety is the hook. A lablab.ai page with the same project name exists for an AssemblyAI voice hackathon, so it may have been reused or evolved from earlier work (unverified, page returned HTTP 410). |
| 3rd, Best UI (Rs 1 lakh + $1,000) | **CampusEvac** | 3 BUILDS, 3 students | Browser two-player fire-drill game; one in first person in smoke, other guides from overhead; neither can finish alone | Not documented in sources found | Won on design and novelty, a game. Shows Best UI is a real route. |
| Runners-up ($1,000 each) | Magpie (AI finance workspace, VOXTON, 4), FreshTrace (Powerpuff Girls, 4), Expressive captions (Need sleep, 3), Factcade (AI ops copilot for factories, solo) | | | | Several are conventional "AI copilot" ideas. Placing as runner-up, not top 3. |

Other First Commit sources: Suraksha writeup https://builder.aws.com/content/3K6QreXLWTeYnxti5yYqH3ycr91/suraksha-an-agentic-companion-that-stays-quiet-until-it-matters ; winners post https://builder.aws.com/content/3K6LxdJtlqL9aB4rmjHJB0aMses/the-first-commit-of-our-hackathon-game-we-make-devs-aws-winners-of-ship-it-track ; demo https://youtu.be/XVr34XeXvlE ; live app https://suraksha.d2dqtm6sqego9a.amplifyapp.com/explore (all high).

---

## 4. Winners of Bharat Builds Tour #02 (Environmental Hacks, 8-11 Oct 2026, Delhi)

Winners and runners-up page (7 projects total): https://www.wemakedevs.org/aws/env/projects (high). Tracks: Air, Heat and Water, Waste and Energy. Prize per track winner: Rs 2 lakh + $2,000.

| Track | Project | Team | Idea | AWS depth | Notes |
|---|---|---|---|---|---|
| Air | **The Vayu Project** | Solo (Harsh Kumar) | One answer for one named place in Delhi's air: walk or stay in, mask, windows. Names the monitor, distance and age of reading. | CloudFront + S3, API Gateway HTTP with JWT authorizer, one Node 22 arm64 Lambda with schema validation, DynamoDB (cache, conditional-write daily caps), EventBridge Scheduler (about 7,200 monitors), Bedrock + Guardrails (Nova Micro rewords only, rules decide), Polly, Cognito, Secrets Manager, Parameter Store, CloudWatch, SNS, X-Ray, Step Functions alert loop, CDK TypeScript, ap-south-1 | 1,285 automated tests, CDK assertion tests for safety rules, every number labelled Live/Estimate/Measured, honesty over bravado, own ESP32 + SPS30 room sensor and a Rs 5,000 prototype cleaner. Public data: OpenAQ, Open-Meteo, NASA FIRMS. Repo https://github.com/hrsh-kr/the-vayu-project , live https://d3lmq1mze2gup3.cloudfront.net . Writeup https://builder.aws.com/content/3KZptnsls9p0kveqVHy6FGCWdWP/do-we-walk-to-school-today-one-answer-for-one-place-in-delhis-air-built-on-aws (high) |
| Heat and Water | **WristHeat** | Team SHER, 4 | Heat strain from a Galaxy Watch heart rate, GREEN/AMBER/RED to wearer and supervisor; "not a medical device" | API Gateway HTTP, 8 Lambdas (Python 3.12 arm64), 6 DynamoDB tables, Step Functions with task tokens (ack wait, recovery wait), EventBridge Scheduler, SNS + Polly (English and Hindi audio), Bedrock Nova Lite for incident reports with template fallback, Cognito, Secrets Manager, CloudWatch, Powertools, X-Ray, CDK, ap-south-1 | Wear OS app written by the team, real streaming every 5 s. The writeup says CloudFront and Bedrock were blocked on the new account during the event and the YouTube link was "to be added" at post time, yet it still won. https://builder.aws.com/content/3KYZIqiseHRSfzaBh86upmYBAU1/we-almost-got-bitten-by-a-snake-yet-the-hard-part-was-streaming-the-heart-rate (high) |
| Waste and Energy | **JunkSnap** | OpenCode, 3 | Photograph a waste dump, make it evidence, auto-draft a letter to the local body, MLA, MP; citations checked verbatim against official rules | S3 + KMS, SQS + DLQ, EKS Auto Mode with Pod Identity, Rekognition (moderation, blur faces and plates), Bedrock Nova Lite judge (Nova Pro fallback) chosen after testing on 224 photos, custom YOLO + SigLIP service, Amazon Location Service, DynamoDB, CloudFront, Amplify, Cognito, ECR, Secrets Manager, CloudFormation, ap-south-1 | Real pilot in Jodhpur (121 reports from 4 people, 114 passed checks), Android app, web app, demo video https://youtu.be/cdspylgoFm4 , repo https://github.com/Girish-Garg/JunkSnap . Used Claude Code (disclosed). https://builder.aws.com/content/3KYKuL3ODZDI9rlxQkSkAYgKkep/junksnap-snap-a-waste-dump-get-it-on-the-map-send-the-right-office-a-letter (high) |
| Runners-up | Dhuaan (smoke weather forecast), Teesri Shikayat (tripwire for dirty tap water), Quench (refill stations), ClearSky (paddy straw into income) | 1 to 4 each | | | Descriptions only as taglines. |

Environmental Hacks Builder Center entries seen but not winners (competitor pool quality reference): ReSpec, EcoLoop AI, EarthSync, AQUILOOP, EcoGuard (React dashboard with a "proposed" Bedrock architecture), ReLoop, Team .env (physical monitoring device), EcoEarn, Scrap Setu, CleanLoop, Terra, Waste2Watt, SmartSort, many Delhi-air apps (VayuRakshak, VayuSaathi, India Air Advisor, BreatheIQ, AirQ). Search listing: https://builder.aws.com/content/3KYOnysZvFIdFKe3tmHFBqNe7rQ/meeting-devs-wemakedevs-x-aws-environmental-hacks (medium). Note how many entries crowded the same air-quality idea; only the one with a distinct angle and depth won.

---

## 5. Other signals

- First Commit's recap tells participants: build a real problem you see, write up your choices, "what broke, what you would change". Source above. (high)
- Judging rule text on both prior pages: "A working feature counts for more than several unfinished ones." and "Execution: whether it works, not whether it's polished." https://www.wemakedevs.org/aws/first-commit , https://www.wemakedevs.org/aws/env (high)
- Winners page labels Suraksha as "the only winner built for someone other than the person operating the software" (recap). (high)
- Writeups by weaker entries often do not name AWS services at all (example Kabad Saathi, https://builder.aws.com/content/3JaVwqBMrvHDwbSEKP5IvqS2NPR/building-kabad-saathi-at-wemakedevs-hackathon) and did not place. (medium)
- I could not find Bharat Builds Tour winner coverage outside WeMakeDevs and Builder Center (no YourStory, LinkedIn or YouTube pieces surfaced). X and LinkedIn pages were blocked or not indexed, so social sentiment is not covered. (high for the gap)

---

## 6. Top 5 patterns of past winners

1. **A named human who is not the builder, with a concrete scenario.** Amma (Suraksha), the Delhi school-run decision (Vayu), wearer plus supervisor (WristHeat), a resident writing to the municipal office (JunkSnap). Judges cite "built for someone other than the operator" as a differentiator.
2. **Deep, well-explained AWS use in ap-south-1, wired to the idea.** Winners used 10 to 20 services: Lambda, API Gateway, DynamoDB, Step Functions, EventBridge, Bedrock, Cognito, Polly, Secrets Manager, CloudWatch/X-Ray, deployed with CDK. Step Functions escalation and Bedrock Nova Lite/Micro appear in three of four deployed winners. Cedar, Guardrails and Rekognition appear as policy and safety layers.
3. **Safety and honesty built into the design.** Cedar consent gate, rules decide while the model only rewords, estimates labelled, "not a medical device", human approval before action (Beacon), verbatim-quote checker (JunkSnap), template fallback when Bedrock is down. This is what makes agent ideas credible.
4. **Evidence that it really works.** A physical device or app (Galaxy Watch app, ESP32 sensor, Android APK), a real pilot (Jodhpur, 121 reports), tests (1,285), measured model choice (224 photos). This is the "Execution" criterion shown, not claimed.
5. **Visible build story plus public artifacts.** Builder Center blog with problems hit and fixes, a repo, a live URL and a YouTube video. Best UI is a separate route to win with a novel, playable concept (CampusEvac). Solo builders can win (Beacon, Vayu), so team size is not a blocker.

---

## So what (implications for our entry)

1. **Avoid the sample ideas and the Suraksha/Beacon reskins.** WeMakeDevs listed them publicly, so the judges will see dozens. Pick a distinct winter or festive scenario with a named person and a "who is not the operator" angle, ideally Indian-specific (fog, cold wave, Lohri/Pongal/Christmas/New Year, shaadi season, travel).
2. **Show depth on screen in the video.** The video must show AWS. Plan 10+ services in ap-south-1 deployed through CDK or SAM, with Step Functions plus Bedrock (Nova Lite or Micro) in the core flow, and show the console or architecture for a few seconds. Do not rely on the writeup, since features not in the video do not count.
3. **Prove execution, not just claim it.** Add a real data source (for example Open-Meteo, OpenAQ, IMD) or a real pilot, a test count, and a visible fallback path when Bedrock is unavailable. Winners disclosed that new accounts hit Bedrock and Lambda quota limits, so request quota and model access early and have a fallback.
4. **Write the honest build story.** Include problems hit, what we would change, safety guardrails and the AI tools used (required by the rules), and publish on Builder Center. It cost the winners nothing and recap text says it carries weight.
5. **Because we are on the last day, prioritise submit-ready over new features.** Expect roughly 1,500+ entries (inference). Place effort on the video (under 3:00, public or unlisted, opens signed out), a working live URL, and one polished flow. Treat Best-UI-style polish as a second route to a prize if the idea is not the deepest. Submit well before the midnight IST cutoff.

Gaps to be aware of: no Winter Hacks entries were visible, no named judges, no coverage from LinkedIn/X/YouTube beyond WeMakeDevs tweets, and winner description depth for CampusEvac, Magpie, FreshTrace and the Environmental runners-up is thin.

---

## Web scan (20 Dec, evening)

Scope: everything outside GitHub search. Timebox 20 min. Tools were a web search engine and a page fetcher that summarises pages, so figures are as reported from the cited URL. YouTube pages return only a title to the fetcher (no duration, no description), so I could not watch or time any video. No em or en dashes used.

### W0. What the scan could and could not reach

| Channel | Result | Confidence |
|---|---|---|
| WeMakeDevs event, rules and judges pages | No gallery or showcase. `/aws/winter/projects` is still 404. Only promise: "Top projects get a mention in the official WeMakeDevs wrap-up blog post." https://www.wemakedevs.org/aws/winter , https://www.wemakedevs.org/aws | high |
| YouTube | Only the organiser's promo, "AWS Winter Hacks 2026, Direct Amazon Interview + Rs 10 Lakh Prize Pool" https://www.youtube.com/watch?v=KTuNkzMZW6U . Search pages do not render for the fetcher, so entries titled "Winter Hacks" can exist and be invisible to me | medium |
| LinkedIn and X | Not indexed or blocked. Zero participant posts found | medium (gap, not absence) |
| dev.to, Hashnode, Medium | Zero Winter Hacks posts found | medium |
| AWS Builder Center | The only public write-up channel. I read the Dec 2026 article sitemap (https://builder.aws.com/sitemaps/articles/2026-12.xml, about 1.5M characters, 14 of 15 chunks scanned for winter, cold, newborn, neonat, asha, mother, baby, hypotherm, fog, frost, kohra, sardi, santa, blanket, festive, hack in the slug). About 10 Winter Hacks write-ups found, listed below. Slug-only filter, so entries with a vague title (for example "civic-snap-ai") are invisible unless named | medium |
| Newborn, maternal, ASHA, cold-wave health | **Nothing in the competition.** No Builder Center article, YouTube video or post matched. The nearest health item is VialFreeze (vaccine cold chain, below) | medium-high |

New fact: the Winter Hacks judges page names 39 judges, almost all working engineers (for example Amazon SDE II Sanket Dedhia, Netflix, Meta, Uber, Adobe, Microsoft, Qualcomm, Mastercard) plus a few founders and developer advocates. https://www.wemakedevs.org/aws/winter/judges (high). Inference: they skim READMEs and videos for engineering evidence (tests, IaC, honest limits), not for clinical depth.

### W1. Entries found outside GitHub search

"Not in our docs" means the name does not appear in competitors-github.md or JUDGE_SCORE.md. They may still sit inside the 448 repos.

| Entry | Link | Idea | AWS services shown | Video length | Why it could beat us (or not) | Confidence |
|---|---|---|---|---|---|---|
| **VialFreeze** (not in our docs) | https://builder.aws.com/content/3NhAaD76wqwZbzZOU0EBZ59w4Nn/vial-freeze-preventing-winter-vaccine-freeze-kill-in-india-using-serverless-thermodynamics-aws-strands-agents , live https://vialfreeze.amplify.app , repo https://github.com/Sreehari013/VialFreeze | Winter vaccine freeze-kill in the UIP cold chain: physics computes safe conditioning time for the 1.7 L carrier, health workers get the answer, a Strands agent only explains it, a Python hook overrides unsafe text, a DynamoDB condition blocks unsafe dispatch | Amplify, Lambda (Python 3.12, Function URL), Bedrock Nova Micro via Strands (8 s deterministic fallback), DynamoDB conditional lock, SNS, Polly Aditi (en-IN, hi-IN). Region ap-southeast-2. 24 pytest tests claimed | None in the article | **Closest health-worker, winter, India overlap.** Same safety stance as ours ("generative AI should explain physics, never override clinical safety"), a named frontline user, live URL. Weaker: no ASHA or newborn, no Step Functions or EventBridge, only Leh uses live weather (Shimla and Gorakhpur simulated), a Sydney region, no video seen | high on content, medium on rank |
| **Kohra** (Yashveer-dev, not in our docs) | https://builder.aws.com/content/3NjoRPole4E4wYtifE4vifd1XPj/why-minutes-left-strands-you-at-kanpur-central-building-kohra-on-aws-with-strands-cedar-and-dynamo-db , video https://youtu.be/zJ2b1CkQmYs , repo https://github.com/Yashveer-dev/kohra | Kanpur Central 2 AM connection call under fog: fog-slowed trains plus foot-overbridge crossing time, pre-stages the next train. Bilingual | EventBridge (15 min), Lambda arm64, DynamoDB TTL, Polly Kajal, Strands + Bedrock Nova Lite, Step Functions, CDK, 8 fail-closed Cedar policies. ap-south-1. pytest + moto + CDK assertions in CI | **2:53** (author's claim) | A full package: video, writeup, repo, CI, ap-south-1, honest "caught a flawed model" story (false survival optimism 34.5% to 4.7%). Loses on idea: fog and trains is the most crowded theme (10+ repos) and the user is a passenger, not a vulnerable person | high |
| **Kohra Relay** write-up | https://builder.aws.com/content/3NjrIbthLlPhNcdaFw9HMccjkEF/dont-let-a-stale-ping-cancel-a-fog-rescue-building-kohra-relay-on-serverless-aws-in-ap-south | Same entry as the kohrarelay repo already scored (30). A Builder Center write-up now exists (posted 20 Dec). Video still unknown | 12 services per repo | unknown | Adds the writeup the repo lacked. Still a fog entry | medium |
| **Sardi Sahayak** write-up | https://builder.aws.com/content/3Nhug59IxSkMSkeRpUJ0wdJWOtY/sardi-sahayak-a-winter-helpline-anyone-can-call-in-any-language , video https://youtu.be/KZB5JLIdRy4 | Winter helpline from any keypad phone, shelters, fog routes, family safety net for elders living alone, report a person sleeping outside | Transcribe, Translate, Comprehend, Polly, Location, Step Functions, SES, Cognito, DynamoDB, EventBridge, Lambda, API Gateway, Amplify. **No Bedrock** (access not granted), chat model is Gemini | not stated | Already row 10 in JUDGE_SCORE (35). Broad AWS list, live URL, video and write-up all present. Confirms Bedrock blocked is common on new accounts, so our disclosed fallback is not unusual | high |
| **Thermopulse** (not in our docs) | https://github.com/Avasyu-hub/Thermopulse | Nightly "which room goes dangerously cold tonight and what is the cheapest fix" for caregivers of elderly relatives. Refuses to advise on angithi homes (WHO 18 C threshold) | API Gateway, Lambda, DynamoDB x3, EventBridge Scheduler 19:00 IST, SNS, Amplify, SAM, Strands on Bedrock (wording only). ap-south-1 | None in README | **Closest in shape to Godi's nightly sweep** (a scheduled evening alert about cold, rules decide, model only phrases, explicit refusals). Elderly, not newborn. Spec-like README with acceptance tests, no video or URL at scan time | medium |
| **Frostline** (Shruti) | https://builder.aws.com/content/3NjfvFhnb3Kp6rtx5lmBLteenl0/building-frostline-cloud-powered-intelligence-for-resilient-communities | Winter water-pipe digital twin for high-altitude villages, synthetic network (note: a different repo, soham1105-tech/Frostline, is row 21 in our census) | Lambda, API Gateway, S3, CloudWatch, Amplify "proposed" | none | Not a threat: no video, repo or live URL, AWS only proposed | high |
| **WarmLink** (AviralNITW) | https://github.com/AviralNITW/WarmLink-Winter_Hack_Project_2026 | Blanket and clothing pickup board, race-safe claims | API Gateway, Lambda, Bedrock Nova Micro with fallback, DynamoDB, SAM. ap-south-1 | none (unchecked) | Blanket Run sample idea. No video, no tests, deploy unchecked | high |
| **WarmthLink AI**, **Secret Santa, Sorted**, "Two people claimed the last blanket" | https://builder.aws.com/content/3NiWPzZPeNS4oGpbANpHBb8febC/warmth-link-ai-winter-aid-coordination-community-support-platform , https://builder.aws.com/content/3NhA02TGE49VsHmbrAfefoklcKG/building-secret-santa-sorted-serverless-architecture-with-aws-sam-lambda-and-dynamo-db , https://builder.aws.com/content/3N0yB3twEuha1LG8YTOlcB3gYHy/two-people-claimed-the-last-blanket-who-gets-it | Sample-idea clones. WarmthLink hosts on Render and only mirrors to DynamoDB | DynamoDB, Amplify, API Gateway, Lambda, SAM | none | Not threats. Show how thin the average entry is | high |

Not competitors, do not confuse: "WinterHack 2026: Christmas and New Year Edition" (San Francisco Builder Loft, 18 Dec) https://builder.aws.com/content/3HlRySejrZdlarJb4mQqSgZFKo8/winter-hack-christmas-new-year-edition ; "Civic Snap AI" (labelled "AWS Winter League 2026", no video, Amplify only).

### W2. Newborn, maternal, ASHA: prior art a judge may know

None of these are in the competition. They matter because engineer judges may ask "how is this different".

| Item | Link | What it is | Confidence |
|---|---|---|---|
| MaatriSahayak | https://builder.aws.com/content/3AG8rSPutiXyXls7XZaC7tLepnP/aideas-finalist-maatrisahayak | AWS AIdeas finalist: an ASHA taps one button in a maternal emergency, the platform dispatches ambulances and alerts hospital and family. 15 serverless services. Different contest, emergencies not cold-night prevention | medium (search snippet) |
| BEMPU TempWatch | https://solve.mit.edu/solutions/19751 | A bracelet that alarms when a newborn is hypothermic. Hardware, per-baby, not a sweep that ranks which baby to visit first | high |
| ImTeCHO (Gujarat) | https://www.argusoft.com/documents/Mother-childcasestudy.pdf | ASHA phone app that flagged a hypothermic baby. Proves ASHAs already use phones for newborn danger signs | medium |
| Shishu Maapan (Wadhwani AI) | https://analyticsindiamag.com/ai-features/edge-ai-for-asha-workers-neonatal-care-in-rural-india-is-getting-a-tech-upgrade | Offline ASHA newborn growth estimate. Not temperature | medium |

Inference: Godi's wedge holds. Existing products measure one baby after danger exists (BEMPU) or handle the emergency after it happens (MaatriSahayak). Godi predicts the cold night and orders the visits before. Only VialFreeze shares the "frontline health worker plus winter" pairing.

### W3. What the strongest demo videos do (limited evidence, stated plainly)

I could not open any video (the fetcher returns only the title), so durations and hooks below come from the authors' own README and write-up claims, plus the rules. Confidence on style claims is low-medium. Treat as hypotheses to match, not facts about the footage.

| Observation | Source | Confidence |
|---|---|---|
| Length clusters at 2:53 to 3:00. Kohra 2:53, paala-pehredaar 2:57, shaadi-seating 2:53, Raat 3:00 (all author claims). The limit is "3:00 or less", so anything at exactly 3:00 risks a YouTube-processing or rounding miss | https://youtu.be/zJ2b1CkQmYs , JUDGE_SCORE.md rows 1-3, 11 | medium |
| Titles carry the event and the AWS claim: "Raat Rescue Ops: a cold-night rescue control room for Delhi, Winter Hacks on AWS" and "Paala Pehredaar | AWS Winter Hacks". Past winners used plain titles ("Suraksha - First Commit Hackathon Submission (Ship It Track Winners)", "JunkSnap Aws Demo"), so a title is not what wins | https://youtu.be/8S9RHk5p8I8 , https://youtu.be/6VoAYXVVOAU , https://www.youtube.com/watch?v=XVr34XeXvlE , https://www.youtube.com/watch?v=cdspylgoFm4 | high on titles |
| Raat's video was machine-assembled: headless screen recording, synthetic voiceover, ffmpeg. Clean pacing and captions beat a shaky screencast | competitors-github.md F1 | medium |
| Paala's strength is a zero-login "Judge mode" that triggers a real Step Functions run, so AWS is shown executing, not claimed | competitors-github.md F2 | medium |
| The rules say the video must SHOW AWS and judges score only submitted material. Naming services in a writeup alone does not count | https://www.wemakedevs.org/aws/winter/rules | high |
| Disclosed blockers did not stop past winners: WristHeat won Environmental Hacks after saying CloudFront and Bedrock were blocked on a new account and its YouTube link was "to be added" at post time. Three Winter Hacks rivals (Sardi Sahayak, garmahat, our own case) report Bedrock blocked | https://builder.aws.com/content/3KYZIqiseHRSfzaBh86upmYBAU1/we-almost-got-bitten-by-a-snake-yet-the-hard-part-was-streaming-the-heart-rate | high |

### What this means for Godi

1. **The web sweep found no newborn, maternal, ASHA or cold-wave-health entry.** Godi is still the only one we can see. The nearest is VialFreeze (winter vaccine carriers for health workers), which has a live URL and a similar "AI explains, rules decide" claim but no video, no ASHA or newborn angle, and no scheduler or Step Functions. If asked, our answer is: they protect vials, we protect babies, and ours escalates a RED case to a human who must acknowledge it.
2. **No public gallery exists yet, so we cannot see the other roughly 2,000 entries.** Builder Center write-ups are the only public trail and none of them looks stronger than the GitHub leaders. Our risk is unseen private repos, not these. Rank band stays 2nd to 6th, driven by chaar-minute, Raat and paala-pehredaar, with Kohra (Yashveer-dev) as the one new complete package (video 2:53, CI, Cedar, ap-south-1) but on a crowded fog idea.
3. **Judges are 39 working engineers.** Lead with evidence they can verify in seconds: the Step Functions execution going from waiting to SUCCEEDED, the X-Ray trace, the CI badge, test counts, and an honest Bedrock-blocked line. Do not rely on clinical vocabulary. Say "newborn too cold on a winter night" in plain words and keep the Hindi lines captioned.
4. **Bedrock being blocked is common (Sardi Sahayak, garmahat, WristHeat) and survivable.** Keep the on-screen honesty and the "rules decide RED, model only words it" framing. VialFreeze and Thermopulse use the same framing, so it will look familiar to judges. Our difference is that ours is already running on a schedule with a human-acknowledge loop.
5. **Match the length and the proof, beat the opening.** Land at 2:50 to 2:55, not 3:00. Title it with the event and the one-line claim (for example "Godi: which newborn to visit first on a cold night | Winter Hacks on AWS"). Put the video link and a thumbnail at the top of the README, then run a signed-out check on the repo, the video and the live URL before submitting.

### Top 5 threats (one line each)

1. **chaar-minute**: a 9-idea entry with 22 services and a live Hindi voice coach that becomes a 43 the moment its video lands.
2. **Raat-Rescue-Ops**: the most complete package (16 services, 144 tests, CI, scripted 3:00 video) on a cold-night people-in-danger theme close to ours.
3. **Kohra (Yashveer-dev)**: new to us, with a 2:53 video, a Builder Center write-up, CI and 8 Cedar policies, but on the crowded fog theme.
4. **paala-pehredaar**: a zero-login judge mode that runs a real Step Functions execution, with a 2:57 video.
5. **VialFreeze**: the only health-worker winter entry, with a live URL and the same "model explains, rules decide" safety stance, but no video seen and no newborn angle.

### 3 most useful lessons for our video

1. **Show AWS executing, not named.** Put the Step Functions graph (waiting to SUCCEEDED), the X-Ray map and the DynamoDB RED item on screen inside the first two minutes, as paala's judge mode and Kohra's Cedar and Step Functions do.
2. **Open on the human moment and finish at 2:50 to 2:55.** Rivals cluster at 2:53 to 3:00; a 2:54 cut leaves a safe margin and proves discipline. Hook within 15 seconds with the Hindi RED alert, then one stat and the one-line claim.
3. **Disclose the blocker on camera.** Past winners and three rivals survived "Bedrock blocked", so show the template chip once, say the rules decide RED either way, and move on.
