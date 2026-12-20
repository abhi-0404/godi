# Godi: 3-minute video script (cut to 2:54, hard limit 2:55)

Target: public or unlisted YouTube video, under 3 minutes, no live demo. The cut is planned to 2:54 so there is a margin under the 2:55 ceiling and a 6 second margin under the 3:00 rule. Language: English narration with a few Hindi phrases. English captions are in `demo/captions.srt` (same timestamps as this script). All people and data are fictional and the video says so on screen.

Judging criteria this script serves: idea and impact (0:00-0:30, 2:20-2:34), built on AWS and shown (0:30-0:43 sweep, 1:48-2:20 console sequence), design and usability (the phone flow is three taps or one spoken sentence, 0:43-1:32), execution (one real run end to end, then the replay and the tests, 1:32-1:48).

Voiceover pace: about 135 words a minute, with room for live audio (Polly voice, Sunita's reply, the Telegram buzz) and on-screen action. About 335 spoken words in 174 seconds.

## Recording checklist (read this first): what to open, in which tab, in order

Three surfaces: the real phone, Chrome window A (the app), Chrome window B (AWS console, region ap-south-1). Use one clean Chrome profile, 1920x1080, zoom 110 to 125%, bookmarks bar and extensions hidden. The tab order below is the order the shots appear in the video, left to right.

**Phone (real, on a soft surface, filmed or mirrored with Phone Link)**
1. Telegram open on the Godi bot chat, sound and vibration on, Do Not Disturb off, brightness up. Send the bot `hi` once so it can message you. The cold-open buzz (0:00) must be a REAL RED alert from a real run (do the dress rehearsal first: POST /checkin B01 cold and poor, wait for the buzz, record it), then re-seed.

**Chrome window A: the app (https://main.d4jg9ttpdlup1.amplifyapp.com)**

| Tab | Route | Used at |
|---|---|---|
| A1 | `/mother/B01` (phone-sized window for the mother shots; header crop for 0:03) | 0:03, 0:43-1:19 |
| A2 | `/asha` (open-alerts list must be empty before the take) | 0:30, 1:19-1:32 |
| A3 | `/replay` (default range 2024-01-01 to 2024-01-20) | 1:32-1:48 |
| A4 | `/district` (scrolled to the "प्रति माँ लागत, इस सर्दी" cost section) | 2:20-2:34 |
| A5 | `/` Home hero | 2:44-2:54 |

**Chrome window B: AWS console, ap-south-1 (Mumbai), account id blurred in the corner**

| Tab | Page | Used at | Pre-state |
|---|---|---|---|
| B1 | EventBridge Scheduler > Schedules > the Godi sweep schedule (shows `cron(0 18 * * ? *)`, timezone Asia/Kolkata) | 1:48 | Details view |
| B2 | Step Functions > the EscalationStateMachine > the execution from this take, Graph view | 1:53 | Capture NotifyAsha blue (waiting for task token) BEFORE the ASHA tap, then refresh after the tap for Resolved green |
| B3 | DynamoDB > Tables > GodiTable > Explore items, filtered to BABY#B01 | 2:02 | CHECKIN item (status RED, coaching_source template) and the ALERT item (status acked, acked_at set) both visible |
| B4 | CloudFormation > the stack > Template tab > View in Infrastructure Composer | 2:06 | Canvas zoomed to fit, resources readable |
| B5 | CloudWatch > Log groups > the API function > the latest stream | 2:14 | The JSON line `{"event": "checkin", "baby_id": "B01", "status": "RED", ..., "coaching_source": "template"}` selected |
| B6 | Amplify > the app > main branch page with the live URL | 2:17 | Latest deploy shows Deployed |
| B7 | (not AWS) `src/backend/template.yaml` lines 121-128 in the editor or GitHub, showing `bedrock:InvokeModel` and `bedrock:Converse` | 1:03 (2 s) | Proves Bedrock is wired |

Skip the S3, Transcribe and IAM console screens.

**Before every take**
- [ ] Re-seed: `POST /admin/seed` with the `x-admin-key` header (ages drift; Sunita's daughter must read 9 days and 1.8 kg). Then `POST /admin/backfill`.
- [ ] Warm the Lambdas: `/health`, `/tonight`, `/prompt-audio?baby_id=B01`, `/replay`.
- [ ] `/asha` open-alerts list is empty. B01 reads 9 days, 1.8 kg.
- [ ] Confirm the live Amplify URL shows the RED card chip "Hindi template coach (Bedrock access pending on new account)" after a throwaway check-in on another baby, and `coaching_source` is `template` in the response. If the chip is missing on the deployed build, stop and fix it before recording (see JUDGE_SCORE change 3). If Bedrock has started working, use the Bedrock variant in the fallback table instead.
- [ ] `EscalationTimeoutSeconds` is 180 so a slow tap does not escalate to the ANM mid-take.
- [ ] Read the live forecast chip on /asha and write the numbers on a card. Shot 3 and caption cue 10 must match what the screen shows (reference run: tonight 8.5C, cold night, 2 of 3 models agree).
- [ ] Mic: USB or headset, 15 cm from the mouth, quiet room, fan off, 48 kHz mono, one minute of room tone. Record voiceover separately, segment by segment. Two takes of Sunita's Hindi sentence plus a quiet-room backup.
- [ ] Hide secrets: no Telegram token, access keys, admin key, .env, or CloudFormation parameters page on screen.
- [ ] Screen recorder at 1080p, 30 fps. Notifications off. Tabs in the order above.

## Shot list

| # | Time | On screen (route, device, action, AWS console page) | Voiceover (exact words) | Words | Captions and stat overlays (with source) |
|---|---|---|---|---|---|
| 1 | 0:00-0:15 (15 s) | **Cold open: the buzz, then the story, then the one-liner.** 0:00-0:03 REAL PHONE, close-up: the phone buzzes (let the buzz be heard) and the Telegram bot message appears in Hindi: "लाल अलर्ट: Sunita ki beti (माँ: Sunita), उम्र 9 दिन।" Overlay: "Bahraich. 9:40 PM. Cold-wave night." 0:03-0:09 cut to PHONE screen recording of /mother/B01, header only (name, "9 दिन का बच्चा", "1.8 kg"), slow push-in. 0:09-0:15 title card: logo "गोदी" and the line "Godi tells the ASHA which newborn to check first on a cold night." | A phone buzzes in Bahraich. Sunita's daughter is nine days old, and her feet are cold. Godi tells the ASHA which newborn to check first on a cold night. | 29 | Bottom-left for the whole segment: "Sunita, Meena and Bahraich's village are fictional. All data in this video is demo data." Do not show the live temperature in the header crop. The one-liner must finish by 0:15. |
| 2 | 0:15-0:30 (15 s) | **Problem, two stats.** Two full-screen stat cards, about 7 s each, then a 1 s plain card "Forecast / ASHA / ?". | In one Haryana study, nineteen percent of newborns were cold at home in winter. In summer, three. In Nepal, each degree lost raised death risk eighty percent. Nothing connects the forecast to the baby. | 34 | Card 1: "19% of newborns cold at home in winter vs 3% in summer", source "Haryana study, n=189. Lunze et al., BMC Medicine 2013 (PMC3606398)". Card 2: "+80% death risk for every 1C drop in body temperature", source "Nepal cohort. Lunze et al. 2013 (PMC3606398)". Do NOT show a "babies die of cold" figure (research/findings.md). |
| 3 | 0:30-0:43 (13 s) | **The 6 PM sweep, with the REAL live forecast chip.** LAPTOP, tab A2 `/asha`. Click "शाम 6 बजे की जांच चलाएँ" (Run 6 PM check). Toast appears. Pan over the banner: tonight's minimum, the "ठंडी रात" (cold night) badge and the confidence chip ("N% chance of cold night, 2/3 models agree", with the p10-median-p90 bar and "forecasts from 3 weather models"). Then scroll the ranked baby list. **Read the live value on the day**: reference run was tonight 8.5C, cold night, 2 of 3 models agree. | At six every evening, EventBridge wakes a Lambda. It reads three weather models. Tonight: eight point five degrees, two of three models say cold. It ranks Meena's list. | 28 | Lower third: "EventBridge Scheduler, 18:00 IST daily". On the chip: "3 weather models: ICON, GFS, ECMWF (Open-Meteo)". Corner: "Live forecast on recording night". Replace "eight point five" and "two of three" in the voiceover with the numbers the screen shows that day. Source: docs/architecture.md. |
| 4 | 0:43-0:56 (13 s) | **Mother check-in, in Hindi.** PHONE (or phone-sized window), tab A1 `/mother/B01`. Tap "सुनिए" (Listen): Polly's Hindi voice plays for 3 s, kept audible under the first line. Then tap the mic; Sunita (voice actor, 3 s) says in Hindi: "पैर ठंडे हैं, और दूध नहीं पी रही।" The "सुन रहे हैं..." (Listening...) state shows, then the transcript appears and the answers pre-fill: feet cold (ठंडे), feeding poor. Transcribe wait is cut or sped up 4x with a "sped up" tag. Tap "जांच भेजिए" (Send check-in). | Sunita hears three questions in Hindi, in Amazon Polly's Kajal voice. She just speaks, and Amazon Transcribe reads it. | 19 | Lower third: "Amazon Polly (Kajal, hi-IN)", then "Amazon Transcribe (hi-IN)". Tag during the cut: "Transcription sped up". The disclaimer "यह डॉक्टर की सलाह नहीं है" (This is not a doctor's advice) is already on screen. |
| 5 | 0:56-1:19 (23 s) | **RED: the rules decide; the template coaches; Bedrock is wired but blocked.** PHONE: the full-screen RED result card ("लाल RED", "खतरे के संकेत: मदद बुलाई जा रही है", reasons, the Hindi coaching text, "आशा दीदी को बुलाया जा रहा है", the 108 button). **Hold the chip in frame for the whole segment: "Hindi template coach (Bedrock access pending on new account)".** Tap "सुनिए" at 0:56: the Hindi coaching plays for 3 s, then the voiceover starts. At about 1:03 cut for 2 s to B7: template.yaml with `bedrock:Converse` in the Lambda policy, then back to the card. | The answer is RED, decided by IMNCI danger-sign rules. Bedrock Nova is wired in, but our new account returns "Operation not allowed," so you hear the tested Hindi template. That is the designed fallback. Rules decide RED either way. | 39 | Lower third: "Rules decide RED / YELLOW / GREEN. The AI never decides." During the IAM cut: "Bedrock policy in template.yaml: wired, access pending on new account". Small: "IMNCI: below 35.5C hypothermia; not feeding = danger sign (research/findings.md)". Do NOT show "Bedrock writes the words" anywhere, and do NOT list Bedrock as working in any diagram. |
| 6 | 1:19-1:32 (13 s) | **ASHA marks visited, card turns green.** LAPTOP tab A2 `/asha`: the pulsing card for Sunita ki beti in "खुले अलर्ट" (Open alerts). Tap "देखा, बच्चा गर्म है" (Visited, baby is warm). The card flashes green, toast reads "दर्ज हुआ: बच्चा गर्म है". Cut to Sunita's phone: banner changes to "आशा दीदी ने देख लिया है, मदद आ रही है" (ASHA didi has seen it, help is coming). | Meena opens her list and taps "dekha, bachcha garm hai": seen, baby warm. The card turns green, and Sunita's screen says help is coming. | 24 | Caption for the Hindi button: "Visited, baby is warm". Optional small timer: time from RED to ack (shown in the alert card). Do NOT demo the ANM escalation live. |
| 7 | 1:32-1:48 (16 s) | **Proof: replay and evidence.** LAPTOP tab A3 `/replay`. Range 2024-01-01 to 2024-01-20 is loaded. Click "चलाइए" (Play) for 6 s: night bars light up on cold nights, red markers pulse on the map. Freeze on the headline sentence. Then 2 evidence cards, about 4 s each, white text on dark. | Replay last winter: January twenty twenty-four, night by night. We tested the rules on all seven thousand seven hundred seventy-six answer combinations: zero unsafe greens. The cold-night alert caught ninety-six to ninety-nine percent of cold nights. | 36 | Card A: "0 unsafe GREEN in 7,776 answer combinations (86/86 IMNCI scenarios pass)", source "docs/evidence.md, triage_conformance". Card B: "Cold-night alert at forecast 12C or below caught 96% (winter 2023-24) and 99% (2024-25) of cold nights", source "Open-Meteo backtest, 5 locations, 2 winters, docs/evidence.md". Corner tag: "Real Open-Meteo history, fictional village". |
| 8 | 1:48-2:20 (32 s) | **AWS console sequence: proof it runs on AWS.** Window B, region ap-south-1. Six cuts, no slides. 1:48-1:53 **B1 EventBridge Scheduler**: the schedule, `cron(0 18 * * ? *)`, Asia/Kolkata. 1:53-2:02 **B2 Step Functions**: the EscalationStateMachine graph. First 3 s: NotifyAsha highlighted blue (waiting for task token), NotifyAnm and EscalatedToAnm greyed. Then a quick refresh: Resolved green, execution status Succeeded. 2:02-2:06 **B3 DynamoDB** GodiTable: the CHECKIN item (status RED, coaching_source template) and the ALERT item (status acked, acked_at set). 2:06-2:14 **B4 CloudFormation stack in Infrastructure Composer** ("View in Composer"): the SAM stack drawn as an architecture canvas. 2:14-2:17 **B5 CloudWatch Logs**: the JSON check-in line with status RED and coaching_source template. 2:17-2:20 **B6 Amplify**: the app page with the live URL and a Deployed build. | Everything runs on AWS in Mumbai. EventBridge fires the six PM sweep. Step Functions waits for the ASHA, escalates to the ANM if she is silent, and succeeds when she taps. Every check-in and alert is a DynamoDB item. One SAM template builds it all: Lambda, API Gateway, DynamoDB, Step Functions, Polly, Transcribe, S3. One JSON log line per check-in. The app is hosted on Amplify. | 61 | Lower thirds in order: "Amazon EventBridge Scheduler", "AWS Step Functions: wait for ASHA, then escalate to ANM", "Amazon DynamoDB", "AWS CloudFormation, Infrastructure Composer", "Amazon CloudWatch Logs", "AWS Amplify". Small: "Region ap-south-1. Bedrock Nova wired, access pending." Blur the account id. Source: docs/architecture.md, src/backend/template.yaml. |
| 9 | 2:20-2:34 (14 s) | **Business: who pays, cost per mother.** LAPTOP tab A4 `/district`. Show the district officer dashboard: bands, check-ins, response times, then scroll to the "प्रति माँ लागत, इस सर्दी" (Cost per mother, this winter) section with the bars. | Who pays? State health missions already fund newborn follow-up. Godi costs about twenty-two rupees per mother for the winter, against ninety-five for a call-centre follow-up. | 26 | Overlay: "About Rs 22 per mother per winter (estimate from AWS list prices, 10 check-ins)" vs "Rs 95 per case: UP call-centre newborn follow-up, US$1.09 (PMC6258538)". Smaller: "Bempu bracelet: Rs 2,499 per baby". The dashboard footer already says: estimate, not an invoice. |
| 10 | 2:34-2:44 (10 s) | **The honest limit.** Plain dark card, centred white text. Voice slows slightly. | Godi does not diagnose. The data is fictional, no real mother has used it, and every red goes to a human. | 21 | Text: "Not a medical device. Fictional data. No real users yet." Small: "Voice parser on held-out replies: 75% of answers fully right, 0 unsafe GREEN (docs/evidence.md)". |
| 11 | 2:44-2:54 (10 s) | **Close.** Tab A5, the Home hero: logo, "गोदी", "आज रात कोई नवजात ठंडा न रहे" (Tonight, let no newborn be cold). VO ends at about 2:52; the end card with the repo URL holds from 2:52 to 2:54. | Godi, the mother's lap. Aaj raat, koi navjaat thanda na rahe. No newborn left cold tonight. | 16 | Big text: "No newborn left cold tonight." Small: "Godi | Winter Hacks | github.com/abhi-0404/godi" (the repo must be public by then). |

## Timing check

| # | Window | Seconds | Words | Words per minute if spoken wall to wall |
|---|---|---|---|---|
| 1 | 0:00-0:15 | 15 | 29 | 116 |
| 2 | 0:15-0:30 | 15 | 34 | 136 |
| 3 | 0:30-0:43 | 13 | 28 | 129 |
| 4 | 0:43-0:56 | 13 | 19 | 88 |
| 5 | 0:56-1:19 | 23 | 39 | 102 |
| 6 | 1:19-1:32 | 13 | 24 | 111 |
| 7 | 1:32-1:48 | 16 | 36 | 135 |
| 8 | 1:48-2:20 | 32 | 61 | 114 |
| 9 | 2:20-2:34 | 14 | 26 | 111 |
| 10 | 2:34-2:44 | 10 | 21 | 126 |
| 11 | 2:44-2:54 | 10 | 16 | 96 |
| | **Total** | **174 (2:54)** | **333** | 115 |

Total voiceover: **333 words**. At a steady 150 words a minute that is about 133 seconds of speech, leaving about 41 seconds of the 2:54 cut for live audio (buzz, Polly, Sunita's reply, the Hindi coaching), console cuts and pauses. No segment needs more than 2.3 words a second. If a take runs long, cut "Nothing connects the forecast to the baby" first, then the Amplify cut (2:17-2:20). The tightest lines are shot 2 (34 words in 15 s) and the one-liner in shot 1 (it must land by 0:15). After recording the voiceover, re-time `demo/captions.srt` to the real audio.

## Numbers used on screen, and where each comes from

| On-screen number | Source in the repo |
|---|---|
| 19% vs 3% (Haryana, winter vs summer) | research/findings.md section 1 (Lunze 2013, PMC3606398); docs/idea.md section 3 |
| +80% death risk per 1C drop (Nepal cohort) | research/findings.md, Mortality link table |
| Sunita 9 days, 1.8 kg; Meena's list (25 babies) | docs/idea.md section 2 (fictional); src/backend/godi/seed.py (25 babies, "Sunita ki beti" is B01) |
| Tonight 8.5C, cold night, 2 of 3 models agree (reference run, re-read on the day) | Live `/tonight` and `/asha` banner (docs/JUDGE_SCORE.md, checked 20 Dec 17:50 IST) |
| Schedule `cron(0 18 * * ? *)`, Asia/Kolkata | src/backend/template.yaml, EveningSweep event |
| Step Functions states NotifyAsha, NotifyAnm, Resolved, EscalatedToAnm | src/backend/template.yaml, EscalationStateMachine |
| JSON check-in log line (status, coaching_source) | src/backend/godi/api.py, post_checkin |
| 0 unsafe GREEN in 7,776 combinations; 86/86 scenarios | docs/evidence.md, section 1 and summary table |
| Alert at forecast 12C or below: recall 96% (2023-24) and 99% (2024-25) | docs/evidence.md, section 3 (95.8% and 99.4%, rounded) |
| About Rs 22 per mother per winter (estimate) | src/backend/godi/district.py cost block; docs/idea.md section 8 (Rs 20-25) |
| Rs 95 per case (US$1.09), UP call-centre follow-up | research/findings.md, Existing system table (PMC6258538) |
| Rs 2,499 Bempu bracelet | research/findings.md, Existing system table |
| 75% held-out parser accuracy, 0 unsafe GREEN | docs/evidence.md, summary table and section 2 |
| Bedrock "Operation not allowed" on the new account | docs/HANDOFF.md; README "Bedrock, plainly" |

Not on screen, because the repo does not verify them: any "X babies die of cold a year" figure, annual births, ASHA count.

## Notes on the shots

- **Bedrock, said plainly (shot 5).** The Hindi coaching you hear is the fixed template in `coach.TEMPLATES["RED"]`. The line on screen and in the voiceover is that Nova is wired (IAM policy in template.yaml, call path in coach.py) and the new account returns "Operation not allowed", so the template is the designed fallback and the rules decide RED either way. Never use a "Bedrock writes the words" lower third and never show Bedrock as working in a diagram. The DynamoDB and CloudWatch cuts in shot 8 show `coaching_source: template` on purpose.
- **The chip.** The RED card must show "Hindi template coach (Bedrock access pending on new account)". As of this edit the chip is specified in docs/JUDGE_SCORE.md (change 3) but is not in `src/frontend/src`; confirm it renders on the deployed Amplify build before recording. If it does not, stop: do not fake it with an editor overlay presented as the app.
- **Cold open (shot 1).** The buzz must be real. Run one real RED on B01, film the Telegram message arriving, then re-seed so B01 is clean again. The Hindi text on screen comes from `escalation.asha_message`: "लाल अलर्ट: Sunita ki beti (माँ: Sunita), उम्र 9 दिन।".
- **Step Functions (shot 8).** The waiting state (NotifyAsha blue) and the succeeded state come from the same execution. Record the console in two clips: before the ASHA tap in shot 6 and after it. Keep NotifyAnm and EscalatedToAnm greyed; do not show an escalation live.
- **Ordering of the list (0:30).** With the seed data Sunita's daughter scores 58 before any check-in and Rekha ki beti (12 days, 1.45 kg) scores higher. Do not say "first" unless the screen shows her first. The voiceover does not claim a rank.
- **Tonight's temperature.** The story is set in Bahraich on a cold-wave night, but the app shows the real forecast on the night you record. Do not claim the app shows 4C. If the live forecast is above 12C there is no cold-night badge: record on a cold evening, or run the sweep with a `min_c` override (the chip is then empty, so drop "two of three models" from the voiceover and say so in the caption).
- **Hindi lines for the voice actor.** Sunita's spoken reply in shot 4 is the only unscripted audio: "पैर ठंडे हैं, और दूध नहीं पी रही।" Test this exact sentence through the parser first (it is meant to give feet cold, feeding poor, so RED).
- **CloudWatch.** The check-in Lambda writes one structured JSON line per check-in (`event`, `baby_id`, `status`, `reasons`, `coaching_source`). Use that line.
- **Deployment state.** This script assumes everything in the console shots is real: SAM stack in ap-south-1, Amplify front end, Telegram bot. If Amplify is not live, record the front end from localhost against the real API and drop the Amplify cut (2:17-2:20); give the time to the Composer view.

## After recording

- [ ] Total length 2:55 or less on the timeline; export 1080p, upload to YouTube as unlisted or public, and open it in a signed-out private window to confirm it plays.
- [ ] Import `demo/captions.srt` and re-time it to the real voiceover. Total must stay at or before 2:55.
- [ ] Check that every AWS service named in the voiceover appeared on screen at least once (EventBridge, Step Functions, DynamoDB, CloudFormation list for Lambda, API Gateway, Polly, Transcribe, S3; Amplify; CloudWatch).
- [ ] Check captions: no long dashes, every number matches the table above, the "fictional" tag is visible in shot 1, the Bedrock chip is visible in shot 5.
- [ ] The repo is public and opens signed out.

## Fallback cut

Use this only if a live element fails on the recording day. The loop still runs through the tap path, which is a fully supported route (three big buttons).

| Shot | What fails | What to do | Replacement voiceover |
|---|---|---|---|
| 4 | Transcribe job fails or times out (the page says "आवाज़ समझ नहीं आई", voice not understood) | Use the tap path: tap ठंडे, then "नहीं, कम पी रहा", then send. Show a Transcribe job that succeeded in an earlier take (console Transcribe > Transcription jobs, status Completed, 2 s) with the tag "Recorded earlier". | "Sunita hears three questions in Hindi, in Amazon Polly's Kajal voice. She taps her answers, or just speaks them." (19 words) |
| 4 | Polly audio does not play (the UI silently falls back to the browser voice) | Do not present the browser voice as Polly. Show the cached mp3 object in S3 and play an earlier Polly clip, with the on-screen tag "Polly clip recorded earlier". | Same as above. |
| 5 | Bedrock starts working and `/checkin` returns `coaching_source: bedrock` | Show `bedrock` in the DynamoDB CHECKIN item instead of `template`, remove the chip, and use the replacement voiceover. Only claim what the screen shows. | "The answer is RED, decided by IMNCI danger-sign rules. Bedrock Nova writes the warm Hindi, and you can see it in the check-in item. The rules decide RED either way." (29 words) |
| 5 | The chip is missing on the deployed build and cannot be fixed in time | Say the same honest words, show `coaching_source: template` from the CloudWatch line (shot 8) on screen for 2 s in shot 5, and tell the viewer where the template is in code. Do not edit a fake chip onto the card. | Same as shot 5. |
| 1, 6, 8 | Telegram does not buzz or the execution does not wait | Re-take. If it still fails, show the in-app alert card pulsing in /asha and a Step Functions execution from an earlier run, tagged "Earlier run", and drop "buzzes" from shot 1: "A phone lights up in Bahraich." | None other. |
| any | Backend is down or too slow | Mock mode: run the front end with an empty `VITE_API_URL`. The app labels this "MOCK" and the replay temperatures become fabricated, so put "Offline demo mode" on screen for the whole segment and make the AWS proof come from earlier real runs (Step Functions history, DynamoDB items, CloudWatch). Drop the replay and any real-forecast claim. | Add: "This part runs in offline demo mode. The AWS runs you see next are from earlier tonight." (17 words) |

Fallback word counts are approximate. After a fallback edit, re-check the total stays at 2:55 or less.
