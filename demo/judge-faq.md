# Godi: 12 hard questions and honest answers

Every number below is from `docs/evidence.md`, `docs/idea.md`, `docs/architecture.md` or `research/findings.md`. Where we do not know, the answer says so.

## 1. How many babies actually die of cold?

We do not know, and we do not claim a number. Hypothermia is recorded as a contributor, not a cause of death. What is measured: in a Haryana study 19% of newborns were cold at home in winter against 3% in summer; in a Nepal cohort mortality rose 80% for every 1C drop in body temperature; 46% of newborn deaths in India happen at home (Lunze 2013 review, DLHS-4). Godi's claim is narrower: it gets the right baby looked at on the right night.

## 2. Isn't this a medical device?

Possibly, if it were pushed that way, and we have not had a regulatory review. India's 2026 CDSCO software guidance puts wellness and education software outside the rules, and real-time monitoring or clinical decision tools may be inside. We stay on the education and referral side: the rules follow published IMNCI danger signs, the app says "no danger sign found" rather than "your baby is fine", it points to the ASHA and 108, and every RED goes to a human. The screen says "यह डॉक्टर की सलाह नहीं है". A real pilot would need that review first. On privacy: the demo uses only fictional data; production would need consent, minimal data and storage in India (ap-south-1).

## 3. Why would an ASHA use another app?

She would not use it as "another app" if it only adds work, which is the real risk. What it gives her is one ranked list instead of 25 babies, and an alert only when a mother's answers show a danger sign. Her only action is one tap ("visited, warm"). The alert reaches her on Telegram in the demo; a production channel would be WhatsApp or a voice call. We have not tested with any ASHA, and adoption depends on her workload and incentives. We name that as a business risk.

## 4. What if the mother has no smartphone?

Then today's demo does not reach her. Kilkari already reaches 4.1 million mothers by voice calls, so the production path is a Hindi voice call or WhatsApp rather than an app. The mother page also works on the ASHA's phone, with the ASHA asking the three questions. SMS is blocked for us by India's DLT registration. None of these is built or tested.

## 5. Why not just send IMD alerts?

An IMD alert is about a place, not a baby. Cold nights are common: in the two winters we tested, 45% and 82% of nights in five cold-belt places were at or below 10C. A weather flag alone does not tell an ASHA which baby to visit. The ranking comes from age, birth weight, preterm birth, house type and the mother's answers that night. We found no product that joins the forecast to the baby (a search-based finding, not proof).

## 6. How do you know the risk score weights are right?

We do not. The points (for example, 0-7 days adds 25, birth weight under 1,500 g adds 30) are hand-set from well-known risk factors, not fitted to outcomes, and no outcome data exists for them. The score only decides who is looked at first. The GREEN, YELLOW or RED status comes from the IMNCI rules, not from the score. Calibration needs pilot data and clinician review, and it is first on the next-steps list.

## 7. What does it cost at state scale?

Estimated cost to serve is about Rs 22 per mother for a winter (about 10 check-ins), from AWS list prices, with message delivery as an approximate line. Plain arithmetic: 1 lakh mothers is about Rs 22 lakh a winter, against Rs 95 lakh at the Rs 95 per case call-centre benchmark in Uttar Pradesh. We do not quote a state-wide number because annual births are not verified in our research. That estimate also leaves out support, ASHA training and sales, which will cost more than the cloud bill. We would charge Rs 60-100 per mother-season (gross margin roughly 65-75%). Payers: state health missions (already paying Rs 250 per newborn for home visits), NGOs, private hospitals.

## 8. What if the weather forecast is wrong?

It was, in the cold winter: in January 2024 the forecast ran about 1.3C too warm, and an alert at 10C missed 25% of cold nights. We moved the alert to forecast 12C or below, which caught 96% and 99% of cold nights in the two winters, at the cost of flagging about three nights in four in the mild one. That margin was tuned on the same two winters, so it is a choice, not a proof. It is also why the nightly mother check-in exists: weather alone is not the decision.

## 9. Can the AI say something dangerous to a mother?

The model never sets the status; the rules engine does. Bedrock only phrases a fixed set of actions in Hindi. Its text must pass a guardrail (no reassurance, diagnosis, medicine, home remedy, numbers other than 108) or a fixed template is spoken instead. The honest numbers: the guardrail caught 30 of 30 adversarial outputs it was designed on, but only 4 of 12 fresh ones at first, and the list was then extended. A phrase list cannot be complete, so treat it as a safety net. When the evidence page was written, the live Bedrock safety run (20 scenarios) had not been run.

## 10. How good is the Hindi voice input, with dialects?

Good on the cases we wrote, weaker on new ones. On 125 labelled replies the parser went from 80.8% to 96.8% fully right after fixes, but those replies designed the fixes. On 20 fresh replies it got 75% fully right and caught 7 of 11 danger signs; after a second round, 95% and 10 of 11, but that set is now used up. Unsafe GREEN was 0 in every run, because an unclear answer becomes YELLOW. Transcribe word error rate on real Bahraich speech is unmeasured. The three-tap path is always there.

## 11. What happens when the ASHA does not respond?

A Step Functions execution waits for her acknowledgement (`waitForTaskToken`). If the timeout passes, or her notification fails, it alerts the ANM. The mother's screen shows "calling your ASHA" and a 108 button the whole time. The timeout is a stack parameter (`EscalationTimeoutSeconds`). Limits: in the demo the ANM is a Telegram message, not a phone call, and there is no level above her.

## 12. What is real and what is simulated?

Real: the AWS stack in ap-south-1 (EventBridge, Lambda, API Gateway, DynamoDB, Step Functions, Bedrock, Polly, Transcribe, S3), the Open-Meteo forecast and history, the Telegram alert, and the rules, which have 387 backend tests behind them. Simulated: the village, 25 babies, the ASHA and ANM, and Sunita. The January 2024 replay uses real weather over fictional babies. The front end also has an offline mock mode, and it labels itself MOCK. No real mother, ASHA or speech was used, and the evidence is in `docs/evidence.md`.
