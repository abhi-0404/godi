# Godi: pre-judging panel score (20 Dec 2026, about 19:15 IST)

## Method and limits

- **Field.** About 25,800 people registered. We estimate 2,000-2,500 submissions. Many of them will not show up in a GitHub search (private until the deadline, odd names, no "winter hacks" in the README).
- **What we read.** A GitHub search found 448 repos created since 17 Dec 2026 that match Winter Hacks searches. Each one got an automatic evidence score: AWS services named in the README, a YouTube link, a live AWS URL, a stated test count and CI. That score is only a keyword count. We then read the READMEs of the top 35 by evidence score, plus every repo whose README mentions newborns, ASHA, neonatal care, hypothermia or kangaroo care.
- **What we did not do.** We opened no apps and watched no videos. Every score below comes from README evidence only, the same way a judge skims. A competitor gets Video 3 when its README has no real video link. Placeholder text such as "add YouTube link" or "link added at submission" counts as no link, even where the keyword heuristic said yes (Milkar, DawnReady, chaar-minute, KUHASA, fog-mode).
- **Overlap check.** No other repo among the 448 builds anything for newborns, ASHAs or cold-night newborn care. The closest health entries are chaar-minute (cardiac arrest and CPR), pasli (a child's breathing rate during a cough) and Hearth (a symptom checker, built for a different hackathon). Godi's idea is unique in what we could see.
- **Tie-break.** Equal sums are ordered by the judging order: idea first, then AWS, design, execution and video.

## Leaderboard (README evidence only, 1-10 per criterion)

| Rank | Entry | Idea | AWS | Design | Exec | Video | Sum | Evidence in one line |
|---|---|---|---|---|---|---|---|---|
| 1 | [Raat-Rescue-Ops](https://github.com/akshat333-debug/Raat-Rescue-Ops) | 7 | 9 | 7 | 8 | 8 | 39 | Delhi cold-night rescue, 16 services, 144 tests, CI, live app, 3:00 narrated video |
| 2 | [secret-santa-game](https://github.com/agneay/secret-santa-game) | 7 | 8 | 8 | 8 | 8 | 39 | Fun and festive multiplayer game, CDK across 4 accounts and 3 Regions, 166 tests, judges' guide, 3-minute video |
| 3 | [paala-pehredaar](https://github.com/ADITYASINGH1206/paala-pehredaar) | 6 | 9 | 8 | 8 | 8 | 39 | Frost guard with Step Functions task tokens, Guardrail, Cedar and X-Ray, judge mode, 2:57 video. Frost is a crowded idea (6+ repos) |
| 4 | [chaar-minute](https://github.com/souvikDevloper/chaar-minute) | 9 | 9 | 8 | 9 | 3 | 38 | Winter cardiac arrest: walking-time CPR neighbour plus a Hindi voice coach (Nova Sonic), measured real SOS times, /judge mode, CI. Video "added at submission": **projected 43 with it** |
| 5 | [sangram](https://github.com/yashraghav25/sangram) | 7 | 8 | 7 | 8 | 8 | 38 | Pavement to shelter bed in Delhi, SAM, Step Functions, Location, 216 tests, Hindi and English toggle, video |
| 6 | [PoshanPass](https://github.com/Vivan-Tejani/winter-hacks-elitehackers) | 8 | 7 | 8 | 7 | 7 | 37 | Mid-day meal grain passes when a cold wave shuts school, cited rules, Textract and Polly, 2-minute video |
| 7 | [frost-alert](https://github.com/gogul098/frost-alert) | 6 | 7 | 8 | 8 | 8 | 37 | Frost calls scored every morning, "the wall" of 6,780 backtested evenings, CI, video. No Bedrock |
| 8 | [pasli](https://github.com/vivekyarra/pasli) | 8 | 6 | 7 | 7 | 8 | 36 | Contactless breath counter for a sleeping child with a cough, 45 tests, video. AWS depth unclear |
| 9 | **Godi (as of now)** | 9 | 8 | 8 | 7 | 3 | 35 | Only newborn-cold entry, Step Functions RED escalation, X-Ray, 511 tests, CI, trust page. **Private repo and no video, so as of now it cannot be judged** |
| 10 | [SardiSahayak](https://github.com/AdithyaPrasad-pro/SardiSahayak) | 7 | 7 | 7 | 6 | 8 | 35 | Winter helpline in any language plus an elderly safety net. The chat model is Gemini, not AWS. Builder Center writeup, video |
| 11 | [shaadi-seating-solver](https://github.com/01dhruvtripathi/shaadi-seating-solver) | 7 | 7 | 7 | 7 | 7 | 35 | Winter wedding seating for 400 guests, Step Functions, judge fast path, 2:53 video |
| 12 | [band-kamra](https://github.com/AnshulModi007/band-kamra) | 7 | 6 | 6 | 7 | 7 | 33 | Carbon monoxide alerts for angithi users, live bot, 46 tests, video |
| 13 | [relief-ledger](https://github.com/azlanabyssal-cloud/relief-ledger) | 5 | 5 | 7 | 8 | 7 | 32 | Blanket Run sample brief done cleanly, 113 tests, CI, 1:45 video. Only one Lambda and DynamoDB |
| 14 | [paala (Rusheel86)](https://github.com/Rusheel86/paala) | 6 | 7 | 6 | 6 | 7 | 32 | Frost warnings by phone call, PRFAQ, phone simulator, video |
| 15 | [sardi-saathi (YashAG17)](https://github.com/YashAG17/sardi-saathi) | 6 | 7 | 6 | 6 | 7 | 32 | A board of winter needs, Bedrock checks reports, 48 tests, video |
| 16 | [the-real-santa](https://github.com/RoshanXus/the-real-santa) | 7 | 7 | 7 | 7 | 3 | 31 | Post-festive gift swap with deposits, Rekognition, live app, no video |
| 17 | [potluck-pledge](https://github.com/Achyuth777/potluck-pledge) | 6 | 5 | 7 | 6 | 7 | 31 | One-link potluck claims, no double claims, small and clean, video |
| 18 | [WinterAid](https://github.com/Yash-kitcoek/Winter-Hacks) | 5 | 6 | 6 | 7 | 7 | 31 | Blanket Run relief coordination, 34 tests, honest status, video |
| 19 | [fogmesh](https://github.com/Rember-toko/fogmesh) | 5 | 6 | 7 | 6 | 7 | 31 | Crowd-sensed fog twin (a crowded fog theme), video |
| 20 | [cleartail](https://github.com/Shanu-Kumawat/cleartail) | 5 | 9 | 5 | 9 | 3 | 31 | Fog flight cascades, Cedar, X-Ray, 494 tests, live smoke. No video |
| 21 | [overcast-xi](https://github.com/khamirdesai/overcast-xi) | 5 | 9 | 5 | 8 | 3 | 30 | 19 services and 10 Cedar policies for cricket practice calls. Badge-heavy, no video |
| (proj.) | **Godi (video up, repo public)** | 9 | 8 | 8 | 8 | 8 | **41** | Would be 1st in this table today, and 2nd once chaar-minute adds its video (43) |

Other strong-ish entries just below the cut, all with no video in the README: Milkar 28, DawnReady 29, andaaz-se 30, Dadipedia 30, kohrarelay 29, pala-alert 29, garmahat 28, KUHASA 26.

## Godi: two scores

| Criterion | (a) Now: no video, private repo | (b) Projected: 2:54 video up, repo public |
|---|---|---|
| Idea and impact | 9: the only newborn-cold entry among 448, a named user, sourced numbers (19% of newborns cold at home in winter against 3% in summer) | 9: the same |
| Built on AWS | 8: one SAM stack, EventBridge 18:00 sweep, Step Functions waitForTaskToken RED escalation, Polly hi-IN, X-Ray active. Bedrock is blocked and shown honestly | 8, or 9 if the console cut shows the Step Functions graph going from waiting to SUCCEEDED plus a 3-second X-Ray trace map |
| Design and usability | 8: three taps or one sentence, English and Hindi toggle, confidence chips, why-panels, /quality page | 8: needs English captions over the Hindi screens |
| Execution | 7: 511 backend tests, CI green, live RED rehearsal SUCCEEDED at 18:53, live suite 147/147. A judge cannot see any of it (the repo is private). The 17 Dec history includes one 14,808-line commit | 8: public repo, 19 commits (8 on 17 Dec, 11 on 20 Dec), CI badge green |
| Demo video | 3 (nothing recorded) | 8 if the hook lands in 15 seconds and every AWS claim is shown on a console |
| **Sum** | **35, and ineligible as is** | **41** |
| Recruiter signal | 8: owns the honesty (held-out numbers, Bedrock fallback named), a trust contract, ORR and COE docs | 9: once public, the trust layer and the evidence docs read like an Amazon working-backwards owner |

## Rank estimate

- **Now (as is):** cannot be ranked. A private repo with no video fails the submission requirements. If we ignore that, README evidence puts Godi about 9th in what we can see.
- **Projected (video uploaded, repo public, form submitted):** 1st-2nd among the 448 visible repos, with chaar-minute the main threat. Raat-Rescue-Ops, secret-santa-game and paala-pehredaar are close behind. The roughly 1,500-2,000 submissions we cannot see probably hold another 2-5 entries at this level, so the realistic band is **2nd to 6th**.
- **Probabilities (projected):** top 8 about 65%, top 3 about 35%, 1st about 15%. Up from 60/25/12 at 17:45, because CI, X-Ray, the trust layer, the EN/HI toggle and 20 Dec commits now exist. What holds it back: Bedrock is blocked, the history starts with a large dump commit, and the video is not yet proven.
- **What decides 1st against chaar-minute:** both have a 9 idea. chaar-minute has a live Bedrock voice coach and measured real-world times. Godi needs a cleaner, more emotional video and visibly honest AWS proof to win on Video and tie on AWS.

## Changes that most raise Godi's rank before 23:59 IST tonight (video first, about 3 h total)

| # | Change | Time | Expected gain | Done when |
|---|---|---|---|---|
| 1 | **Record, edit and upload the 2:54 video** from demo/video-script.md. Open on the phone buzzing with the Hindi RED alert, give the one-liner by second 15, show the console sequence. Upload as unlisted YouTube. | 120 min | Video 3 to 8 (+5). Moves Godi from unjudgeable or 9th to about 2nd | The link plays in a signed-out window, runs 3:00 or less, and the captions are on |
| 2 | **Make the repo public** after a final secrets grep (no .env, keys or account IDs). Abhishek gives the order himself. | 10 min | Eligibility (without it the score is 0), Execution 7 to 8 | Signed-out `api.github.com/repos/abhi-0404/godi` returns 200 |
| 3 | **Show X-Ray and the Step Functions graph on camera**, inside the existing 1:48-2:20 console cut: the trace map 3 s, the execution graph going from waiting to SUCCEEDED 5 s. No new build. | 0-10 min (done while recording) | AWS 8 to 9 (+1) | Both shots are in the final cut and match template.yaml |
| 4 | **Put the video above the fold**: replace `VIDEO_LINK_TBD` in the README with a thumbnail link, and put the same link into demo/writeup.md. One small commit. | 10 min | Video and Execution +0.5: a judge finds it in 5 seconds | Signed out, the README shows the thumbnail first and it plays |
| 5 | **Burn in English captions** from demo/captions.srt, glossing every Hindi line on screen | 15 min | Design +0.5, Video +0.5 for non-Hindi judges | The exported MP4 shows captions on every Hindi line |
| 6 | **Submit the form by 22:00 IST**: repo link, video link, and the writeup (problem, build, where AWS fits, AI tools used). Then open every link signed out. | 20 min | Protects every point above | The confirmation is saved and all 3 links open signed out |

Do not do tonight: new features or services, more Bedrock retries (the 18:55 retry failed in every region and profile), rewriting or squashing history, a UI redesign, or a redeploy after the rehearsal unless it is tested again.

---

## Previous score (17:45)


Basis: Winter Hacks RULES.md and SUBMISSION_CHECKLIST.md only. We scored only what we saw: the docs, the repo, git history and live GETs against the API. We read the frontend source but did not see it rendered, and the video does not exist yet. Competitor scores rest only on README evidence in docs/competitors-github.md: none of their apps or videos were opened.

What we checked ourselves at 17:50 IST:
- API `/health`, `/tonight`, `/district` and `/alerts` all return 200 in 0.3-1.2 s. The real forecast for tonight is 8.5C with `cold_night: true` and 122 ensemble members (2 of 3 models say cold).
- Amplify `/` and `/asha` return 200.
- GitHub `abhi-0404/godi` returns **404 signed out**, so the repo is still private.
- Git history has **8 commits, all on 17 Dec between 15:49 and 16:47**. One of them adds 14,808 lines. Nothing is committed for 18-20 Dec. README, api.py (CORS), template.yaml and HANDOFF have uncommitted changes.
- There is no CI and no frontend tests. We did not run the backend tests (387 claimed).

### 1. Score table (1-10)

| Entry | Idea and impact | Built on AWS | Design and usability | Execution | Demo video | Sum |
|---|---|---|---|---|---|---|
| **Godi** | **9** Only newborn-cold entry seen. Named mother, cited stats, clear payer. Not "fun", but it fits winter exactly. | **8** 10 services in one SAM stack, with Step Functions waitForTaskToken and EventBridge 18:00 IST. Bedrock blocked live costs 1 point. | **7** Three taps or one sentence, bilingual home page, map. The flow screens are mostly Hindi, so a non-Hindi judge needs captions. | **7** The live API works and the evals are unusually honest. The repo is private, the commit history looks like a 1-hour dump, and there is no CI. | **8 (projected)** The script is excellent, but nothing is recorded yet, so today it scores 0. | 39 |
| Raat-Rescue-Ops | 7 Delhi homeless rescue. Strong, but sangram is similar. | 9 15+ services, Strands, Rekognition blur, GitHub Actions OIDC deploy. | 7 Clear ops flow. Shared demo logins. | 8 144 tests, CI deploy gate, live URL. | 8 3:00, narrated and captioned. | 39 |
| paala-pehredaar | 7 Frost guard for farmers, built by 3 teams. | 9 Step Functions with HITL, Bedrock Guardrail, Cedar, X-Ray, Budgets. | 7 Telegram bot plus web, and a "judge mode". | 8 Honest status table. Transcribe blocked. | 8 2:57 video, with a Jan 2023 replay. | 39 |
| cleartail | 6 Fog flight delays: niche, saturated theme. | 9 CDK, Verified Permissions, X-Ray, SNS, two task-token gates. | 6 Built for an aviation audience. | 9 494 tests, CI, 7/7 live smoke. | 3 No video seen at scan time. | 33 |
| fogmesh | 6 Crowd-sensed fog twin, saturated theme. | 7 9 services. Bedrock claimed but unexplained. | 7 Live map twin. | 7 Benchmarks doc, live URL. | 7 Video linked. | 34 |
| andaaz-se | 6 Warm and festive, but an organiser sample idea with 7+ copies. | 7 Transcribe, Bedrock, Polly, Translate, SAM. | 7 Voice-first, seeded data. | 7 Live pipeline. | 3 No video seen. | 30 |

Recruiter signal for Godi: **8**. evidence.md reports held-out numbers against itself (75% parser, guardrail 4/12), which shows rare judgement. The history pattern weakens it.

### 2. Rank band

If the video lands: **top 8 likely (about 60%), top 3 possible (about 25%), 1st about 10-15%.** Godi ties the two leaders on our sum and wins on idea. It loses on visible AWS depth (no Guardrail, Cedar, X-Ray or CI) and on execution signals.

Two failures would drop it to honourable mention or forgettable:
- The repo is still private at submission. This is a hard fail.
- The video claims Bedrock but shows `coaching_source: template`.

### 3. Highest-leverage changes, ranked by score gain per hour (all agent-doable, total about 2 h)

| # | Change | Time | Gain | Done when |
|---|---|---|---|---|
| 1 | **Dress rehearsal and reset before recording.** Agent re-seeds and backfills, warms the Lambdas, and sets EscalationTimeoutSeconds=180 with a free redeploy. It then runs one real RED: POST /checkin B01 cold/poor, then Step Functions RUNNING, then the Telegram message, then POST /visit, then SUCCEEDED. Then it re-seeds again. | 25 min | Protects the Execution and Video scores (+2 at risk) | AUDIT_LOG has the execution ARN with SUCCEEDED, Telegram latency under 10 s, and `/alerts` empty with B01 at 9 days afterwards. |
| 2 | **Make the repo public and commit the 20 Dec work honestly.** Use small true commits (deploy fixes, CORS, README, docs, CI) and no history rewrite. Abhishek must say "commit, push, make public" in his own message. | 15 min | Eligibility, and Execution +1 | A signed-out `curl api.github.com/repos/abhi-0404/godi` returns 200, and `git log` shows commits dated 20 Dec. |
| 3 | **Bedrock: one timeboxed retry, then an honest fallback in the UI.** Retry Converse with nova-micro and nova-lite, both direct and through the us. profile, in us-east-1 and ap-south-1 (10 min max). If it is still blocked, show a small chip on the RED card: "Hindi template (Bedrock blocked on new account)". | 30 min | Built on AWS +0.5, and avoids a credibility hit | Either `/checkin` returns `coaching_source: bedrock`, or the chip renders on the deployed Amplify URL and the CloudWatch JSON line shows `coaching_source: template`. |
| 4 | **Architecture graphic for shot 9 and the README.** A 1920x1080 SVG/PNG of the 10 services, left to right, with Bedrock marked "wired, pending access". | 20 min | Video +0.5, AWS +0.5 | The PNG exists in docs/, has been opened and checked by eye, and matches template.yaml. |
| 5 | **CI.** Add `.github/workflows/test.yml` (uv sync, pytest, frontend `pnpm build`) and put the badge in the README. | 20 min | Execution +0.5 (staff-engineer signal) | A green run is visible on github.com after the push, and the badge is green in the README. |
| 6 | **English captions file.** An SRT built from the script's voiceover column, plus English glosses for every Hindi UI line on screen. | 15 min | Design +0.5, Video +0.5 for non-Hindi judges | The SRT imports into the editor, totals 2:55 or less, and contains no long dashes. |
| 7 | **Patch the script for tonight's reality.** Shot 5 uses the template line. Shot 9 says "Bedrock wired, pending account access". Shot 3 uses the real 8.5C and 2/3-models chip. Write a 20-second cold open (see section 4). | 15 min | Video +1 | demo/video-script.md is updated, the total stays at 2:55 or less, and no on-screen claim contradicts a console shot. |

### 4. Video advice

**First 20 seconds.** Show the product within 3 seconds and say the one-liner by second 15.
- 0:00-0:03: a real phone buzzes with the Hindi Telegram RED alert for "Sunita ki beti". Overlay: "Bahraich. 9:40 PM. Cold-wave night."
- 0:03-0:12: Sunita's story, voiced over the /mother/B01 header (9 days, 1.8 kg).
- 0:12-0:20: "Godi tells the ASHA which newborn to check first on a cold night." Add one stat card (19% vs 3%) and keep the "fictional" tag visible.
- Cut the black typed-text opener: judges skim dozens of videos.

**AWS consoles, in this order:**
1. EventBridge Scheduler (cron 18:00, Asia/Kolkata), 2 s.
2. **Step Functions graph**: NotifyAsha waiting (blue), then Resolved (green). This is the money shot, 5 s.
3. DynamoDB GodiTable: the CHECKIN item with status RED and the ALERT item set to acked, 3 s.
4. CloudFormation stack, opened in **Infrastructure Composer** ("View in Composer"). It draws the SAM stack as a free architecture diagram, 3 s.
5. CloudWatch Logs JSON check-in line, 2 s.
6. Amplify app page showing the live URL, 1 s.

Skip the S3, Transcribe and IAM screens.

**Present Bedrock honestly.** Show `coaching_source: template` on screen on purpose, and say: "Bedrock Nova writes this coaching when available. On our brand-new account AWS still returns 'Operation not allowed', so tonight you hear the tested Hindi template. That is the designed fallback, and the rules decide RED either way." A 2-second shot of the IAM policy for bedrock:Converse in template.yaml proves it is wired. WristHeat won Environmental Hacks after disclosing exactly this. Never use the "Bedrock writes the words" lower third, and never list Bedrock as working in the architecture shot. If Bedrock starts working before recording, show `coaching_source: bedrock` in DynamoDB instead.

### 5. Cut or do not attempt

- Any new AWS service or feature: Cognito, a Guardrail, Strands, WhatsApp, X-Ray.
- Any UI redesign.
- More than 10 minutes on Bedrock workarounds.
- A Builder Center blog before submitting.
- Rewriting or squashing git history, which risks a "history does not match" disqualification.
- Redeploying the CORS change after the dress rehearsal (or test it with an Origin header first).
- Showing ANM escalation live (keep it as a greyed state).
- The dialect bonus take, mock mode on camera, the second camera rig (Phone Link with an audible buzz is enough), and a "first" claim unless B01 is shown at the top.
