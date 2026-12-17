# Godi: 3-minute video script (max 2:55)

Target: public or unlisted YouTube video, under 3 minutes, no live demo. The cut is planned to 2:55 so there is a 5 second safety margin. Language: English narration with a few Hindi phrases. All people and data are fictional and the video says so on screen.

Judging criteria this script serves: idea and impact (0:00-0:36, 2:26-2:41), built on AWS and shown (0:36-1:52 console cuts, 2:12-2:26), design and usability (the phone flow is three taps or one spoken sentence), execution (one real run end to end, then the replay and the tests).

Voiceover pace: about 150 words a minute for continuous speech. The demo segments are deliberately lighter (roughly 100 to 130 words a minute) because live audio (Polly voice, Sunita's reply, the Telegram buzz) and on-screen action need room to breathe.

## Shot list

| # | Time | On screen (route, device, action, AWS console page) | Voiceover (exact words) | Words | Captions and stat overlays (with source) |
|---|---|---|---|---|---|
| 1 | 0:00-0:18 (18 s) | **Hook: the named moment.** Black screen. Typed text, one line at a time: "Bahraich, Uttar Pradesh. 4 January. 9:40 PM. 4 degrees tonight." (0:00-0:06). Cut to a still title card: "Sunita, 22. Her daughter: 9 days old, 1.8 kg, born early, kachha house." (0:06-0:12). Cut to PHONE screen recording of /mother/B01, cropped to the header only (name, "9 दिन का बच्चा", "1.8 kg"), slow push-in (0:12-0:18). | Bahraich, Uttar Pradesh. Nine-forty at night, four degrees. Sunita's daughter is nine days old and weighs one point eight kilos. Her feet are cold, and she has stopped feeding. Sunita thinks she is just sleepy. Her ASHA, Meena, has twenty-five newborns to watch. | 43 | Small, bottom-left, whole segment: "Sunita, Meena and Rampur are fictional. All data in this video is demo data." Source: docs/idea.md section 2. |
| 2 | 0:18-0:36 (18 s) | **Problem and two stats.** Two stat cards, full screen, one after the other (about 6 s each), then a three-word card. Last 5 s: a plain card "Forecast / ASHA / ?" with the ? pulsing, to show the missing link. | In winter, nineteen percent of newborns in one Haryana study were cold at home. In summer, three. In a Nepal cohort, every degree lost raised death risk by eighty percent. The forecast knows. The ASHA knows the babies. Nothing connects them. | 41 | Card 1: "19% of newborns cold at home in winter vs 3% in summer" with small source "Haryana study, n=189. Lunze et al., BMC Medicine 2013 (PMC3606398)". Card 2: "+80% death risk for every 1C drop in body temperature" with small source "Nepal cohort. Lunze et al. 2013 (PMC3606398)". Do NOT show a "babies die of cold" figure: no reliable number exists (research/findings.md). |
| 3 | 0:36-0:50 (14 s) | **The 6 PM sweep.** LAPTOP, Chrome full screen at 1920x1080, route /asha. Click "शाम 6 बजे की जांच चलाएँ" (Run 6 PM sweep). Toast appears. Pan over the banner: temperature, "ठंडी रात" badge and the confidence chip ("N% ठंडी रात की संभावना, 3/3 models agree", with the p10-median-p90 bar). Then scroll the ranked baby list. AWS (2 s, pre-recorded and sped up): console tab EventBridge Scheduler, schedule with cron(0 18 * * ? *), timezone Asia/Kolkata. | Godi, maa ki godi: the mother's lap. At six every evening, EventBridge wakes a Lambda. It reads three weather models, scores every baby, and ranks Meena's list. Sunita's daughter is near the top. | 33 | Lower third: "EventBridge Scheduler, 18:00 IST daily". On the chip: "3 weather models: ICON, GFS, ECMWF (Open-Meteo)". Source line: docs/architecture.md. |
| 4 | 0:50-1:05 (15 s) | **Mother check-in, in Hindi.** PHONE (screen recording of a real phone or a phone-sized browser window), route /mother/B01. Tap "सुनिए": Polly's Hindi voice plays for 4 s (let the audio be heard). Then tap the mic and Sunita (voice actor, 3 s) says in Hindi: "पैर ठंडे हैं, और दूध नहीं पी रही।" The "सुन रहे हैं..." state shows, then the transcript appears under the mic and the answers pre-fill: feet cold (ठंडे), feeding poor (नहीं, कम पी रहा). Edit note: the Transcribe wait is cut or sped up 4x with a "sped up" tag. Then tap "जांच भेजिए". | Sunita hears three questions in Hindi, in Amazon Polly's Kajal voice. She just speaks her answer, and Amazon Transcribe reads it. | 21 | Lower third: "Amazon Polly (Kajal, hi-IN)" then "Amazon Transcribe (hi-IN)". Tag during the cut: "Transcription sped up". Small disclaimer visible on screen already: "यह डॉक्टर की सलाह नहीं है". |
| 5 | 1:05-1:21 (16 s) | **RED: the rules decide, Bedrock phrases.** PHONE: the full-screen RED result card ("लाल RED", "खतरे के संकेत: मदद बुलाई जा रही है", reasons list, the Hindi coaching text, "आशा दीदी को बुलाया जा रहा है", the 108 button). Tap "सुनिए" so the Hindi coaching plays for 3 s. Cut (3 s) to LAPTOP, AWS console, DynamoDB > Explore items > GodiTable: the CHECKIN item for BABY#B01 with status RED, coaching_source = bedrock, coaching_hi text, transcript. | The answer is RED. Not an AI's guess: a rules engine built on the government's IMNCI danger signs decides. Bedrock only writes the warm Hindi: hold her skin to skin, help is coming. | 33 | Lower third: "Amazon Bedrock: Nova 2 Lite writes the words. Rules decide RED / YELLOW / GREEN." Highlight on the DynamoDB row: coaching_source = bedrock. Small: "IMNCI: below 35.5C hypothermia; not feeding = danger sign (research/findings.md)". |
| 6 | 1:21-1:38 (17 s) | **Telegram buzz and Step Functions.** Hold a REAL phone on the desk, filmed by a second device (or overhead camera): the Telegram bot message arrives with a buzz and the Hindi RED alert for Sunita ki beti (2 s of silence to let the buzz be heard). Cut to LAPTOP, AWS console, Step Functions > EscalationMachine > the running execution, Graph view: NotifyAsha highlighted blue (waiting for task token), NotifyAnm and Resolved/EscalatedToAnm greyed out. | Meena's phone buzzes. Behind it, a Step Functions execution is now waiting for her. If she does not answer in time, it goes to the ANM. Nobody has to remember. | 30 | Lower third: "AWS Step Functions: wait for ASHA, then escalate to ANM". Small: "Escalation timeout is a setting (EscalationTimeoutSeconds)". Label the real phone: "Meena's phone (Telegram bot alert)". |
| 7 | 1:38-1:52 (14 s) | **ASHA marks visited, card turns green.** LAPTOP route /asha (or PHONE with the ASHA view): the pulsing open-alert card for Sunita ki beti in "खुले अलर्ट". Tap "देखा, बच्चा गर्म है". The card flashes green and the toast reads "दर्ज हुआ: बच्चा गर्म है". Quick cut to the Step Functions execution flipping to Succeeded via Resolved (green). Quick cut to Sunita's phone: banner changes to "आशा दीदी ने देख लिया है, मदद आ रही है". Last 2 s: DynamoDB ALERT item with status acked and acked_at set. | Meena taps "dekha, bachcha garm hai", seen, the baby is warm. The card turns green, the execution resolves, and Sunita's screen says Meena has seen it. Every step is a DynamoDB item. | 32 | Caption for the Hindi button: "Visited, baby is warm". Lower third: "Amazon DynamoDB: check-ins, alerts, history". Optional small timer: time from RED to ack (the app shows it in the alert card). |
| 8 | 1:52-2:12 (20 s) | **Proof: replay and evidence.** LAPTOP route /replay. Default range 2024-01-01 to 2024-01-20 is loaded. Click "चलाइए" (Play nights) for 6 s: night bars light blue on cold nights, red markers pulse on the map. Freeze on the headline sentence and read the number the app shows. Then 3 evidence cards, about 4 s each, white text on dark (see overlays). | Replay last winter: January 2024 over this village, night by night. And we tested the rules, not just the demo: every one of seven thousand seven hundred seventy-six answer combinations. Zero unsafe greens. The cold-night alert catches ninety-six to ninety-nine percent of cold nights. | 44 | Card A: "0 unsafe GREEN in 7,776 answer combinations (86/86 IMNCI scenarios pass)" with small source "docs/evidence.md, triage_conformance". Card B: "Cold-night alert at forecast 12C or below caught 96% (winter 2023-24) and 99% (2024-25) of cold nights" with small source "Open-Meteo backtest, 5 locations, 2 winters, docs/evidence.md". Also a corner tag on the replay: "Real Open-Meteo history, fictional village". |
| 9 | 2:12-2:26 (14 s) | **AWS architecture in 15 seconds.** Full-screen architecture graphic drawn as a left-to-right flow; each service icon pops in exactly when its name is spoken: EventBridge, Lambda, API Gateway, DynamoDB, Step Functions, Bedrock, Polly, Transcribe, S3, Amplify. Final 3 s: cut to the AWS console CloudFormation stack, Resources tab, showing the deployed stack with the same services listed (proof it is real). | All of it is deployed on AWS in Mumbai: EventBridge, Lambda, API Gateway, DynamoDB, Step Functions, Bedrock, Polly, Transcribe, S3, Amplify. One SAM template. | 24 | Caption: "The AI never decides. A protocol does." Bottom: "Region ap-south-1 (Bedrock via global inference profile). Open data: Open-Meteo, OpenStreetMap." Source: docs/architecture.md. |
| 10 | 2:26-2:41 (15 s) | **Business: who pays, cost per mother.** LAPTOP route /district. Show the district health officer dashboard: bands, check-ins, response times, then scroll to the "प्रति माँ लागत, इस सर्दी" cost section with the bars (Godi vs call-centre vs bracelet). | Who pays? State health missions already pay for newborn follow-up, and NGOs and private hospitals run these programmes too. Godi costs about twenty-two rupees per mother for the whole winter, against ninety-five rupees for a call-centre follow-up. | 37 | Overlay: "About Rs 22 per mother per winter (estimate from AWS list prices, 10 check-ins)" vs "Rs 95 per case: UP call-centre newborn follow-up, US$1.09 (PMC6258538)". Smaller: "Bempu bracelet: Rs 2,499 per baby". Footer on the dashboard already says: estimate, not an invoice. |
| 11 | 2:41-2:50 (9 s) | **The honest limit.** Plain dark card, centred white text. Voice slows slightly. | Godi does not diagnose. The data is fictional, no real mother has used it, and every red goes to a human. | 21 | Text: "Not a medical device. Fictional data. No real users yet." Below, small: "Voice parser on held-out replies: 75% of answers fully right, 0 unsafe GREEN (docs/evidence.md)". |
| 12 | 2:50-2:55 (5 s) | **Close.** Cut to the Home screen (/) hero: logo, "गोदी", "आज रात कोई नवजात ठंडा न रहे". Hold 2 s. End card with the repo URL and the name. | Aaj raat, koi navjaat thanda na rahe. No newborn left cold tonight. | 12 | Big text: "No newborn left cold tonight." Small: "Godi | Winter Hacks | github.com/abhi-0404/godi" (repo must be public by then). |

## Timing check

| # | Window | Seconds | Words | Words per minute if spoken wall to wall |
|---|---|---|---|---|
| 1 | 0:00-0:18 | 18 | 43 | 143 |
| 2 | 0:18-0:36 | 18 | 41 | 137 |
| 3 | 0:36-0:50 | 14 | 33 | 141 |
| 4 | 0:50-1:05 | 15 | 21 | 84 |
| 5 | 1:05-1:21 | 16 | 33 | 124 |
| 6 | 1:21-1:38 | 17 | 30 | 106 |
| 7 | 1:38-1:52 | 14 | 32 | 137 |
| 8 | 1:52-2:12 | 20 | 44 | 132 |
| 9 | 2:12-2:26 | 14 | 24 | 103 |
| 10 | 2:26-2:41 | 15 | 37 | 148 |
| 11 | 2:41-2:50 | 9 | 21 | 140 |
| 12 | 2:50-2:55 | 5 | 12 | 144 |
| | **Total** | **175** | **371** | 127 |

Total voiceover: **371 words**. At a steady 150 words a minute that is about 148 seconds of speech (2:28), leaving about 26 seconds of the 2:55 cut for live audio, console cuts and pauses. No segment needs more than 2.6 words a second. If a take runs long, cut the "Nothing connects them" line first, then the CloudFormation shot.

## Numbers used on screen, and where each comes from

| On-screen number | Source in the repo |
|---|---|
| 19% vs 3% (Haryana, winter vs summer) | research/findings.md section 1 (Lunze 2013, PMC3606398); docs/idea.md section 3 |
| +80% death risk per 1C drop (Nepal cohort) | research/findings.md, Mortality link table |
| 25 newborns in Meena's area; Sunita 22, 9 days, 1.8 kg | docs/idea.md section 2 (fictional); src/backend/godi/seed.py (25 babies) |
| 0 unsafe GREEN in 7,776 combinations; 86/86 scenarios | docs/evidence.md, section 1 and summary table |
| Alert at forecast 12C or below: recall 96% (2023-24) and 99% (2024-25) | docs/evidence.md, section 3 (95.8% and 99.4%, rounded) |
| About Rs 22 per mother per winter (estimate) | src/backend/godi/district.py cost block; docs/idea.md section 8 (Rs 20-25) |
| Rs 95 per case (US$1.09), UP call-centre follow-up | research/findings.md, Existing system table (PMC6258538) |
| Rs 2,499 Bempu bracelet | research/findings.md, Existing system table |
| 75% held-out parser accuracy, 0 unsafe GREEN | docs/evidence.md, summary table and section 2 |

Not on screen, because the repo does not verify them: any "X babies die of cold a year" figure, annual births, ASHA count (the 10.29 lakh figure is only a search snippet in research/findings.md).

## Notes on the shots

- **Ordering of the list (0:36).** With the seed data Sunita's daughter scores 58 before any check-in and Rekha ki beti (12 days, 1.45 kg) scores higher, so Sunita is near the top but not first. The voiceover says "near the top" for that reason. After her RED check-in she gets +15 and moves up. Do not say "first" unless the screen shows her first.
- **Tonight's temperature.** The story is set on 4 January at 4 degrees, but the app shows the real forecast on the night you record. Keep the header crop in shot 1 free of the live temperature, and do not claim the app shows 4C. If the live forecast is above 12C there is no cold-night badge: either record on a cold evening, or run the sweep with a `min_c` override (the confidence chip is then empty because an override has no ensemble behind it, so drop the "N% chance" pan). Put "Live forecast on recording night" in the corner either way.
- **Hindi lines for the voice actor.** Sunita's spoken reply in shot 4 is the only unscripted audio: "पैर ठंडे हैं, और दूध नहीं पी रही।" Test this exact sentence through the parser first (it is meant to give feet cold, feeding poor, so RED). Keep a second take with the dialect form "गोड़ ठंडा बा, दूध नाहीं पियत" as a bonus clip for the editor, only if it parses.
- **Bedrock is shown as data, not as a log line.** The check-in item in DynamoDB stores `coaching_source`; show `bedrock` there (shot 5). The Lambda writes no custom log line for a successful Bedrock call, so a CloudWatch shot of the API function (START / END / REPORT for the POST /checkin invocation, 2 s) proves the call ran but does not name Bedrock. If a one-line structured log (status, coaching_source) is added to the backend before recording, use that line in CloudWatch Logs instead.
- **Deployment state.** As of the handoff the stack was not yet deployed. This script assumes everything in the console shots is real: SAM stack in ap-south-1, Amplify front end, Telegram bot, `coaching_source` is `bedrock` (not `template`). If Amplify is not live, record the front end from localhost against the real API and drop "Amplify" from shot 9.

## Recording checklist

**The day before**
- [ ] Deploy and confirm: `/health` ok, `/checkin` returns `coaching_source: "bedrock"` (if it says `template`, set BEDROCK_REGION and MODEL_ID as in docs/HANDOFF.md).
- [ ] Raise `EscalationTimeoutSeconds` to 180 so a slow tap does not escalate to the ANM mid-take. Keep it short enough that you could show the escalation if asked (docs/architecture.md).
- [ ] Make the repo public and confirm the history is inside Dec 17-20.
- [ ] Test the exact spoken Hindi sentence for shot 4 five times and keep the transcripts. Check Polly audio plays from the prompt-audio endpoint (not the browser fallback voice, which sounds different).
- [ ] Do the whole run twice without recording to learn the timings: RED to Telegram buzz should be a few seconds; RED to ASHA tap should stay under the escalation timeout.

**Right before each take**
- [ ] Re-seed: `POST /admin/seed` with the `x-admin-key` header. Ages drift with the date, and Sunita's daughter must read exactly 9 days and 1.8 kg. Also `POST /admin/backfill` so /district has a 7-night history.
- [ ] Warm the Lambdas: hit `/health`, `/tonight`, `/prompt-audio?baby_id=B01`, `/replay` and one throwaway `/checkin` on a different baby (then re-seed again, or use the mock reset). Cold starts add seconds that show up on screen.
- [ ] After re-seeding, open /asha and confirm the open-alerts list is empty, so the first RED is clearly new.
- [ ] Phone: Telegram open on the bot chat, notifications on, sound and vibration on, Do Not Disturb off, screen brightness up, phone on a soft surface so the buzz is audible on the mic. Send the bot `hi` once so it can message you.
- [ ] Second camera or phone to film the real phone (30 fps, 1080p, locked focus). Alternative: Windows Phone Link mirrored, but the physical buzz is the point.
- [ ] Screen: 1920x1080, browser zoom 110 to 125%, bookmarks bar and extensions hidden, one clean Chrome profile, dark notifications off, system clock visible or hidden consistently. Tabs ready in order: /asha, /replay, /district, EventBridge Scheduler, Step Functions state machine, DynamoDB items, CloudFormation resources, CloudWatch log group for the API function.
- [ ] Mic: USB or headset mic, 15 cm from the mouth, pop filter or a sock, recorded in a quiet room with the fan off; record at 48 kHz mono; one minute of room tone for the edit.
- [ ] Voice input: do TWO takes of the spoken Hindi answer, plus one quiet-room backup. Read the transcript on the screen after each take; keep the one that fills feet cold and feeding poor.
- [ ] Record voiceover separately from the screen capture, segment by segment, so any line can be re-done. Read from this table's Voiceover column.
- [ ] Hide secrets: the Telegram token, access keys and the admin key must not be visible (no .env, no terminal with keys, no CloudFormation parameters page). The AWS account id in the console corner is fine to blur.

**After recording**
- [ ] Total length under 2:55 on the timeline; export 1080p, upload to YouTube as unlisted or public, and open it in a signed-out private window to confirm it plays.
- [ ] Check that every AWS service named in the voiceover appeared on screen at least once (EventBridge, Step Functions, DynamoDB, CloudFormation list for the rest).
- [ ] Check captions: no long dashes, every number matches the table above, the "fictional" tag is visible in shot 1.

## Fallback cut (if AWS voice fails)

Use this only if Polly or Transcribe will not work reliably on the recording day. The loop still runs through the tap path, which is a fully supported route (three big buttons), so the story survives.

| Shot | What fails | What to do | Replacement voiceover |
|---|---|---|---|
| 4 | Transcribe job fails or times out (the page says "आवाज़ समझ नहीं आई") | Use the tap path: tap ठंडे, then "नहीं, कम पी रहा", then send. Show a Transcribe job that succeeded in an earlier take (console Transcribe > Transcription jobs, status Completed, 2 s) with the tag "Recorded earlier". | "Sunita hears three questions in Hindi, in Amazon Polly's Kajal voice. She taps her answers, or just speaks them." (19 words) |
| 4 | Polly audio does not play (the UI silently falls back to the browser voice) | Do not present the browser voice as Polly. Open S3 > the audio bucket and show the cached mp3 object, play the earlier Polly clip from a file, and say so on screen: "Polly clip recorded earlier". | Same as above. |
| 5 | Bedrock returns the fixed template (`coaching_source: template`) | Do not claim Bedrock. Say "a tested Hindi template" and cut the Bedrock lower third. Show Bedrock only if an earlier real response (with `bedrock`) exists in DynamoDB. | "The answer is RED. A rules engine built on the government's IMNCI danger signs decides, and the Hindi tells her to hold her skin to skin and that help is coming." (31 words) |
| 6 | Telegram does not buzz | Re-take. If it still fails, show the in-app alert card pulsing in /asha and the Step Functions graph, and drop "buzzes" from the line. | "Meena's alert appears. Behind it, a Step Functions execution is now waiting for her. If she does not answer in time, it goes to the ANM." (26 words) |
| any | Backend is down or too slow | Mock mode: run the front end with an empty `VITE_API_URL` (it mirrors the Python rules). The app labels this "MOCK" and the replay temperatures become fabricated, so put "Offline demo mode" on screen for the whole segment and make the AWS proof come from earlier real runs in the console (Step Functions execution history, DynamoDB items, CloudWatch). Do not present mock data as live AWS. Drop the replay and any real-forecast claim. | Add: "This part runs in offline demo mode. The AWS runs you see next are from earlier tonight." (17 words) |

Fallback word counts are approximate. After a fallback edit, re-check the total stays under 2:55. Swapping lines 4 to 6 as above changes the total by fewer than 10 words.
