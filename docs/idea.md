# Godi: no newborn left cold tonight

> **Status: DRAFT FOR APPROVAL.** Nothing gets built until Abhishek approves this file.
> Every number below is traced to a source in [research/findings.md](../research/findings.md).

---

## 1. The idea in one line

**On the coldest nights of the year, Godi tells every ASHA worker which newborn in her village to check first, and coaches the mother in Hindi before the baby gets cold.**

"Godi" (गोदी) is the mother's lap. Skin-to-skin warmth in the mother's lap (Kangaroo Mother Care) is the single most effective, zero-cost protection a small baby has against cold. The name is the solution.

---

## 2. The moment (the story we tell)

**Sunita, 22, Bahraich, Uttar Pradesh. 9:40 PM, 4 January.**

Her daughter is 9 days old and weighs 1.8 kg. She was born early in the district hospital and sent home on day 2. Tonight IMD has declared a cold wave; the night will touch 4C. The house is kachha, with a gap under the door. The baby is wrapped, but her feet are cold, and she has stopped feeding well since evening. Sunita thinks the baby is just sleepy.

Sunita doesn't know that a newborn who is cold *and* not feeding is showing two of the danger signs ASHAs are trained to act on. Her ASHA, Meena, looks after about 1,000 people. Her next scheduled home visit for this baby is on day 14, five days away. Meena has no way of knowing that tonight, of the 25 newborns in her area, Sunita's daughter is the one at risk.

**Godi closes that gap.** At 6 PM it already knew the night would be dangerous, already knew which babies were smallest and youngest, already asked each mother three simple questions in Hindi, and already put Sunita's daughter at the top of Meena's list.

---

## 3. Why this problem is real (the data)

| Fact | Number | Source |
|---|---|---|
| Newborns found cold at home, Haryana | **19% in winter vs 3% in summer** | Lunze 2013 review |
| Newborns found cold at home, UP community study | ~70% in winter vs ~20% in summer (indicative) | Lunze 2013 review |
| Death risk as body temperature falls (Nepal cohort) | **+80% for every 1C drop** | Lunze 2013 review |
| Where newborns die in India | **46% at home**, 73% in the first week | DLHS-4 |
| Preterm births in India | **3.02 million a year, the most of any country** | Lancet 2023 |
| Low birth weight share | ~17% of births | NFHS-5 |
| Neonatal mortality, worst cold-belt states | MP 33.7, UP 30.7, Rajasthan 26.0 per 1,000 | SRS 2018 |
| Mothers in UP with good thermal-care practice | only **42%**; only 20% wrap the baby in time | Amroha study |
| Winter SNCU overload (Shahdol, MP, Nov 2025) | 10 beds for 50-60 babies | Free Press Journal |

**What we will NOT claim:** "X babies die of cold every year." No reliable number exists: hypothermia is recorded as a contributor, not a cause of death. We say this openly in the video. Judges trust a team that knows the edge of its evidence.

### Why the system misses it today
1. **Visits are fixed, risk is not.** HBNC home visits happen on days 1, 3, 7, 14, 21, 28 and 42 regardless of the weather. A cold-wave night on day 10 falls between visits.
2. **Messages go one way.** Kilkari (4.1 million mothers) plays recorded advice. It never hears back that the baby's feet are cold.
3. **Devices don't scale.** Bempu's TempWatch bracelet works (Rs 2,499 per baby, grant-funded, tens of thousands of babies in 10 years), but India has 3 million preterm babies a year.
4. **No one connects the forecast to the baby.** IMD knows the cold wave is coming. The ASHA knows the babies. Nothing joins the two. We found no product that does.

---

## 4. Who it is for

