# Godi PR/FAQ (Working Backwards)

Format: one-page press release, then external FAQs (what a customer asks), then internal FAQs (what a
decision maker asks). Facts come from `README.md`, `docs/idea.md`, `docs/evidence.md`,
`docs/architecture.md` and `demo/judge-faq.md`. Anything that is an estimate, a target or fictional is labelled.

The press release is written as if for a district pilot launch. **It is an illustrative document: nothing
below has been announced, piloted or tested with real mothers, ASHAs or officers.** The village, the people
and the quote are fictional.

---

## Press release

### Godi tells every ASHA worker which newborn to check first on the coldest nights, and coaches the mother in Hindi before the baby gets cold

**A weather-aware newborn safety service for India's winter, built on AWS, costs an estimated Rs 22 per mother for the whole season**

*Illustrative launch date: first cold wave of a future winter. Place: a fictional village near Bahraich, Uttar Pradesh.*

**Summary.** Godi is a service that joins the night's cold-wave forecast to each individual newborn. At 6 PM it
ranks every baby in an ASHA's area by risk, asks each mother three simple questions in spoken Hindi, decides
GREEN, YELLOW or RED with a plain rules engine that follows the government's own IMNCI danger signs, and sends
every RED to a human. It is for mothers of babies under 42 days, the ASHA workers who visit them, and the
district health officers who pay for home-based newborn care.

**The problem.** In India, 46% of newborn deaths happen at home (DLHS-4). In a Haryana study, 19% of newborns
were found cold at home in winter, against 3% in summer. In a Nepal cohort, mortality rose 80% for every 1C
drop in body temperature (both from the Lunze 2013 review). India has 3.02 million preterm births a year, the
most of any country (Lancet 2023). Home-based newborn care (HBNC) visits follow a fixed calendar, not the
weather, so a cold-wave night on day 10 falls between visits. Voice-message programmes are one-way: they never
hear that the baby's feet are cold. Bracelets at Rs 2,499 per baby do not scale to millions. The forecast
knows the night will be dangerous, and the ASHA knows the babies, but nothing joined the two. We found no
product that does (a search-based finding, not proof). We do not claim a count of babies who die of cold: no
reliable number exists.

**The solution.** Godi closes that gap in four steps.
1. **6 PM sweep.** A scheduled job reads the forecast (three weather models, with a stated confidence) and
   scores every baby by age, birth weight, preterm birth, house type and tonight's cold.
2. **Tonight's list.** The ASHA sees newborns ranked by risk, on a map, instead of 25 equal names.
3. **Three questions in Hindi.** The mother hears them and answers by tap or by speaking: are the feet warm or
   cold, is the baby feeding well, is the baby very sleepy.
4. **A rules engine decides, a human acts.** GREEN, YELLOW or RED comes from rules, never from the AI. A
   missing answer is YELLOW, never GREEN. The AI only words the coaching. A RED alerts the ASHA on her phone
   and waits for her to acknowledge. If she does not, the ANM is alerted. The mother sees a 108 button the
   whole time.

**Fictional ASHA quote (invented for this document, not a real person).** "I have 25 newborns and I cannot
visit 25 houses on a night like this. Last winter I found out about a cold baby the next morning. With Godi I
open one list, the first name is the baby I go to, and I tap one button when I have been. That is the first
time a phone has told me where to walk." (Meena, fictional ASHA, fictional village.)

**How it was checked.** The triage rules pass 86 of 86 hand-written IMNCI scenarios and an exhaustive sweep of
7,776 answer combinations, with 0 unsafe GREEN and 0 missed RED. The cold-night alert is set at a forecast of
12C or below because that caught 99% and 96% of cold nights in two backtested winters (640 nights, 5
locations). The test and evaluation numbers are in `docs/evidence.md`, including the weak ones: the voice
parser got 75.0% of fresh replies fully right and caught 7 of 11 danger signs before a second round of fixes.
This is not clinical validation.

