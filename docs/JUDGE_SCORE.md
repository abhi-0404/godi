# Godi: pre-judging panel score (20 Dec 2026, 17:45 IST)

Basis: Winter Hacks RULES.md and SUBMISSION_CHECKLIST.md only. We scored only what we saw: the docs, the repo, git history and live GETs against the API. We read the frontend source but did not see it rendered, and the video does not exist yet. Competitor scores rest only on README evidence in docs/competitors-github.md: none of their apps or videos were opened.

What we checked ourselves at 17:50 IST:
- API `/health`, `/tonight`, `/district` and `/alerts` all return 200 in 0.3-1.2 s. The real forecast for tonight is 8.5C with `cold_night: true` and 122 ensemble members (2 of 3 models say cold).
- Amplify `/` and `/asha` return 200.
- GitHub `abhi-0404/godi` returns **404 signed out**, so the repo is still private.
- Git history has **8 commits, all on 17 Dec between 15:49 and 16:47**. One of them adds 14,808 lines. Nothing is committed for 18-20 Dec. README, api.py (CORS), template.yaml and HANDOFF have uncommitted changes.
- There is no CI and no frontend tests. We did not run the backend tests (387 claimed).

## 1. Score table (1-10)

| Entry | Idea and impact | Built on AWS | Design and usability | Execution | Demo video | Sum |
|---|---|---|---|---|---|---|
| **Godi** | **9** Only newborn-cold entry seen. Named mother, cited stats, clear payer. Not "fun", but it fits winter exactly. | **8** 10 services in one SAM stack, with Step Functions waitForTaskToken and EventBridge 18:00 IST. Bedrock blocked live costs 1 point. | **7** Three taps or one sentence, bilingual home page, map. The flow screens are mostly Hindi, so a non-Hindi judge needs captions. | **7** The live API works and the evals are unusually honest. The repo is private, the commit history looks like a 1-hour dump, and there is no CI. | **8 (projected)** The script is excellent, but nothing is recorded yet, so today it scores 0. | 39 |
| Raat-Rescue-Ops | 7 Delhi homeless rescue. Strong, but sangram is similar. | 9 15+ services, Strands, Rekognition blur, GitHub Actions OIDC deploy. | 7 Clear ops flow. Shared demo logins. | 8 144 tests, CI deploy gate, live URL. | 8 3:00, narrated and captioned. | 39 |
| paala-pehredaar | 7 Frost guard for farmers, built by 3 teams. | 9 Step Functions with HITL, Bedrock Guardrail, Cedar, X-Ray, Budgets. | 7 Telegram bot plus web, and a "judge mode". | 8 Honest status table. Transcribe blocked. | 8 2:57 video, with a Jan 2023 replay. | 39 |
| cleartail | 6 Fog flight delays: niche, saturated theme. | 9 CDK, Verified Permissions, X-Ray, SNS, two task-token gates. | 6 Built for an aviation audience. | 9 494 tests, CI, 7/7 live smoke. | 3 No video seen at scan time. | 33 |
| fogmesh | 6 Crowd-sensed fog twin, saturated theme. | 7 9 services. Bedrock claimed but unexplained. | 7 Live map twin. | 7 Benchmarks doc, live URL. | 7 Video linked. | 34 |
| andaaz-se | 6 Warm and festive, but an organiser sample idea with 7+ copies. | 7 Transcribe, Bedrock, Polly, Translate, SAM. | 7 Voice-first, seeded data. | 7 Live pipeline. | 3 No video seen. | 30 |

Recruiter signal for Godi: **8**. evidence.md reports held-out numbers against itself (75% parser, guardrail 4/12), which shows rare judgement. The history pattern weakens it.

## 2. Rank band

If the video lands: **top 8 likely (about 60%), top 3 possible (about 25%), 1st about 10-15%.** Godi ties the two leaders on our sum and wins on idea. It loses on visible AWS depth (no Guardrail, Cedar, X-Ray or CI) and on execution signals.

Two failures would drop it to honourable mention or forgettable:
- The repo is still private at submission. This is a hard fail.
- The video claims Bedrock but shows `coaching_source: template`.

## 3. Highest-leverage changes, ranked by score gain per hour (all agent-doable, total about 2 h)

| # | Change | Time | Gain | Done when |
|---|---|---|---|---|
| 1 | **Dress rehearsal and reset before recording.** Agent re-seeds and backfills, warms the Lambdas, and sets EscalationTimeoutSeconds=180 with a free redeploy. It then runs one real RED: POST /checkin B01 cold/poor, then Step Functions RUNNING, then the Telegram message, then POST /visit, then SUCCEEDED. Then it re-seeds again. | 25 min | Protects the Execution and Video scores (+2 at risk) | AUDIT_LOG has the execution ARN with SUCCEEDED, Telegram latency under 10 s, and `/alerts` empty with B01 at 9 days afterwards. |
| 2 | **Make the repo public and commit the 20 Dec work honestly.** Use small true commits (deploy fixes, CORS, README, docs, CI) and no history rewrite. Abhishek must say "commit, push, make public" in his own message. | 15 min | Eligibility, and Execution +1 | A signed-out `curl api.github.com/repos/abhi-0404/godi` returns 200, and `git log` shows commits dated 20 Dec. |
| 3 | **Bedrock: one timeboxed retry, then an honest fallback in the UI.** Retry Converse with nova-micro and nova-lite, both direct and through the us. profile, in us-east-1 and ap-south-1 (10 min max). If it is still blocked, show a small chip on the RED card: "Hindi template (Bedrock blocked on new account)". | 30 min | Built on AWS +0.5, and avoids a credibility hit | Either `/checkin` returns `coaching_source: bedrock`, or the chip renders on the deployed Amplify URL and the CloudWatch JSON line shows `coaching_source: template`. |
| 4 | **Architecture graphic for shot 9 and the README.** A 1920x1080 SVG/PNG of the 10 services, left to right, with Bedrock marked "wired, pending access". | 20 min | Video +0.5, AWS +0.5 | The PNG exists in docs/, has been opened and checked by eye, and matches template.yaml. |
| 5 | **CI.** Add `.github/workflows/test.yml` (uv sync, pytest, frontend `pnpm build`) and put the badge in the README. | 20 min | Execution +0.5 (staff-engineer signal) | A green run is visible on github.com after the push, and the badge is green in the README. |
| 6 | **English captions file.** An SRT built from the script's voiceover column, plus English glosses for every Hindi UI line on screen. | 15 min | Design +0.5, Video +0.5 for non-Hindi judges | The SRT imports into the editor, totals 2:55 or less, and contains no long dashes. |
| 7 | **Patch the script for tonight's reality.** Shot 5 uses the template line. Shot 9 says "Bedrock wired, pending account access". Shot 3 uses the real 8.5C and 2/3-models chip. Write a 20-second cold open (see section 4). | 15 min | Video +1 | demo/video-script.md is updated, the total stays at 2:55 or less, and no on-screen claim contradicts a console shot. |

## 4. Video advice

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

## 5. Cut or do not attempt

- Any new AWS service or feature: Cognito, a Guardrail, Strands, WhatsApp, X-Ray.
- Any UI redesign.
- More than 10 minutes on Bedrock workarounds.
- A Builder Center blog before submitting.
- Rewriting or squashing git history, which risks a "history does not match" disqualification.
- Redeploying the CORS change after the dress rehearsal (or test it with an Origin header first).
- Showing ANM escalation live (keep it as a greyed state).
- The dialect bonus take, mock mode on camera, the second camera rig (Phone Link with an audible buzz is enough), and a "first" claim unless B01 is shown at the top.