| User | What they get | Why they'd use it this season |
|---|---|---|
| **Mother** (primary) | A 30-second Hindi voice check on cold nights, with three taps or a voice reply, and clear coaching in return | It answers the question she's afraid to ask: "is my baby okay tonight?" |
| **ASHA worker** | "Tonight's list": newborns ranked by risk, on a map, with red alerts pushed to her phone | She can't visit 25 babies tonight. She can visit the 3 that matter |
| **ANM / PHC** (escalation) | Alerts when a red case isn't acknowledged in time | A safety net, not more paperwork |
| **State NHM / district** (payer) | A dashboard: babies covered, red alerts, response times during each cold wave | Proof that HBNC money and ASHA time go where the risk is |

---

## 5. How it works (the closed loop)

```
  SENSE (6 PM)              COACH (6-9 PM)                  ACT (any time)
  EventBridge  ──► Lambda   Polly Hindi voice note  ──►     Red reply ──► Step Functions
  Scheduler        pulls     to each at-risk mother          escalation:
                   Open-Meteo     │                          ASHA alerted on phone
                   min-temp       ▼                          no ack in N min ──► ANM/PHC
                   per village   Mother taps or speaks       mother sees "help is coming"
                   │             (Transcribe hi-IN)               │
                   ▼                  │                           ▼
             Risk score per baby      ▼                     ASHA marks "visited, warm"
             (age, weight,       IMNCI rules engine          card turns green
             preterm, house,     GREEN / YELLOW / RED        (DynamoDB history)
             tonight's cold)          │
                   │                  ▼
                   ▼             Bedrock Nova writes the
             ASHA "tonight's     personal Hindi coaching
             list" (ranked)      (KMC, cap, socks, feed)
```

**The trust rule:** *the AI never decides.* A plain, tested rules engine that follows the government's own IMNCI danger signs decides GREEN, YELLOW or RED. Bedrock only turns that decision into warm, simple Hindi for this mother and this baby. Every RED goes to a human.

