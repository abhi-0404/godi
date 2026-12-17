# Godi: no newborn left cold tonight

Godi tells every ASHA worker which newborn in her village to check first on a cold night, and coaches the mother in Hindi before the baby gets cold. "Godi" is the mother's lap: skin-to-skin warmth is a small baby's cheapest protection.

## The problem

Sunita, 22, lives near Bahraich. Her daughter is 9 days old, weighs 1.8 kg, and tonight touches 4C. Her feet are cold and she is feeding badly. Sunita thinks she is sleepy. Her ASHA has 25 newborns and no way to know. (Sunita and Meena are fictional.)

In a Haryana study, 19% of newborns were cold at home in winter against 3% in summer. In a Nepal cohort, mortality rose 80% for every 1C drop in body temperature. 46% of newborn deaths in India happen at home. We do not claim a count of deaths from cold: no reliable number exists.

Home visits are fixed whatever the weather, voice-message programmes are one-way, and bracelets cost Rs 2,499 per baby. We found no product that connects the forecast to the baby.

## Who it is for

The mother (a 30-second Hindi check), the ASHA (tonight's ranked list), the ANM (escalation), and the district health officer (coverage and response times).

## What we built

At 6 PM a scheduled sweep reads the forecast and scores each baby by age, weight, preterm birth, house type and tonight's cold. The mother hears three questions in Hindi, answers by tap or speech, and gets GREEN, YELLOW or RED. A plain rules engine based on IMNCI danger signs decides the colour; the AI never decides. A RED alerts the ASHA on Telegram, and the ANM if she does not acknowledge in time. When the ASHA marks the baby visited and warm, the card turns green. "Replay last winter" re-runs the January 2024 cold wave.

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

One SAM template. Open data: Open-Meteo, OpenStreetMap.

## Accuracy and safety

Evidence is in `docs/evidence.md`. The triage rules pass 86 of 86 hand-written scenarios and all 7,776 answer combinations: 0 unsafe GREEN, 0 missed RED. A missing answer becomes YELLOW, never GREEN, and text that fails the guardrail is replaced by a fixed Hindi template. A cold-night alert at forecast 12C or below caught 96% and 99% of cold nights over two winters and five places. Weak spots, reported plainly: on 20 fresh replies the Hindi voice parser got 75% fully right and caught 7 of 11 danger signs before a second round of fixes (0 unsafe GREEN), and the text guardrail caught 4 of 12 fresh adversarial outputs at first. It is a safety net, not a proof.

## Business viability

Estimated cost to serve is about Rs 22 per mother per winter, from AWS list prices. Benchmarks: Rs 95 per case for call-centre newborn follow-up in Uttar Pradesh, Rs 2,499 for a bracelet. At Rs 60-100 per mother-season, gross margin is roughly 65-75%. Payers: state health missions (which already pay Rs 250 per newborn for home visits), NGOs, and private maternity hospitals. Government sales are slow, so NGOs and hospitals come first.

## Limitations

Fictional data only: no real mother, ASHA or speech was used. Test sets are small and ours. No paediatrician has reviewed the rules. The forecast ran about 1.3C too warm in the January 2024 cold wave, so the nightly check-in matters. Godi is not a medical device: it never diagnoses and always says to call the ASHA or 108.

## What is next

Clinician review, an NGO or district pilot, real dialect speech to measure Transcribe, WhatsApp or voice-call delivery, bracelet integration, and the same loop for heat waves.

## AI tools used

Claude Code (Anthropic), used as a coding assistant.
