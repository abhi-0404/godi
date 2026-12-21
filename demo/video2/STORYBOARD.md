# Godi demo video v2: storyboard (for approval, nothing built yet)

Length 2:51 (171 s). 11 shots. Level 3: shots 1 and 11 are Blender 3D, shots 2-10 are HTML motion graphics with real app UI.
Rules followed (saas-animation skill): every cut is a shape morph (no cross dissolves), subject dead centre, always something moving,
one continuous forward camera direction, fast then slow, word-by-word blurred-to-sharp text, one light source in 3D, real UI, clear CTA, true claims only.
Visual board: `storyboard/storyboard.html` (and `storyboard.png` once rendered, see the last section).
Palette and type from SPEC.md: Night #1B1F4B, Cream #FFF8EF, Saffron #F28C28, Red #C8372D; Inter Tight + Noto Sans Devanagari.
Voice presets are defined in `D:\Claude\media-studio\voice\presets.json`. VO pace about 2.2 words per second (Hindi slower).

## Shot list

| # | Time | Type | Frame (real assets) | On-screen line | Voice (preset) | What moves | Becomes the next shot by |
|---|---|---|---|---|---|---|---|
| 1 | 0:00-0:09 | Blender 3D | Phone on a dark surface, frost on the edge, lock screen RED. Notification text rebuilt from the real alert line in `app/asha-alert-open-top.png` | "9:40 PM. Bahraich, Uttar Pradesh." + "Fictional demo data" | alert-urgent | Macro dolly forward (85 mm, shallow DoF); phone buzzes twice at 0:05; frost creeps; one cold key light | Phone screen squashes 8%, grows to fill the frame, red fades to Cream |
| 2 | 0:09-0:25 | HTML | Typography on Cream: 19% vs 3%, then +80% | "19% cold at home in winter. 3% in summer." "+80% mortality for every 1 C drop." Sources: Lunze 2013 review (Haryana), Nepal cohort | alert-urgent | 19 counts up (fast, then ease), bars fill, +80% counts up, slow 1.00-1.05 push | The "0" of "+80%" becomes a disc, grows, floods Night |
| 3 | 0:25-0:36 | HTML | Vector Godi mark, wordmark and "गोदी" on Night (logo rebuilt, reference: top bar of `app/home-en.png`) | "Which newborn to check first, on the nights that matter." Chips: Mother, ASHA, ANM, District officer | narrator-calm | Disc settles into the bowl, word-by-word reveal, one light sweep, chips rise with 0.07 s stagger | Saffron disc grows into the phone shape on Cream |
| 4 | 0:36-0:54 | HTML | `app/mother-02-q1.png`, `mother-03-q1-cold.png`, `mother-05-q2-poor.png`, `mother-07-q3-yes.png`, `mother-08-ready-to-send.png` in a phone frame | Hindi captions with English subtitles; "Fictional demo data" | mother-warm (Hindi) + narrator-calm | Phone drifts toward camera; cursor taps Cold, Poor, Yes with ripples; Send button pulses | "Send check-in" button grows, floods RED |
| 5 | 0:54-1:12 | HTML | `app/mother-red-result.png`, then pan down `mother-red-why-tall.png` (rules fired, answers heard, confidence), `mother-red-help.png` | "RED. Danger signs: help is being called." "Why this result?" | narrator-calm + mother-warm (Hindi) | Slow push; exclamation disc pulses; constant-speed pan with saffron highlight boxes | The red exclamation disc grows and becomes the pulsing red dot on the ASHA alert card |
| 6 | 1:12-1:30 | HTML | `app/asha-alert-open-top.png`; zoom targets `asha-alert-card.png`, `asha-en-confidence-chip.png`, `asha-en-first-card.png` | "The ASHA sees it first." (UI shows the RED alert, 75% cold night, 2/3 models, 122 forecasts, Why first) | presenter-confident | One camera push gliding down the page; highlight boxes; alert SFX | "Visited, baby is warm" button grows, floods Night, becomes the first architecture node |
| 7 | 1:30-1:47 | HTML | Vector architecture diagram on Night (no real asset): EventBridge Scheduler, Lambda, DynamoDB, API Gateway, Polly, Transcribe, S3, Step Functions, Amplify, CloudWatch, X-Ray | "Built on AWS, ap-south-1 (Mumbai)" | presenter-confident | Flow line draws; services light saffron in VO order; slow push toward Step Functions | Step Functions node grows into the console card on Cream |
| 8 | 1:47-2:10 | HTML | `aws/card_scheduler.png`, `card_stepfunctions.png`, `card_dynamodb.png`, `card_xray.png`, `card_cloudwatch.png`, `card_stack.png` | Highlights: cron(0 18 * * ? *) Asia/Kolkata; SUCCEEDED 17.0 s; BABY#B03 RED; 381 traced calls; JSON log; 24 resources, all deployed | presenter-confident | Each card pushes forward; saffron box draws on the key detail; execution rows tick in | Green pill "24 resources, all deployed" grows into the green "8/8" badge |
| 9 | 2:10-2:26 | HTML | `app/trust-en-top.png`, `trust-en-evals.png`, `trust-en-full.png` (build panel) | "86/86 triage scenarios", "7,776 combinations, 0 unsafe GREEN", "511 tests", "101 of 102 confident voice answers right", "8/8"; honest note on the 75% card | presenter-confident | Push to the badge, counters tick up, highlight on the 75% card | First eval card grows into the cost card |
| 10 | 2:26-2:38 | HTML | `app/district-en-cost-crop.png` (crop to top bars), `replay-en-peak-night.png`, `toggle-hi-on.png`, `asha-hi-top.png` | "Rs 22 per mother (estimate)", "Replay: January 2024 cold wave", English/Hindi toggle | narrator-calm | Bars grow; replay lands on 11 Jan, red markers pop; toggle flips to Hindi | Toggle pill grows to a disc, floods Night, becomes the lit logo disc in 3D |
| 11 | 2:38-2:51 | Blender 3D | Godi mark as a 3D object lit by one warm key light, frost melting; transparent render over Night | "Warmth, on the nights that matter." Search box types `main.d4jg9ttpdlup1.amplifyapp.com`; `github.com/abhi-0404/godi`; "Fictional demo data. Decision support, not a medical device. Built on AWS." | close-hopeful | Dolly forward, eases to a full stop by 2:46 (no drift on the end card), frost melts, URL types with caret | End of video, 3 s hold, music fades |