### The three questions (low literacy, tap or speak)
1. "बच्चे के पैर छूकर देखिए, गर्म हैं या ठंडे?" (Touch the baby's feet: warm or cold?)
2. "बच्चा ठीक से दूध पी रहा है?" (Is the baby feeding well?)
3. (Optional) "थर्मामीटर से तापमान?" (Thermometer reading?) An HBNC kit already includes a thermometer.

| Result | Rule (IMNCI-based) | What happens |
|---|---|---|
| GREEN | warm feet, feeding well, temp >= 36.5C | Short praise and a reminder about KMC tonight |
| YELLOW | cold feet but feeding well, or temp 35.5-36.4C | Warming steps now (skin-to-skin, cap, socks, close the gap); recheck in 1 hour; ASHA sees yellow |
| RED | not feeding, very sleepy or hard to wake, or temp < 35.5C, or cold feet and poor feeding together | ASHA alerted immediately, escalation timer starts, mother told to keep the baby skin-to-skin and that help is coming; 108 shown |

### The wow moment: "Replay last winter"
One button replays the real January 2024 cold-wave nights over the demo village, using Open-Meteo historical data. Babies' cards turn red night by night on the map, showing how many hours of warning Godi would have given. It turns "trust us" into "watch it happen".

---

## 6. Why judges will remember it (the psychology, made honest)

| Principle | How Godi uses it |
|---|---|
| **One identifiable person beats a statistic** (the identifiable victim effect) | The video opens on Sunita and her 1.8 kg daughter, not on a number. The number comes second, as proof. |
| **Stakes in the first 10 seconds** | "It is 4 degrees tonight in Bahraich. This baby is 9 days old." |
| **A live moment beats slides** | A real phone on the table buzzes with a real Telegram alert while the AWS console shows the Step Functions run. |
| **A one-line identity survives the judges' discussion** | "The app that tells the ASHA which baby to check first on a cold night." |
| **Honesty builds trust** | "Godi does not diagnose. It follows the government's protocol and hands every red case to a human." |
| **Fit the theme exactly** | It only matters in winter. Nothing about it is generic. |
| **Avoid the crowd** | Not elder care (Suraksha already won), not AQI (Vayu and Dhuaan), not fog or Secret Santa (organiser examples everyone will copy). |

### What past winners here had in common, and how Godi matches it
| Pattern in WeMakeDevs x AWS winners | Godi |
|---|---|
| A named Indian person and a specific moment (Suraksha: Amma, 72) | Sunita and her 9-day-old in Bahraich |
| A closed loop that senses, decides and acts, with escalation (Suraksha, WristHeat) | Forecast, then check-in, then IMNCI rules, then ASHA, then ANM |
| GREEN/AMBER/RED status that is easy to understand (WristHeat) | GREEN / YELLOW / RED baby cards |
| Hindi voice (Suraksha, Beacon) | Polly Kajal Hindi voice, Transcribe Hindi input |
| Many AWS services, visibly wired together | 9 services, shown in the architecture and live in the video |
| "The model never invents policy; code does" (Suraksha) | The rules engine decides, Bedrock only phrases |
| Honest limits | No death-toll claims; not a medical device |

---

## 7. Built on AWS (what the video will show)

| Service | Job in Godi |
|---|---|
| **EventBridge Scheduler** | Runs the 6 PM cold sweep every evening |
| **Lambda** (Python) | Forecast sweep, risk engine, check-in, coaching, notifications |
| **DynamoDB** | Babies, mothers, ASHAs, check-ins, alert history |
| **Step Functions** | RED escalation: ASHA, wait for ack, then ANM/PHC |
| **Amazon Bedrock** (Nova 2 Lite) | Personal Hindi coaching text, inside guardrails |
| **Amazon Polly** (Kajal, Hindi) | The voice note the mother hears |
| **Amazon Transcribe** (Hindi) | The mother can just speak her answer |
| **API Gateway + S3** | API for the apps; audio storage |
| **Amplify Hosting** | The mother app and the ASHA dashboard |

Open data: Open-Meteo forecasts and archive (free, no key). Map: OpenStreetMap via Leaflet.

---

## 8. Business model (is it viable?)

**Who pays:** whoever already pays for newborn follow-up.
1. **State health missions (NHM).** They already pay ASHAs Rs 250 per newborn for HBNC visits. Godi makes that spend smarter during the highest-risk weeks. This is a B2G sale, slow but large and repeatable.
2. **NGOs and CSR programmes** running newborn and KMC programmes (Kilkari's model reached 4.1 million mothers on donor and government money).
3. **Private maternity hospitals**, as a post-discharge "safe at home" programme for their preterm and LBW babies. It is a brand and loyalty feature, and it lowers readmissions.
4. **Partnership, not competition, with Bempu:** a TempWatch alarm could feed straight into the ASHA escalation.

**Unit economics (estimate per mother, one 42-day newborn window in winter, about 10 cold-night check-ins):**

| Cost item | Estimate |
|---|---|
| Polly voice notes (10 x ~500 characters at $16 per 1M) | ~$0.08 |
| Transcribe (10 x 15 seconds) | ~$0.06 |
| Bedrock Nova 2 Lite coaching (10 short calls) | < $0.01 |
| Lambda, DynamoDB, Step Functions, API | < $0.01 |
| WhatsApp/voice delivery in production (about 20 messages) | ~$0.05-0.15 (approximate, to verify) |
| **Total cost to serve** | **about $0.20-0.30, roughly Rs 20-25** |

**Price:** Rs 60-100 per mother-season, under the benchmarks buyers already accept:
- UP call-centre newborn follow-up: **$1.09 (about Rs 95) per case**
- Bempu bracelet: **Rs 2,499** per baby
- Field-worker-only follow-up: $5.66 per case

That leaves a gross margin of about 65-75%, and the cost falls further at scale.

**Scale path:** the same loop works for any weather-linked newborn or maternal risk. Next would be heat waves (summer dehydration) and then floods. This makes Godi a year-round "weather-aware HBNC" layer, not a one-season app.

**Honest risks to the business:** government sales cycles are long, and adoption depends on ASHAs' workload and incentives. The first customers are realistically NGOs and private hospitals; government comes after a district pilot.

---

## 9. Safety and regulation
- **Not a diagnostic device.** Under India's 2026 CDSCO software guidance, software that diagnoses or monitors in real time can count as a medical device. Godi stays on the education and referral side: it follows published IMNCI danger signs, never says "your baby is fine", and always says "if in doubt, call your ASHA or 108".
- **The human owns the decision.** Every RED goes to an ASHA, and on to the ANM if she doesn't acknowledge it.
- **Privacy.** The demo uses only fictional data, clearly labelled. In production: consent at registration, minimal data (no names needed for the risk score), and data stored in India (ap-south-1).

---

## 10. What we build in 3.5 days (scope lock)

**Must work (MVP):**
1. 6 PM cold sweep: real Open-Meteo forecast, then a ranked risk list for 25 fictional babies in one village.
2. Mother check-in: a Hindi voice prompt (Polly) and 3 taps, giving GREEN, YELLOW or RED from the rules engine, then Hindi coaching from Bedrock.
3. ASHA dashboard: tonight's list sorted by risk, a map, and a button to mark a baby "visited, warm" that turns its card green.
4. RED escalation through Step Functions, with a real Telegram alert on a phone.

**Wow (if time allows, in this order):**
1. Replay the January 2024 cold wave.
2. Voice reply through Transcribe.
3. Escalation to the ANM after an acknowledgement timeout.

**Out of scope:** SMS (blocked by DLT), real patient data, login systems beyond a demo PIN, any hardware.

---

## 11. The 3-minute video (outline)

| Time | Scene |
|---|---|
| 0:00-0:20 | Black screen, then "Bahraich. 4 January. 4 degrees tonight." Sunita's story in 3 lines. "Her baby is 9 days old." |
| 0:20-0:40 | The problem: 19% of babies are cold at home in winter vs 3% in summer; +80% death risk per degree; 46% of newborn deaths happen at home. "The forecast knows. The ASHA knows the babies. Nothing connects them." |
| 0:40-2:10 | **Live demo.** The 6 PM sweep runs (EventBridge and Lambda shown). Sunita's phone plays the Hindi voice note. She taps: feet cold, not feeding, so RED. Meena's phone buzzes (Telegram), with the Step Functions graph on screen. Meena marks "visited, skin-to-skin, warm", and the card turns green. Quick look at the Replay of last winter. |
| 2:10-2:35 | Architecture: 9 AWS services and how they connect. "The AI never decides; a protocol does." |
| 2:35-3:00 | Who pays (NHM, NGOs, hospitals), Rs 20 to serve and well under the Rs 95 benchmark, 10 lakh ASHAs. Close: "No newborn left cold tonight." |

---

## 12. Alternatives we considered (and why Godi won)

| Idea | Why not |
|---|---|
| Angithi carbon-monoxide deaths | Very emotional, but software cannot detect CO, and there's no clear payer. Kept as backup. |
| Cold-morning stroke risk for the elderly | Strong data, but the same lane as Suraksha, which already won here. |
| Frost alerts for farmers | Strong data and payer, but less emotional, and government advisories already exist. |
| Snow strandings in Himachal | No road-status data, and hotels would not want to tell guests "don't come". |
| COPD and smog | Overlaps past winners Vayu and Dhuaan. |

---

## 13. Decisions needed from Abhishek
1. **Approve the idea and the name "Godi"** (or suggest a different name).
2. **Demo persona:** fictional Sunita in Bahraich (UP), OK?
3. **Telegram as the demo channel** (you create a bot with @BotFather; it takes 2 minutes), OK?
4. After approval, I start the build: private repo `abhi-0404/godi`, AWS setup guide, thin slice today.