**How to get started.** A district health officer or NGO nominates one block and one cold-wave season. Godi is
set up with the ASHAs' babies, a Telegram or (planned) WhatsApp channel for alerts, and a named ANM for
escalation. Before any real family is enrolled, a paediatrician reviews the rules and a regulatory review
confirms Godi stays on the education and referral side. The demo is live now with fictional data: see the
README, "Try it in 60 seconds".

---

## External FAQs

### From a mother

**1. What do I have to do, and do I need to read?**
You do not need to read. A Hindi voice (Amazon Polly) asks three questions: touch the baby's feet, is the baby
feeding well, is the baby very sleepy. You answer by tapping a picture or by speaking. It takes about 30
seconds. A thermometer reading is optional. (Voice input is built but not verified on the live stack; the
three-tap path is the verified route.)

**2. What if my baby is in danger? What will I see?**
If any danger sign is found, the screen turns RED, you hear short Hindi steps (keep the baby skin-to-skin, cap,
socks, close the gap), a big 108 button is shown, and the screen says your ASHA is being called. Godi never
tells you "your baby is fine". When no danger sign is found it says exactly that, "no danger sign found", and
still points you to the ASHA and 108. It says it is not a doctor's advice.

**3. What if I do not have a smartphone?**
Then today's demo does not reach you. This is the biggest reach gap. The mother page also works on the ASHA's
phone with the ASHA asking the three questions. A production path would be a Hindi voice call or WhatsApp.
None of these is built or tested.

### From an ASHA

**4. Why would I use another app?**
Only if it saves you work. It gives you one ranked list instead of 25 babies, and it alerts you only when a
mother's answers show a danger sign. Your one action is a tap on "visited, warm", which turns the card green.
We have not tested with any ASHA, and adoption depends on your workload and incentives. We name that as a
risk, not a solved problem.

**5. What happens if I do not answer an alert, or it is the middle of the night?**
The system waits for your acknowledgement for a set time (a stack parameter, 120 seconds in the demo). If it
does not get one, or your notification fails, it alerts the ANM. A failure escalates, it never quietly ends.
Limits today: the demo alert is a Telegram message, and there is no level above the ANM.

### From a district health officer

**6. What do I get, and what does it cost?**
A district dashboard: how many high-risk babies were covered, red alerts, how long ASHAs took to acknowledge,
a 7-night history, and an estimated cost to serve. The estimated cost is about Rs 22 per mother per winter,
from AWS list prices (an estimate, not an invoice). The suggested price is Rs 60 to 100 per mother-season,
which is below the benchmarks you already pay: Rs 95 per case for call-centre follow-up in Uttar Pradesh and
Rs 2,499 per bracelet.

**7. Is it a medical device, and can it say something wrong to a mother?**
We have not had a regulatory review, and a pilot needs one first. Godi stays on the education and referral
side and never diagnoses. The AI never sets the status. Its Hindi text must pass a safety check (no
reassurance, diagnosis, medicine or home remedy, no numbers other than 108) or a fixed template is spoken. Be
aware of the honest number: that check caught 30 of 30 outputs it was designed on but only 4 of 12 fresh ones
at first, so it is a safety net, not proof. No paediatrician has reviewed the rules yet.

---

## Internal FAQs

**8. What does it cost per mother, and how sure are we?**
About USD 0.20 to 0.30, roughly Rs 20 to 25, shown as about Rs 22 on the live `/district` page. The lines are:
Polly about 0.08, Transcribe about 0.06, Bedrock under 0.01, Lambda, DynamoDB, Step Functions and API under
0.01, and production message delivery about 0.05 to 0.15. All of it is an estimate from list prices for 10
check-ins in a 42-day window, and the delivery line is approximate and unverified. It leaves out support, ASHA
training and sales, which will cost more than the cloud bill. Gross margin at the suggested price is roughly
65 to 75% (estimate). Source: `docs/idea.md` section 8 and `docs/WELL_ARCHITECTED.md` section 9.