## Full voiceover script

Spoken words total about 333 (301 English, 32 Hindi). Per-shot estimates use 2.2 words/s English, about 2 words/s Hindi.

**1. 0:00-0:09, alert-urgent** (15 words, about 7 s)
"Nine forty, on a cold night near Bahraich. An ASHA worker's phone lights up. Red."

**2. 0:09-0:25, alert-urgent** (31 words, about 14 s)
"In a Haryana study, nineteen percent of newborns were cold at home in winter, against three percent in summer. In Nepal, each degree of body heat lost raised mortality by eighty percent."

**3. 0:25-0:36, narrator-calm** (22 words, about 10 s)
"Godi means a mother's lap. It tells every ASHA worker which newborn to check first tonight, and coaches the mother in Hindi."

**4. 0:36-0:54, mother-warm (Hindi) and narrator-calm** (14 English + 20 Hindi words, about 16 s)
- mother-warm: "बच्चे के पैर छूकर देखिए। गर्म हैं, या ठंडे?" Subtitle: "Touch the baby's feet. Warm, or cold?"
- narrator-calm: "Three questions, by tap or voice. Sunita answers."
- mother-warm: "पैर ठंडे हैं, और बच्ची दूध ठीक से नहीं पी रही।" Subtitle: "The feet are cold, and the baby is not feeding well."
- narrator-calm: "Cold feet. Poor feeding. Very sleepy."

**5. 0:54-1:12, narrator-calm then mother-warm (Hindi)** (24 English + 12 Hindi words, about 17 s)
- narrator-calm: "Red. Fixed WHO and UNICEF newborn rules decide the colour. The AI never decides, and Godi shows exactly why, and how sure it is."
- mother-warm: "आशा दीदी को अभी बुलाया जा रहा है। मदद आ रही है।" Subtitle: "Asha didi is being called now. Help is coming."

