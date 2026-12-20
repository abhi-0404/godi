# Amazon bar for Godi: what an Amazon or AWS reviewer looks for, and where Godi stands

Written 20 Dec 2026. Part 1 is web research with URLs. Parts 2 and 3 were checked against the repo files (template.yaml, ci.yml, docs/, src/backend/, README.md, HANDOFF.md, AUDIT_LOG.md, TRUST_CONTRACT.md). Confidence is marked where it matters.

**Status update, evening of 20 Dec 2026.** The gap table in section 2 was first written before the trust layer and the Well-Architected fixes were deployed. It is now reconciled with `docs/AUDIT_LOG.md` cycle 2 (build `20d343d-trust`: 511 backend tests, 72 property tests, 147 of 147 live API tests, `/quality` live with 8 evals passing, X-Ray, the `godi-live` dashboard, 3 alarms, throttling, PITR, sweep DLQ, `NotifyAnm` retry, scoped Bedrock IAM, API access logs). The PR/FAQ, COE, runbook, ORR, ADR and Well-Architected documents named as "fixes" below now exist. Honest gaps that remain: no auth on `/checkin`, secrets in environment variables, alarms with no notification target, no gradual deploy, a single region, and Bedrock blocked.

## 1. The bar, in short

**Leadership Principles (LPs).** Amazon's own wording (https://atoz.amazon/en-us/discover/leadership-principles, high confidence):
- Customer Obsession: "Leaders start with the customer and work backwards."
- Ownership: "Leaders are owners. They think long term and don't sacrifice long-term value for short-term results." Never "that's not my job".
- Insist on the Highest Standards: "relentlessly high standards"; fix problems for good so defects do not move downstream.
- Frugality: "Accomplish more with less. Constraints breed resourcefulness."
- Dive Deep: "stay connected to the details, audit frequently"; question metrics when they conflict with anecdotes.
- Bias for Action: "Many decisions and actions are reversible and do not need extensive study." Calculated risk is welcome.
- Earn Trust: "listen attentively, speak candidly"; critique yourself publicly, even when uncomfortable.
- Are Right, A Lot: good judgment, and "actively seek out differing views to test their own beliefs".
Plain-language gloss: https://www.aboutamazon.com/md/news/workplace/what-do-each-of-amazons-leadership-principles-really-mean ("picking through the layers to get to the root cause of a problem" for Dive Deep).

**How interviewers probe LPs.** Amazon's SDE prep page (https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-topics) says almost nothing on LPs, only that coding and system design are tested (medium confidence that this is all it says). Third-party prep sites (https://www.tryexponent.com/guides/amazon-software-development-engineer-interview, https://interviewing.io/guides/amazon-leadership-principles, https://www.levels.fyi/blog/amazon-leadership-principles.html) agree on these points (medium confidence, secondary sources):
- Each interviewer in the loop is assigned specific LPs and digs 2 or 3 levels down with follow-ups. Expect "what exactly did YOU do", "what was the number", "what would you do differently".
- Answers are expected in STAR form with real metrics.
- Dive Deep and Bias for Action are described as "friendly foes". Strong candidates name the trade-off (we moved fast, and here is what we measured to stay safe).
- Technical rounds are also scored on LPs such as Dive Deep and Invent and Simplify.
I found no authoritative source on how a project deep dive is run, so treat that part as inference.