**9. Does it scale?**
On cost, yes: every service is pay per request and idle cost is near zero. Estimates from the same sources:
1,000 mothers about USD 200 to 300 a season, 100,000 mothers about USD 20,000 to 30,000, 1,000,000 mothers
about USD 200,000 to 300,000. On engineering, not yet: all babies sit in one DynamoDB partition, the sweep does
one query per baby, and the sweep Lambda has a 30 second timeout. That is fine at 25 babies and needs the
data-model changes in `docs/WELL_ARCHITECTED.md` section 4 (partition by ASHA, shard night rows, fan out the
sweep) before 100,000. Operations is the larger limit: a pilot needs ASHA onboarding and a human on call.

**10. What are the biggest risks?**
- **Clinical.** The rules encode our reading of IMNCI. Treating cold feet with a normal temperature as
  YELLOW is our choice. No paediatrician has reviewed it. The risk weights are hand-set, not fitted to outcomes.
- **Input quality.** The voice parser got 75.0% fully right on 20 fresh replies (7 of 11 danger signs caught,
  0 unsafe GREEN). Transcribe accuracy on real Bahraich speech is unmeasured. A miss becomes YELLOW, not GREEN.
- **Forecast.** In the cold winter the forecast ran about 1.3C too warm. The 12C margin was tuned on the same
  two winters.
- **Abuse.** Public write routes have no authentication, so anyone with a baby id could page an ASHA (AUDIT_LOG
  T-3). Acceptable for fictional data, a blocker for a real pilot (`docs/ORR.md`).
- **Single channel.** Telegram is the only push channel in the demo, and Bedrock is blocked on our AWS account
  (the template coach is used and labelled).
- **Adoption.** Government sales cycles are long and ASHAs are already overloaded.

**11. Why now?**
Four things line up. (1) India has 3.02 million preterm births a year and cold is a quiet contributor, while
visits follow a calendar, not the weather. (2) Hindi text to speech and speech to text are available as
managed services (Polly Kajal, Transcribe hi-IN) costing about USD 0.14 per mother per season for both by our estimate,
and a small model (Nova 2 Lite) can phrase advice cheaply. (3) Free ensemble forecasts and historical archives
let us show the January 2024 cold wave over a village with real weather. (4) Winter is the season in which the
cold-night risk exists, so the first pilot has a real, near season to aim at. We found no product joining the
forecast to the baby (a search-based finding, not proof).

**12. What are we not doing?**
- Diagnosing, or telling a mother her baby is fine.
- Letting the AI decide a status.
- Claiming deaths prevented, or a count of babies who die of cold.
- Building hardware, or replacing the ASHA, the ANM or 108.
- Handling real patient data in the demo, or SMS (blocked by India's DLT registration).
- Claiming clinical validation, a medical device status, or real-user testing.
- Anything beyond cold-wave newborn risk for the first season. Heat waves and floods come later.

**13. How will we know it worked? (success metrics)**
Proposed pilot targets. These are targets for a future pilot, not results.

| Metric | Proposed target | Why |
|---|---|---|
| High-risk babies with a check-in on cold-wave nights | 60% or more of enrolled high-risk babies | Coverage is the point of the product |
| Time from RED to ASHA acknowledgement | median under 15 minutes | Measured by the dashboard today |
| RED alerts reaching a human | 100% (ASHA, then ANM) | A RED must never end silently |
| Unsafe GREEN found in review of real check-ins | 0 | The safety bar already held on all offline evals |
| Voice answers fully correct on real speech | measure first, then set a bar | Unmeasured today; held-out result was 75.0% |
| Cost to serve per mother | at or below Rs 25 | Matches the estimate, to be checked against real bills |
| ASHA still using it after 4 weeks | to be set with ASHAs | Adoption is the main business risk |

**Recommendation.** Proceed to a supervised, small, single-block pilot with an NGO or a private hospital, after
clinician review and a regulatory check. Reshape the escalation channel (WhatsApp or voice) before any
reach claim. Stop if the review finds the rules cannot be made safe, or if ASHAs will not use it.