**6. 1:12-1:30, presenter-confident** (37 words, about 17 s)
"Meena, the ASHA, sees the alert appear, with Visited and Referred one tap away. Tonight's list is ranked by risk, and each baby shows why. The forecast shows its own confidence: three models, two of three agree."

**7. 1:30-1:47, presenter-confident** (36 words, about 16.4 s)
"Godi runs on AWS in Mumbai. EventBridge Scheduler starts the six PM sweep. Lambda and DynamoDB score every baby. Polly speaks Hindi to the mother. Step Functions escalates to the ANM if the ASHA never replies."

**8. 1:47-2:10, presenter-confident** (49 words, about 22 s)
"Here is our own account. A schedule at eighteen hundred, India time. A RED escalation that succeeded in seventeen seconds, from check-in to ASHA visit. The check-ins stored in DynamoDB. X-Ray traced three hundred eighty-one calls, no errors. Structured logs in CloudWatch. All twenty-four resources, from one SAM template."

**9. 2:10-2:26, presenter-confident** (31 words, about 14 s)
"Every number on the Trust page is a test you can re-run. Eighty-six of eighty-six triage scenarios. Seven thousand seven hundred seventy-six answer combinations, zero unsafe greens. Five hundred eleven tests."

**10. 2:26-2:38, narrator-calm** (22 words, about 10 s)
"For a district, an estimated twenty-two rupees per mother per winter. Replay the January 2024 cold wave. English or Hindi, one tap."

**11. 2:38-2:51, close-hopeful** (20 words, about 10 s at the slow pace)
"Godi. Because the coldest nights should never catch a newborn alone. Try it live, or read the code on GitHub."

## Claim check (every figure traces to SPEC.md facts, the writeup, or a screenshot)

| Claim | Source |
|---|---|
| 19% cold at home in winter vs 3% in summer; +80% mortality per 1 C | SPEC facts (Lunze 2013 review, Haryana; Nepal cohort); writeup "The problem" |
| 75% cold night, 2/3 models agree, 122 forecasts from 3 models | `app/asha-en-confidence-chip.png`, SPEC |
| Scheduler cron(0 18 * * ? *) Asia/Kolkata ENABLED | `aws/card_scheduler.png` |
| Step Functions SUCCEEDED in 17.0 s | `aws/card_stepfunctions.png` |
| 381 traced calls, avg 122 ms | `aws/card_xray.png` |
| 24 resources, all deployed (SAM stack) | `aws/card_stack.png` |
| 86/86 scenarios, 7,776 combinations with 0 unsafe GREEN, 511 tests, 101 of 102, 8/8 | SPEC facts, writeup, Trust page |
| Rs 22 per mother, estimate | `app/district-en-cost-crop.png`, writeup "Business viability" |
| Not said or shown: "coached by Bedrock" (blocked), a temperature in shot 1, any death count from cold | SPEC, writeup |

## Flags before building

1. The app UI was polished after the screenshots were taken: re-capture shots 4, 5, 6, 9 and 10 with the capture scripts in `demo/video/capture/`.
2. Hindi lines (shots 4 and 5) need a native check before recording.
3. Shot 8 uses cards drawn from AWS CLI output (labelled so on screen). Real console clips (Lambda logs, X-Ray trace, DynamoDB items) would prove "runs on AWS" more strongly. Cards are the fallback.
4. Shot 1 notification, the phone frame and the Godi logo are rebuilt as vector, not cropped from screenshots.
5. Shot 1 shows no temperature: the demo app shows 9 C tonight, the writeup story says 4 C.
6. The cost crop in shot 10 must not include the line that mentions Bedrock cost items.
7. The presenter-confident voice is male and the others female: it is a deliberate handover for the AWS and trust block (shots 6-9). Change it if it jars.
8. Time: AWS proof sits at 1:30-2:10 rather than 1:50-2:25. It is early on purpose to leave room for the trust and impact beats.
9. The storyboard frames reference the real screenshots by relative path (`../../video/assets/...`), they were not copied into `storyboard/frames/`.
10. Not approved yet: do not build, render or run Blender until the user says yes.

## PNG render

Run from `demo/video2/storyboard/`: `node shoot.cjs` (Playwright from `demo/video/node_modules`, Chromium, 1920 wide, fullPage) to write `storyboard.png`.