**Working Backwards and PR/FAQ.** An AWS re:Invent deck (https://d1.awsstatic.com/events/reinvent/2020/Working_Backwards_Amazons_approach_to_innovation_INO206.pdf) lists the press release parts: headline, date and summary, customer problem, solution, leader quote, customer experience, customer testimonial, call to action. The press release is under one page, jargon free and customer facing. The FAQ has an external half (customer questions) and an internal half (hard decision questions: cost, risk, why now). Include the hard questions. A good PR/FAQ ends in proceed, reshape or stop (https://documentdrivendx.github.io/helix/research/amazon-working-backwards-prfaq/, medium confidence, summaries of Amazon material, not Amazon's internal template).

**Well-Architected.** Six pillars: operational excellence, security, reliability, performance efficiency, cost optimization, sustainability (https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html, high confidence). The Framework page (last updated 16 Nov 2026, https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html) stresses "mechanisms that verify standards are being met without requiring manual oversight", infrastructure as code, lightweight architecture decision records (ADRs), and reviews at milestones as "constructive conversations, not audits".
- Serverless Applications Lens (https://docs.aws.amazon.com/wellarchitected/latest/serverless-applications-lens/welcome.html): the page I could open is only an intro. I did not retrieve the pillar by pillar practices, so the serverless items in the gap table (throttling, DLQ, tracing, alarms) are from general Well-Architected knowledge (medium confidence).
- Generative AI Lens (published 19 Nov 2025, https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html): operational excellence = "consistent model output quality", traceability; security = "mitigate risks of harmful outputs and excessive agency"; reliability = "handle failures gracefully", observability, versioned artifacts. Responsible AI page (https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/responsible-ai.html) names eight dimensions: fairness, explainability, privacy and security, safety, controllability, veracity and robustness, governance, transparency. Safety = "content filtering, output validation, and clear escalation paths". Controllability = "clear procedures for adjusting or disabling AI systems... keeping human oversight effective". Veracity = "testing frameworks that challenge their systems with diverse inputs, monitoring accuracy across different scenarios". Transparency = be open about "capabilities and limitations".

**Operational practices.**
- ORR (https://docs.aws.amazon.com/wellarchitected/latest/operational-readiness-reviews/wa-operational-readiness-reviews.html, published 30 Jun 2022): AWS built the ORR to "distill the learnings from AWS operational incidents into curated questions"; teams self-assess through the whole lifecycle; the goal is "shorter, fewer, and smaller incidents". It sits on top of the COE loop.
- COE (https://aws.amazon.com/blogs/mt/creating-a-correction-of-errors-document/, re:Invent ARC308 https://d1.awsstatic.com/events/Summits/reinvent2022/ARC308_Improving-resiliency-with-the-correction-of-error-process.pdf): sections are Summary, Impact, Timeline, Metrics, Event questions, 5 Whys, Action items, Related items. Blame-free: ask "why", not "who". Plan a fix for every why, not only the last (REL12-BP02, https://docs.aws.amazon.com/wellarchitected/latest/framework/rel_testing_resiliency_rca_resiliency.html).
- Runbooks (OPS07-BP03, routine, well-understood events) and playbooks (OPS07-BP04, investigations of poorly understood issues), both under operational readiness (https://docs.aws.amazon.com/wellarchitected/latest/framework/ops05.html). ORR itself is OPS05-BP04.
- Safe deployments (Amazon Builders' Library, https://builder.aws.com/content/3ErTKQOTKc5NIw031UePBPxTQ6I/automating-safe-hands-off-deployments, high confidence): alpha/beta/gamma then prod; one-box first (at most about 10% of traffic) with automatic rollback; continuous canary tests; bake time (about 1 hour after one-box); a high-severity aggregate alarm triggers automatic rollback and blocks new deploys while active; unit tests mock dependencies, integration tests hit real pre-prod.
- CloudWatch Synthetics (https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Synthetics_Canaries.html): canaries are scripts (Node, Python or Java) that follow the customer's route on a schedule, as often as once a minute, "discover issues before your customers do", available in all commercial regions (so ap-south-1). I did not verify pricing.

**What AWS says it rewards in its own contests.** AIdeas winners page (https://builder.aws.com/content/3D5gTWIjP2zvKncBZBCs849xRqn/aws-aideas-competition-meet-the-winners): "Every app on this list was built with Kiro and AWS Free Tier", "Builders solving real problems"; the expert panel scored "technical innovation, implementation quality, market impact, global scalability". The "what we learned" post (https://builder.aws.com/content/3ENRpw4hTbOO3ZzgckFPQ0b5snU/10000-aideas-what-we-learned) says strong entries tackled "healthcare access, agricultural resilience, education equity, and disaster response, often for underserved communities", and that AWS "plans to strengthen technical checks on finalist claims before naming winners". Inference: claims are verified, so an honest status table is an asset, and an unproven claim is a liability. I found no quotes from named judges or advocates on specific winning projects (a real gap in the sources).

## 2. Gap table (Godi vs the bar)

Status: yes, partial, no. Fix = cheapest concrete step an agent can do tonight in under 30 min. "Docs" means no AWS change. Anything that redeploys is flagged, because JUDGE_SCORE.md says to avoid redeploys after the dress rehearsal.

| Practice | Godi today (evidence) | Status | Cheapest fix tonight |
|---|---|---|---|
| Working Backwards PR/FAQ | No `PRFAQ.md`. Pieces exist: README "The problem" (Sunita, Meena, 19% vs 3%), `demo/judge-faq.md`, `docs/idea.md` | partial | Write `docs/PRFAQ.md`: 1 page press release (headline, Sunita and Meena as the customer story, ASHA quote is fictional so label it, how to start) plus 6 external and 6 internal FAQs (why not WhatsApp, cost per mother, what if Bedrock is down, what stops a false GREEN, who owns clinical review, why not a bracelet). Only facts already in README and evidence.md. 25 min |
| COE (correction of error) | No COE docs. Real incidents are only scattered in HANDOFF and AUDIT_LOG | no | Write `docs/COE.md` with 2 blame-free COEs in the AWS format: (1) Bedrock "Operation not allowed" on a new account (impact, timeline, 5 whys, actions: template fallback, `coaching_source` field, support case 179776726100210); (2) Amplify 404 on assets from backslash zip paths (fix: Python zipfile). Optional 3rd: voice parser held-out 75% with 3 missed RED. 25 min |
| Runbook and playbooks | Deploy steps in README and HANDOFF only. No incident procedures | partial | `docs/RUNBOOK.md`: runbooks (re-seed, backfill, redeploy frontend zip, redeploy SAM, rotate admin key and bot token, delete IAM user) and playbooks (alarm `godi-api-5xx` fired, `godi-escalation-failed` fired, Telegram not arriving, Bedrock blocked, forecast API down, Step Functions stuck waiting). Each: symptom, check, fix, who. Use existing resource names. 25 min |
| Operational readiness review (ORR) | None | no | `docs/ORR.md`: self-assessment checklist (about 25 items) over the 6 pillars, Serverless and GenAI lens, with an honest yes/partial/no and evidence link per row and a risk register for the "no" rows. Can reuse this table. 25 min |
| Well-Architected pillar mapping | README has a service table but no pillar view | no | Add a short "Well-Architected self-review" section (in ORR.md or README): one line per pillar with the real mechanism (e.g. cost: PAY_PER_REQUEST, arm64, 7-day S3 expiry, Rs 22 per mother; reliability: Step Functions timeout catch to ANM, template fallback; security: S3 public access blocked, CORS pinned to Amplify, NoEcho params). Mark gaps. 15 min |
| GenAI Lens: responsible AI, evaluation, guardrails | Strong: AI never sets status; missing answer is YELLOW; custom coaching guardrail with 30/30 adversarial and held-out 4/12 disclosed; `coaching_source`; held-out evals; 86/86 triage, 7,776-combo sweep. No Bedrock Guardrails resource. TRUST_CONTRACT (explanation, confidence, `/quality`) is a plan: my search found no `/quality` route in `godi/api.py` and no `godi/quality.py` or calibration eval, so it may still be in progress | partial | Add a "Responsible AI" table to ORR.md or evidence.md mapping Godi to the 8 dimensions (safety, controllability, veracity, transparency, explainability; say fairness and privacy are not evidenced). Do NOT mention calibration or `/quality` as built until a run shows it. 15 min |
| Observability: dashboard and EMF metrics | `GodiDashboard` (godi-live), EMF via `godi/metrics.py`, JSON logs, Tracing Active on functions and the state machine | yes | Screenshot the dashboard for README or video. 5 min |
| Alarms with actions | Two alarms (`godi-api-5xx`, `godi-escalation-failed`) but no AlarmActions or SNS topic, so nobody is paged | partial | Add an SNS topic with an email parameter and `AlarmActions` (tiny template change, needs a redeploy and email confirmation; SNS email is effectively free at this volume). Flag: do after the video. Tonight: document it as an ORR risk with the exact diff |
| Synthetic monitoring or canary | `tests_live/` exists (live API tests) but nothing runs them on a schedule | partial | Add `.github/workflows/smoke.yml` with a cron (for example every 30 min) that calls `/health`, `/tonight` and `/quality` (if live). Free, no AWS change, and it proves a "mechanism". Name CloudWatch Synthetics as the production choice (all commercial regions; pricing unverified). 20 min |
| Deployment safety (gradual deploy, rollback) | `sam deploy` by hand. No `DeploymentPreference`, no aliases | no | Tonight: document the rollback in RUNBOOK (redeploy previous git sha through the `GitSha` parameter, CloudFormation rolls back failed updates). After the video: `AutoPublishAlias: live` plus `DeploymentPreference: Canary10Percent5Minutes` with the two alarms as hooks. Do not change tonight |
| CI mechanism | `.github/workflows/ci.yml` (pytest, frontend build) exists, README has the badge. HANDOFF says it has not run on GitHub yet, and the repo was private at the last check | partial | After push: confirm a green run. Add `sam validate --lint` and a secret scan step (about 10 min). A red or never-run badge is worse than none |
| Test depth | 387 backend tests, offline evals, exhaustive 7,776-combination sweep, live RED rehearsal in AUDIT_LOG. No frontend tests beyond `check:mock`, no load test | partial | State this honestly in ORR.md. Optional: record one k6 or hey run against `/health` (5 min) |
| Throttling and abuse limits | None on the HTTP API stage. `/admin/*` is protected only if `AdminKey` is set (default empty in the template) | partial | Document in ORR as a risk. Later: `DefaultRouteSettings` throttling in the template. Check the live stack has `AdminKey` set (the README deploy steps use it) |
| Failure handling for async paths | Step Functions catch with escalation to ANM. No DLQ or retry policy on the scheduled sweep Lambda | partial | Document. Later: an EventBridge Scheduler retry policy and DLQ for the sweep |
| IAM least privilege | Table and bucket scoped by SAM policies. `polly:*`, `transcribe:*`, Bedrock and `states:SendTask*` use `Resource: '*'` | partial | One paragraph in ORR.md saying why (task-token and Polly APIs have limited resource scoping; confirm before claiming) plus the S3 CORS `*` demo-only note already in the template |
| Cost: budget and tags | Budget `godi-10usd` exists (console, per HANDOFF), not in IaC. No resource tags | partial | Add `Tags` under SAM `Globals` (tiny, redeploy later) and put the budget in ORR. Cost per mother (about Rs 22) is already a strong Frugality fact |
| ADRs (decision records) | Decisions are spread over architecture.md and evidence.md | partial | `docs/ADR.md` with 5 short records: single-table DynamoDB, rules engine decides (AI never), template fallback for Bedrock, async Transcribe poll, Telegram as the demo channel. 15 min |
| Repo hygiene | No LICENSE, no SECURITY.md. The repo was private at the last check. Git history was 8 commits, all 17 Dec (JUDGE_SCORE.md) | no | Ask Abhishek for "commit, push, make public". Add MIT LICENSE and a short SECURITY.md (fictional data, how to report). Make small, true commits for the 20 Dec work. Do not rewrite history |
| Honest limitations | README "Limitations" and "Build status" tables with Blocked and Not built rows | yes | None. This is the strongest Earn Trust asset |

## 3. How to talk about Godi in an Amazon interview

Use STAR (Situation, Task, Action, Result). Every fact below is in the repo files named. "Do not say" lines are claims the repo cannot support today.

**1. Customer Obsession (Working Backwards).**
- Start from one person: Sunita, 22, 9-day-old daughter at 1.8 kg, 4C night, ASHA Meena has 25 newborns and the next visit is 5 days away (README). Both are fictional, say so.
- Backwards from her: three taps or one spoken sentence, Hindi Polly voice, a 108 button, a RED goes to a human on Telegram, and the ASHA sees a ranked list instead of 25 equal names.
- Evidence it was designed from the customer: cited numbers (19% of newborns cold at home in winter vs 3% in summer; 46% of newborn deaths at home) and the "Limitations" admission that mothers without smartphones are not reached.
- Do not say: tested with real users. Nothing was.

**2. Dive Deep.**
- Held-out evaluation: the voice parser scored 96.8% on 125 replies it was tuned on but only 75.0% on 20 fresh replies, and caught 7 of 11 danger signs with 3 missed RED and 0 unsafe GREEN (README, evidence.md). The guardrail caught 30 of 30 tuned adversarial outputs but only 4 of 12 held-out at first. "I questioned my own metric because the number that looked good was the one I tuned on."
- Forecast backtest over 640 nights in 5 cold-belt locations: night-minimum error 0.8C and 1.4C, forecast ran about 1.3C too warm in the January 2024 cold wave, so the alert threshold is 12C (2C margin), catching 99% and 96% of cold nights. Disclose that the margin was tuned on the same two winters.
- 7,776-combination exhaustive sweep of triage answers, 0 violations.
- Do not say: "calibration eval" as built. TRUST_CONTRACT.md defines it (`voice_calibration`) but I found no code or result file for it. Say it only after a run shows it.

**3. Insist on the Highest Standards.**
- Safe-failure design: the AI never sets the status, a missing answer is YELLOW never GREEN, an unanswered lethargy question is never read as "no" (reviewer finding fixed, HANDOFF), every RED goes to a human, text that fails the guardrail is replaced by a fixed Hindi template.
- 387 backend tests, an offline eval suite that re-runs in CI, and a live dress rehearsal logged in AUDIT_LOG (real RED, Step Functions RUNNING then SUCCEEDED after the visit).
- A bar you set and kept: 0 unsafe GREEN and 0 missed RED on 86 of 86 scenarios.

**4. Earn Trust.**
- Bedrock is blocked on the new account ("Operation not allowed", all models and regions). Godi labels it: `coaching_source` is `template` or `bedrock`, a chip on the card shows it, the README has a Blocked row, and the plan for the video shows it on purpose (JUDGE_SCORE). A support case is open (179776726100210).
- The README states it is not a medical device, no paediatrician reviewed the rules, risk weights are hand-set, the cost figure is an estimate from list prices, and the live Bedrock safety run has not been done.
- AWS itself says it will "strengthen technical checks on finalist claims" (sources above), so honest status is the safer position.

**5. Frugality.**
- About Rs 22 per mother per winter (10 check-ins, estimate from list prices) against Rs 95 for call-centre follow-up and Rs 2,499 for a bracelet (architecture.md, README).
- Pay-per-request DynamoDB, arm64 Lambda with no pip dependencies (boto3 from the runtime), S3 audio expiring in 7 days, audio cached by text so identical coaching is synthesized once, a $10 budget alarm, no always-on compute.
- Tradeoff to name: Telegram instead of WhatsApp for the demo, because production delivery would add about $0.10 per mother (architecture.md assumption).

**6. Ownership and Bias for Action (use together, name the tension).**
- One person owned the whole path: forecast, rules, AWS stack in a single SAM template, frontend, CI, evals, deploy, the AWS support case and the budget (HANDOFF).
- Built and deployed in the 4-day window. When Bedrock blocked, it did not stall: the template coach shipped, the response says which one ran, and Bedrock switches on by itself if access arrives. Decision was reversible, which is Amazon's own test for acting fast.
- Ownership beyond the demo: the HANDOFF reminds to delete the IAM user and the access-key CSV after the event.
- If asked "what would you do next": COE and runbook for the two incidents, alarm actions to SNS, a canary, `DeploymentPreference`, clinician review, a district pilot. Say these are not done yet.

**Also usable: Are Right, A Lot.** The alert margin and parser fixes came from measured misses, and the README labels which numbers are optimistic. Good for "tell me about a time you were wrong": the first guardrail caught only 4 of 12 held-out adversarial outputs.

## 4. Caveats on this research

- LP wording is from Amazon's own pages. How interviewers probe a project is from third-party prep sites only (secondary, medium confidence).
- Serverless Lens detail was not retrievable. The GenAI Lens and Responsible AI pages were read directly.
- No named AWS judge or advocate quote on a recent winner was found. The inference about honesty and real-world impact rests on the AIdeas pages.
- CloudWatch Synthetics pricing and free tier were not checked.
- Repo state was read from files only. I did not run tests, open the live app or call AWS. JUDGE_SCORE.md and HANDOFF.md are the source for the private repo, commit history and CI-not-yet-run facts, and those may have changed.
