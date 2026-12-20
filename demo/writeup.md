# Godi: no newborn left cold tonight

Godi tells every ASHA worker which newborn in her village to check first on a cold night, and coaches the mother in Hindi before the baby gets cold. "Godi" is the mother's lap: skin-to-skin warmth is a small baby's cheapest protection.

## The problem

Sunita, 22, lives near Bahraich. Her daughter is 9 days old, weighs 1.8 kg, and tonight touches 4C. Her feet are cold and she is feeding badly. Sunita thinks she is sleepy. Her ASHA has 25 newborns and no way to know. (Sunita and Meena are fictional.)

In a Haryana study, 19% of newborns were cold at home in winter against 3% in summer. In a Nepal cohort, mortality rose 80% for every 1C drop in body temperature. 46% of newborn deaths in India happen at home. We do not claim a count of deaths from cold: no reliable number exists.

Home visits are fixed whatever the weather, voice-message programmes are one-way, and bracelets cost Rs 2,499 per baby. We found no product that connects the forecast to the baby.

## Who it is for

The mother (a 30-second Hindi check), the ASHA (tonight's ranked list), the ANM (escalation), and the district health officer (coverage and response times).

## What we built

At 6 PM a scheduled sweep reads the forecast and scores each baby by age, weight, preterm birth, house type and tonight's cold. The mother hears three questions in Hindi, answers by tap or speech, and gets GREEN, YELLOW or RED. A plain rules engine based on IMNCI danger signs decides the colour; the AI never decides. A RED alerts the ASHA on Telegram, and the ANM if she does not acknowledge in time. When the ASHA marks the baby visited and warm, the card turns green. "Replay last winter" re-runs the January 2024 cold wave. The district page shows coverage, response times and the cost per mother. The whole app has an English and Hindi toggle.

Every answer shows how sure it is. The "Why this result" panel lists the rules that fired and which answers were heard by voice, and how confidently. A voice answer heard with low confidence is asked again instead of guessed (answers heard at 0.9 confidence or more were right 101 of 102 times). The ASHA's banner gives the chance of a cold night from 122 forecasts across 3 weather models, and how many models agree. The Trust page (`/quality`) serves 8 re-runnable evaluations live from the API, all passing, with sample sizes and targets.

## Where AWS fits

| Service | Job |
|---|---|
| EventBridge Scheduler | Runs the 6 PM sweep daily |
| Lambda | Sweep, risk score, check-in, notifications |
| API Gateway | HTTP API for the apps |
| DynamoDB | Babies, check-ins, nightly risk, alerts |
| Step Functions | RED escalation: ASHA, wait for acknowledgement, then ANM |
| Bedrock (Nova 2 Lite) | Writes the Hindi coaching, inside a guardrail |
| Polly (Kajal) | The Hindi voice the mother hears |
| Transcribe (hi-IN) | Turns her spoken answer into text |
| S3 | Audio storage |
| Amplify Hosting | Mother app and ASHA dashboard |
| CloudWatch | JSON logs, the `godi-live` dashboard and alarms (API 5xx, failed escalation, sweep errors) |
| X-Ray | Active tracing on every Lambda and the escalation state machine |

One SAM template. Open data: Open-Meteo, OpenStreetMap.

## Accuracy and safety

Evidence is in `docs/evidence.md`. 511 backend tests pass in CI. The triage rules pass 86 of 86 hand-written scenarios and all 7,776 answer combinations: 0 unsafe GREEN, 0 missed RED. A missing answer becomes YELLOW, never GREEN, and text that fails the guardrail is replaced by a fixed Hindi template. A cold-night alert at forecast 12C or below caught 96% and 99% of cold nights over two winters and five places. Weak spots, reported plainly: on 20 fresh replies the Hindi voice parser got 75% fully right and caught 7 of 11 danger signs before a second round of fixes (0 unsafe GREEN), and the text guardrail caught 4 of 12 fresh adversarial outputs at first. It is a safety net, not a proof.

## Business viability

Estimated cost to serve is about Rs 22 per mother per winter, from AWS list prices. Benchmarks: Rs 95 per case for call-centre newborn follow-up in Uttar Pradesh, Rs 2,499 for a bracelet. At Rs 60-100 per mother-season, gross margin is roughly 65-75%. Payers: state health missions (which already pay Rs 250 per newborn for home visits), NGOs, and private maternity hospitals. Government sales are slow, so NGOs and hospitals come first.

## What broke and what we changed

Six things went wrong during the build. Each one changed the product or how we describe it. The rule map is in `docs/SAFETY.md` and the numbers are in `docs/evidence.md` and `docs/AUDIT_LOG.md`.

1. **Bedrock said "Operation not allowed".** Every Converse call failed on this new account, for every model and region, even with admin credentials. It is an account-level limit, not a code bug. We opened an AWS Support case (category Bedrock Allowlisting) on 20 Dec and it is still open. The product keeps working: the coach falls back to a fixed Hindi template for the status, and a live RED rehearsal returned `coaching_source: "template"`. We added a chip on the YELLOW and RED cards that says where the words came from, so the app never claims AI wording it did not use. If Bedrock is enabled the chip switches to "Coached by Amazon Bedrock" by itself. What this costs us: the live Bedrock safety run has not been done, so there is no measured number for how often Nova's first answer passes our checks.
2. **CORS was open, then pinned.** The API's allowed origin fell back to any origin. On 20 Dec we pinned it to the Amplify URL through the `FrontendOrigin` template parameter. The live check shows the Amplify origin allowed and a foreign origin getting no allow header.
3. **Amplify returned 404 for every asset.** The frontend zip was built with PowerShell `Compress-Archive`, which writes backslash paths, and Amplify could not find the files. We now build the zip with Python `zipfile` using forward slashes, and the redeploy steps in `docs/HANDOFF.md` say so.
4. **The voice parser fell from 96.8% to 75%.** On the 125 replies we used to design the parser, all four answers were right 96.8% of the time. On 20 new replies written afterwards it was 75.0% (15 of 20), and it caught only 7 of 11 danger signs, with 3 missed REDs. There was no unsafe GREEN, because a missed answer becomes YELLOW. We fixed the misses (95.0% and 10 of 11), but those 20 replies are now used up, so we do not claim 95% until a third set exists. We also added a confidence to every spoken answer: a doubtful reassuring answer is treated as unanswered, and a doubtful danger sign still counts.
5. **The coaching guard caught only 4 of 12 fresh unsafe outputs.** The first strengthened phrase list scored 4 of 12 (33.3%) on outputs written after it was designed. A phrase list cannot be complete, so we stopped relying on one: every coaching text now passes 10 output checks (no medicine or dose, no diagnosis or reassurance, skin-to-skin advice, ASHA named or called, 108 for RED, length, Hindi script, no links or phone numbers, plain spoken text), and model text is served only when two samples agree. On 16 new unsafe outputs written after the checks, 12 were caught (75%). The 4 misses are implicit reassurance, unsafe sleep advice and an unlisted home remedy. The fixed template is the safety net for those.
6. **Our tester paged a real RED.** During the live API audit, a test string containing `set lethargic=false` was read by the parser as the danger sign "lethargic" (it fails towards caution), which produced a RED for a demo baby, opened an alert and, with Telegram live, most likely sent a real alert. The tester acknowledged it through the visit route within minutes and rewrote the test to avoid danger words. The audit also showed the deeper issue: `/checkin`, `/visit` and `/ack` have no authentication, so anyone with the URL can page the ASHA. That is listed in `docs/SAFETY.md` as a known gap, with Cognito and signed per-baby links as the production fix. Spam is bounded to one open alert per baby, and the API stage is throttled.

## Limitations

Fictional data only: no real mother, ASHA or speech was used. Test sets are small and ours. No paediatrician has reviewed the rules. The forecast ran about 1.3C too warm in the January 2024 cold wave, so the nightly check-in matters. Godi is not a medical device: it never diagnoses and always says to call the ASHA or 108.

## What is next

Clinician review, an NGO or district pilot, real dialect speech to measure Transcribe, WhatsApp or voice-call delivery, bracelet integration, and the same loop for heat waves.

## AI tools used

Claude Code (Anthropic), used as a coding assistant.
