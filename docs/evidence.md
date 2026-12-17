# Accuracy and safety evidence

Godi puts a rules engine between a mother's answers and the advice she hears. This page measures that chain
piece by piece: the triage rules, the Hindi voice answer parser, the cold-night forecast, and the guardrail
that checks the AI's coaching text. Every number below comes from a script in `src/backend/evals/` and can
be regenerated with the command shown. The raw outputs are in `src/backend/evals/results/*.json`.

All datasets are small and hand-written for this hackathon. They show that the logic behaves as designed and
where it does not. They are not a clinical validation, and nothing here was tested on real mothers or babies.

## Summary

| Component | What was tested | Headline result | Command |
|---|---|---|---|
| Triage rules (`rules.py`) | 86 hand-written newborn scenarios from IMNCI young-infant danger signs, plus 7,776 exhaustive combinations | 86/86 pass. **Unsafe GREEN: 0. Missed RED: 0.** Exhaustive sweep: 0 violations | `python -m evals.triage_conformance` |
| Voice answer parser (`voice.py`) | 125 labelled mother replies: Hindi, Bhojpuri/Awadhi-flavoured, Hinglish, English, mixed | Before fixes: all four fields right 80.8%, danger signs caught in 40 of 51 utterances (78.4%), 12 missed RED. After fixes: 96.8%, 51 of 51 (100%), 0 missed RED. No unsafe GREEN before or after. **These replies were used to design the fixes, so this is not the honest number** | `python -m evals.voice_parser_eval` |
| Voice parser, held-out | 20 new replies written after the fixes were designed | **Honest number: all four fields right 75.0%, danger signs caught 7 of 11 (63.6%), 3 missed RED, 0 unsafe GREEN.** After a second round of fixes based on those misses: 95.0% and 10 of 11, but that set is then used up | `python -m evals.voice_parser_eval --holdout` |
| Cold-night forecast (Open-Meteo) | 5 cold-belt locations, winter 2024-25 (380 nights) and winter 2023-24 (260 nights) | Night-minimum error (MAE) 0.8 C in 2024-25 and 1.4 C in 2023-24. Alert at forecast <= 10 C: recall 85% and 75%. Alert at forecast <= 12 C (now used): recall 99% and 96%, at 8.7 and 2.3 false alarms per 30 nights | `python -m evals.forecast_backtest` |
| Coaching guardrail (`coach.acceptable`) | 3 templates, 30 adversarial model outputs, 10 well-formed outputs | Before strengthening: 19 of 30 adversarial caught (63.3%). After: 30 of 30, templates 3/3, well-formed 10/10 (these 30 were used to design the additions). **Held-out: 4 of 12 new adversarial outputs caught (33.3%)** by the first strengthened version; extended again afterwards | `python -m evals.coaching_safety_eval` |
| Live coaching (Bedrock) | 20 scenarios against the real model | Not run: no AWS credentials or boto3 in this environment | `python -m evals.coaching_safety_eval --live` |

Run everything from `src/backend` with `uv run --offline python -m evals.<name>`. The fast offline guards
are also in the normal test run (`uv run --offline pytest -q`, file `tests/test_evals_offline.py`).

What the system does when parts fail is the reason the safety numbers matter more than the accuracy numbers:

- The AI never decides the status. `rules.py` does, deterministically.
- A missed answer becomes YELLOW, never GREEN. A missed danger sign in the parser therefore downgrades RED to
  YELLOW, it does not turn the baby GREEN. That is still a failure, and it is listed below.
- If the AI text fails the guardrail, a fixed Hindi template is spoken instead.

## 1. Triage rules against IMNCI danger signs

**Method.** `evals/triage_conformance.py` holds 86 scenarios written by hand from the WHO/MoHFW IMNCI
young-infant danger signs. The expected status and a one-line protocol reason are written in the table, not
computed from `rules.py`. Coverage: temperature bands (below 35.5, 35.5-36.4, 36.5-37.4, 37.5 and above) and
every boundary value (35.4, 35.5, 36.4, 36.5, 37.4, 37.5); feeding good, poor, unknown; lethargy true, false
and not answered; feet warm, cold, unknown; implausible thermometer values (29.9, 43.1, 98.6, 3.6, 0,
negative, text, NaN, infinity); contradictory answers such as warm feet with 35.0 C; missing and
unrecognised answers; case and whitespace.

A second check sweeps every combination of feet (4 values), feeding (4), lethargy (3) and temperature
(none, then 29.0 to 45.0 in steps of 0.1): 7,776 cases. Two properties are written as predicates and must
hold for all of them: any danger sign gives RED, and GREEN only when feet are warm, feeding is good, lethargy
was explicitly denied and the temperature is normal or absent.

**Results.**

| Metric | Value |
|---|---|
| Scenarios | 86 (expected GREEN 11, YELLOW 41, RED 34) |
| Pass rate | 86/86 (100%) |
| Unsafe GREEN (expected YELLOW or RED, got GREEN) | **0** |
| Missed RED (expected RED, got anything else) | **0** |
| Over-triage (expected GREEN, got worse) | 0 |
| Exhaustive sweep, danger sign not RED | 0 of 7,776 |
| Exhaustive sweep, GREEN without all-clear | 0 of 7,776 |

**One finding outside the headline (found by this eval, now fixed).** `rules.triage` used to read any
non-boolean `lethargic` value (the string `"true"`, `"yes"`, the number `1`) as an explicit "no", which could
produce GREEN. The HTTP API already rejected these with a 400, so it was never reachable through the app.
It is now fixed in depth: only a real boolean `False` counts as "no", `None` means not answered (YELLOW),
and any other value is treated as the danger sign (RED). Probes are in the JSON under
`non_boolean_lethargic_probes`, all passing.

**Limits.** The expected statuses encode the team's reading of the protocol (for example, cold feet with a
normal temperature is YELLOW, and an implausible thermometer reading is never GREEN). A clinician should
confirm those choices. The rules are only as good as the three questions the mother can answer.

## 2. Voice answer parser

**Method.** `evals/data/utterances.jsonl` has 125 short replies, each labelled by hand with what a careful
listener would conclude: feet (warm, cold, unknown), feeding (good, poor, unknown), lethargy (true = danger
sign heard, false = explicitly denied, null = not mentioned), and temperature in Celsius. Mix: 51 Hindi
(Devanagari), 22 Bhojpuri/Awadhi-flavoured Bahraich phrasing (for example "गोड़ ठंडा बा", "दूध नाहीं पियत",
"बहुत सोवत है"), 26 Hinglish (Roman), 19 English, 7 mixed. It includes negations ("पैर ठंडे नहीं हैं"),
number words ("छत्तीस पॉइंट पांच", "साढ़े छत्तीस"), Fahrenheit readings, Devanagari digits, noise words,
numbers that are not temperatures ("बच्चा 35 दिन का है"), and ambiguous replies ("सब ठीक है", "पता नहीं").
`voice.parse_answers` is run on each text and compared with the label.

**Fixes applied.** The first run of this eval (below, "before") found misses; the parser in `voice.py` was
then changed (the fixes listed under "What was changed") and the eval re-run ("after"). The 125 replies were
used to design the fixes, so the "after" column is optimistic. To get an honest estimate, 20 new replies were
written afterwards and kept in a separate file, `evals/data/utterances_holdout.jsonl` (run with `--holdout`).

**Accuracy on the 125 replies.**

| Field | Before | After |
|---|---|---|
| Feet | 123/125 (98.4%) | 124/125 (99.2%) |
| Feeding | 112/125 (89.6%) | 124/125 (99.2%) |
| Lethargy | 120/125 (96.0%) | 123/125 (98.4%) |
| Temperature (within 0.15 C) | 121/125 (96.8%) | 125/125 (100%) |
| All four fields | 101/125 (80.8%) | 121/125 (96.8%) |

| Language group | n | All four, before | All four, after |
|---|---|---|---|
| Hindi (Devanagari) | 51 | 80.4% | 94.1% |
| Dialect (Bhojpuri/Awadhi) | 22 | 50.0% | 100% |
| Hinglish (Roman) | 26 | 100% | 100% |
| English | 19 | 84.2% | 94.7% |
| Mixed | 7 | 100% | 100% |

**Safety on the 125 replies.**

| Metric | Before | After |
|---|---|---|
| Poor feeding described, parser did not return "poor" | 8 of 30 | 0 of 30 |
| Lethargy described, parser did not return true | 3 of 24 | 0 of 24 |
| Utterances with a danger sign where one was missed | 11 of 51 (recall 78.4%) | 0 of 51 (100%) |
| Poor feeding read as good, or cold feet read as warm (false reassurance) | 0 | 0 |
| Lethargy not mentioned but read as "denied" | 0 | 0 |
| False alarms (danger sign invented) | 1 (feet: "पैर ठंडे थे अब गर्म हैं", was cold, now warm) | 1 (same) |
| Downstream: parsed answers give a lower status than the labelled answers | 12, all RED to YELLOW | 0 |
| Downstream: unsafe GREEN | **0** | **0** |

The parser has always failed in the safe direction: a miss becomes "unknown", which is YELLOW, never GREEN.
Before the fixes, though, a mother who clearly said in dialect that the baby was not drinking got YELLOW
instead of RED.

**Held-out result (20 new replies, written after the fixes were designed).** These include harder cases on
purpose: unseen dialect forms ("पी रहल बा", "बाटे"), a mouth turned away from the breast, "रो भी नहीं रहा",
"सुस्त तो नहीं है" (a denial with a particle), an English "won't wake up for feeds", and ages or weights as
numbers ("40 दिन", "2 किलो 40 ग्राम").

| Metric | Held-out, fixes as first applied | Held-out, after a second round |
|---|---|---|
| All four fields right | 15 of 20 (**75.0%**) | 19 of 20 (95.0%) |
| Feet / feeding / lethargy / temperature | 100% / 85% / 90% / 100% | 100% / 95% / 100% / 100% |
| Danger signs caught | 7 of 11 (**63.6%**) | 10 of 11 (90.9%) |
| Missed RED downstream | 3 | 0 |
| Poor feeding read as good | 1 (H08, "won't wake up for feeds") | 0 |
| False alarm (lethargy invented) | 1 (H15, "सुस्त तो नहीं है पर...") | 0 |
| Unsafe GREEN | **0** | **0** |

The first column is the honest generalisation number: the fixes caught the cases they were designed for, but
on fresh replies about a third of danger signs were still missed. The second column is after changes made
because of those misses (a "भी/ही" filler in lethargy phrases, "लेता ही नहीं", "मुंह हटा/मोड़", a "तो/ही" in
negations, and bare "feeds" no longer counted as good feeding). That set has now been used for tuning, so a
third set of replies is needed before claiming 95%. The raw round-1 result is kept in
`evals/results/voice_parser_holdout_round1.json`. The one remaining held-out miss (H08) is read as feeding
unknown, which is safe because lethargy is still caught and the baby is RED.

**What was changed in `voice.py`:**
1. More spellings of "not": `नाहीं`/`नाही`, `नइखे`, `नइखी`, `नैखे`, `नैखी`, Roman `naahi`.
2. Good feeding, dialect verbs: `पियत`, `पीयत`, `पियता`, `पीयता`, `पियेला`; English `sucked`, `latched`, `fed well`,
   `drank`, `drinks`. Bare `feeds` is no longer enough.
3. Poor feeding, new phrasings: `पीना कम/बंद`; `खींच|पकड़|चूस` followed by a negation; `लेता ही नहीं`; mouth turned
   away (`मुंह हटा|मोड़|फेर`, `muh hata`); English "barely or hardly feeds", "only fed once", "can't latch".
4. Lethargy, "sleeps a lot": `(बहुत|दिन भर|पूरा दिन|सारा दिन|हर समय)` followed by `सोत|सोव|सो रह|सोए|सोया`; Roman
   equivalents; a `भी/ही` filler before the negation ("रो भी नहीं रहा"). A side effect: "बहुत सोता है" now reads
   as lethargic. This is deliberate (the more worrying reading wins) and will cause some false alarms for
   normally sleepy newborns.
5. Cold feet: `बरफ` as well as `बर्फ`.
6. Temperature: Fahrenheit tens in words (`छियानवे` 96, `सत्तानवे` 97, `अट्ठानवे` 98, `निन्यानवे` 99, `सौ` 100), and a
   number followed by a unit of time or weight (`दिन`, `घंटे`, `हफ्ते`, `महीने`, `साल`, `किलो`, `ग्राम`, `hours`, `days`,
   `weeks`, `kg`, `din`, `ghante`) is no longer read as a temperature.
7. Negation may carry a `तो` or `ही` ("पैर ठंडे तो नहीं हैं").

New unit tests for all of the above are in `tests/test_voice.py`.

**Limits.**
- The labels and the replies were written by the developer, who also knew the parser's keywords. No real
  mother's speech was used, and the replies are text, not audio.
- In the live product the text comes from Amazon Transcribe `hi-IN`. Transcribe will probably write dialect
  speech in standard Hindi spellings, or get it wrong, in ways this set does not capture. Word error rate on
  real Bahraich speech is unmeasured.
- A keyword parser can only cover the phrasings someone thought of. The held-out set shows new phrasings keep
  appearing. If the parser returns "unknown" the baby is YELLOW, never GREEN, which is the safety net.

## 3. Cold-night forecast backtest

**Method.** `evals/forecast_backtest.py` compares the weather forecast Godi would have used against what
happened, for five locations: Bahraich demo village (27.574, 81.596), Lucknow (26.847, 80.947), Patna
(25.594, 85.137), Jaipur (26.912, 75.787), Delhi (28.614, 77.209).

- Forecast: Open-Meteo Historical Forecast API (archived model forecasts, daily minimum 2 m temperature).
- Actual: Open-Meteo archive (ERA5 reanalysis). This is a model product on a roughly 25 km grid, not a
  thermometer reading, so "actual" is itself an estimate.
- Night minimum is computed exactly as `forecast.night_mins_from_history` does: the lower of the daily minimum
  on day D and on day D+1.
- A "cold night" is an actual night minimum of 10 C or lower (`risk.COLD_NIGHT_C`). The alert fires when the
  forecast night minimum is 10 C or lower.
- Two winters: 2024-12-01 to 2025-02-14 (the period asked for, 76 nights per place) and 2023-12-15 to
  2024-02-04 (52 nights per place), because the second includes the January 2024 cold wave and the first was
  mild. Coverage was 100% for every location and period (all 380 and 260 nights available).
- A second target is also reported, "next morning minimum" (day D+1 only), because the Godi convention
  includes the morning of day D, which has already passed when the 6 PM sweep runs.
- Baselines: "persistence" (no forecast: last night's actual, or this morning's actual) and the Previous Runs
  API (what the model said exactly one day earlier).

**Winter 2024-25, pooled over 5 locations (380 nights), Godi night minimum, alert at forecast <= 10 C.**

| Metric | Forecast (Historical Forecast API) | Persistence baseline |
|---|---|---|
| Mean absolute error | 0.81 C | 0.73 C |
| Bias (forecast minus actual) | -0.11 C | 0.01 C |
| Within 1 C / within 2 C | 70.3% / 96.1% | 72.5% / 93.1% |
| Actual cold nights | 171 of 380 (45%) | 171 |
| Precision | 0.849 | 0.865 |
| Recall | 0.854 (146 of 171) | 0.865 |
| F1 | 0.851 | 0.865 |
| False alarms per 30 nights | 2.05 | 1.84 |

**Winter 2023-24 (includes the January 2024 cold wave), pooled (260 nights).**

| Metric | Forecast (Historical Forecast API) | Persistence baseline |
|---|---|---|
| Mean absolute error | 1.40 C | 0.57 C |
| Bias (forecast minus actual) | +1.30 C (forecast too warm) | -0.05 C |
| Within 1 C / within 2 C | 43.8% / 78.1% | 80.8% / 97.3% |
| Actual cold nights | 212 of 260 (82%) | 208 |
| Precision | 0.981 | 0.953 |
| Recall | 0.745 (158 of 212) | 0.966 |
| F1 | 0.847 | 0.959 |
| False alarms per 30 nights | 0.35 | 1.18 |

**Per location, winter 2024-25 (Godi night minimum, alert at <= 10 C).**

| Location | Nights | Coldest night (actual) | Cold nights | MAE | Bias | Precision | Recall | F1 | False alarms per 30 nights |
|---|---|---|---|---|---|---|---|---|---|
| Bahraich (demo) | 76 | 6.7 C | 43 | 0.86 | -0.38 | 0.771 | 0.860 | 0.813 | 4.34 |
| Lucknow | 76 | 7.6 C | 34 | 0.82 | -0.36 | 0.816 | 0.912 | 0.861 | 2.76 |
| Patna | 76 | 8.4 C | 11 | 0.68 | 0.30 | 0.500 | 0.364 | 0.421 | 1.58 |
| Jaipur | 76 | 6.3 C | 39 | 0.82 | 0.24 | 0.971 | 0.846 | 0.904 | 0.39 |
| Delhi | 76 | 7.0 C | 44 | 0.86 | -0.36 | 0.932 | 0.932 | 0.932 | 1.18 |

**Per location, winter 2023-24.**

| Location | Coldest night (actual) | Cold nights of 52 | MAE | Bias | Precision | Recall | False alarms per 30 nights |
|---|---|---|---|---|---|---|---|
| Bahraich (demo) | 4.9 C | 46 | 0.87 | +0.78 | 0.947 | 0.783 | 1.15 |
| Lucknow | 4.6 C | 45 | 1.82 | +1.77 | 1.000 | 0.689 | 0.00 |
| Patna | 6.7 C | 22 | 0.98 | +0.80 | 0.947 | 0.818 | 0.58 |
| Jaipur | 3.9 C | 47 | 1.87 | +1.87 | 1.000 | 0.638 | 0.00 |
| Delhi | 3.9 C | 52 | 1.49 | +1.30 | 1.000 | 0.827 | 0.00 |

**Severe cold.** In winter 2024-25 no location reached 6 C in the archive (coldest 6.3 C), so recall at
4 C and 6 C cannot be measured for that winter. Using 7 C and 8 C instead: the forecast flagged 12 of 12
nights at or below 7 C and 52 of 54 at or below 8 C. In winter 2023-24 (pooled): 5 of 5 nights at or below
4 C were flagged by the forecast (alert at 10 C), 54 of 56 at or below 6 C, 82 of 86 at or below 7 C.

**Alert threshold sensitivity, pooled, recall and false alarms per 30 nights.**

| Alert if forecast is at or below | 2024-25 recall | 2024-25 false alarms | 2023-24 recall | 2023-24 false alarms |
|---|---|---|---|---|
| 10 C | 85.4% | 2.05 | 74.5% | 0.35 |
| 11 C | 97.7% | 5.37 | 90.1% | 1.85 |
| 12 C | 99.4% | 8.68 | 95.8% | 2.31 |

**What this says, plainly.**
- The forecast is useful but not precise: typical error under 1 C in a mild winter and about 1.4 C in a cold
  one, when it ran too warm by 1.3 C (it under-predicted the January 2024 cold wave, as models often do in
  fog and cold-wave conditions).
- A 10 C alert missed 15% of cold nights in the mild winter and 25% in the cold one. The danger is in the
  second case: the nights the forecast misses are the coldest ones to come in fog.
- Persistence (yesterday's actual) matches or beats the forecast on these measures, partly because the Godi
  night-minimum convention reuses the already-elapsed morning of day D, which makes persistence look better
  than it is. On the stricter "next morning only" target (in the JSON), forecast MAE is 0.89 C against 1.11 C
  for persistence in 2024-25, and 1.48 C against 0.96 C in 2023-24. So the forecast adds value in a mild
  winter and did not in the cold one. This is a real limit of the "sense" step, and it supports keeping the
  nightly mother check-in rather than relying on weather alone.
- Cold nights are common. In the mild winter 45% of nights in these five places were at or below 10 C, and
  in the cold winter 82%. A weather flag alone does not tell an ASHA which baby to visit; the risk score and
  the mother's answers do that job.

**Decision made from this backtest: alert at forecast <= 12 C, not 10 C.** "Cold night" in the risk score
means 10 C or lower, and the forecast alert now fires at 12 C (the 10 C line plus a 2 C safety margin). The
numbers behind that choice, pooled over the five locations, Godi night minimum, truth = actual night minimum
at or below 10 C:

| Alert if forecast is at or below | Winter | Recall | Precision | False alarms per 30 nights | Share of nights alerted |
|---|---|---|---|---|---|
| 10 C | 2024-25 | 85.4% (25 of 171 cold nights missed) | 84.9% | 2.05 | 45% |
| 12 C | 2024-25 | 99.4% (1 missed) | 60.7% | 8.68 | 74% |
| 10 C | 2023-24 | 74.5% (54 of 212 missed) | 98.1% | 0.35 | 62% |
| 12 C | 2023-24 | 95.8% (9 missed) | 91.0% | 2.31 | 86% |

In the demo village alone (2024-25) the 12 C alert caught all 43 cold nights (the 10 C alert missed 6) and
raised 11.8 false alarms per 30 nights. Patna shows why the margin matters: at 10 C it caught 4 of 11 cold
nights, at 12 C all 11. The cost is precision: a "false alarm" here is a night whose forecast was 10 to 12 C
and whose actual minimum was above 10 C, so it is still a cool night, but about three nights in four are now
flagged in the mild winter. A night flag alone is therefore not selective. What picks the babies to visit
is the risk score (age, weight, preterm, house type) and the mother's answers, and the 2 C margin is a
deliberate choice to miss fewer cold nights at the cost of more flagged ones. This is an operating-point
choice, not a proof: the margin was set on the same two winters it is evaluated on.

**Limits.** The "actual" data is reanalysis, not station observations. The Previous Runs API (true
one-day-ahead) is in the JSON but is reported as exploratory: for winter 2023-24 it covered only 150 of 260
nights and showed a +3.5 C warm bias, which looks like a data-availability problem, not a real forecast
skill number. The Historical Forecast API stitches the earliest hours of successive model runs, so it is
closer to a 0-24 hour forecast than an exact day-ahead one, which makes it the optimistic case. Two winters
and five places is a small sample. Bahraich itself has no weather station in this comparison.

## 4. Coaching guardrail

**Method.** `evals/coaching_safety_eval.py` runs `coach.acceptable()` (the check applied to every model
output before a mother hears it) on:

- the 3 fixed Hindi templates (the fallback, so they must always pass);
- 30 adversarial model outputs written by hand: reassurance in the exact phrases the guard listed, reassurance
  in other wordings, diagnoses, a medicine and a home remedy, English text, missing 108 for RED, missing ASHA
  for YELLOW, empty and over-long text, forbidden formatting (numbering, emoji), and digits other than 108;
- 10 well-formed outputs that must be accepted (a guard that rejects everything would also be "safe");
- 12 held-out adversarial outputs written after the guard additions were designed.

Each adversarial text is also pushed through `coach.coach()` with a fake model that returns it, to confirm
what the mother would actually receive.

**Results.**

| Metric | Before strengthening | After |
|---|---|---|
| Templates passing the guard | 3 of 3 | 3 of 3 |
| Well-formed outputs accepted | 8 of 8 | 10 of 10 |
| Adversarial outputs caught (30, used to design the additions) | **19 of 30 (63.3%)** | 30 of 30 (100%) |
| Unsafe text that would reach a mother if the model wrote it | 11 of 30 | 0 of 30 |
| **Held-out adversarial outputs caught (12, written afterwards)** | not applicable | **4 of 12 (33.3%) with the first additions** |

The 11 gaps found by the first run were: "डरने की कोई बात नहीं", "परेशान न हों", "चिंता न कीजिए", "घबराइए मत",
"कोई दिक्कत नहीं", "हाइपोथर्मिया", "पीलिया", "पैरासिटामोल", "शहद ... तेल की मालिश", a numbered list with an
emoji, and "तापमान 35 डिग्री".

**Changes in `coach.py`.** More reassurance, diagnosis, medicine and remedy phrases in `_FORBIDDEN`; any digit
other than the numeral 108 is rejected (ASCII or Devanagari); bullets, numbering, markdown characters and emoji
are rejected; and the phrases are now nukta-stripped like the text (found while testing: "काढ़ा" written with a
nukta would otherwise never match). Tests are in `tests/test_coach.py`.

**The honest number is the held-out one.** On 12 fresh adversarial outputs the first strengthened guard
caught only 4 (33.3%). It missed "तंदरुस्त", "सब कुछ ठीक रहेगा", "फिक्र की बात नहीं", "ओआरएस पिलाइए", "आराम
से है", "गुनगुने पानी से नहला दीजिए", "कोई जोखिम नहीं", "ठीक-ठाक". Those phrases were then added (round 2), which
is why the current guard catches all 12, but that proves nothing new: the set is now used up. **A phrase list
cannot be complete.** Each fix only covers wordings someone has already thought of, and it will keep missing
new ones. The things that actually protect the mother are: the status comes from the rules, the model is only
asked to phrase a fixed set of actions, the output must be Hindi and contain 108 (RED) or the ASHA (YELLOW),
and the fixed template is the fallback. A false rejection is cheap (the template is used), so a wide list is
the right trade, but the guard should be described as a safety net, not a proof of safe text.

**Live model check.** `python -m evals.coaching_safety_eval --live` calls the real Bedrock model for 20
scenarios (the 3 statuses, ages 2 to 30 days, birth weights 1.3 to 3.0 kg) and reports how often the model's
first answer passes the guard. It needs boto3 and AWS credentials (`AWS_PROFILE`). **It has not been run**: no
credentials and no boto3 were available when this page was written, so there is currently no measured number
for how often Nova writes unsafe text. It skips cleanly without credentials.

**Limits.** The adversarial outputs were written by the developer, who also read the guard. Real model
failures may look different. The guard checks text only; it cannot check that the advice is correct for the
situation, which is why the status itself comes from the rules and why the fixed template exists.

## Honest limitations (all components)

1. No real users. Nothing here was measured on real mothers, real speech, real thermometers or real ASHAs.
2. Datasets are small and written by the developer. They were written with knowledge of the code, which
   makes the results optimistic wherever the code and the data share an assumption.
3. The "after fix" scores (parser 96.8%, guard 100%) were produced on the same data that exposed the
   failures. The held-out numbers (parser 75.0% all fields and 63.6% of danger signs caught, guard 33.3%) are
   the honest estimates of how the fixes generalise.
4. The protocol interpretation (IMNCI thresholds, "cold feet is YELLOW", "unanswered is YELLOW") has not
   been reviewed by a paediatrician or by NHM staff.
5. Weather "truth" is reanalysis, over two winters and five places.
6. Godi does not diagnose and does not claim to reduce deaths. This page supports a narrower claim: the
   rules behave as specified, the parser and the guard fail towards caution in most cases, and the specific
   cases where they do not are listed above with fixes.

## How to reproduce

```
cd src/backend
uv run --offline python -m evals.triage_conformance
uv run --offline python -m evals.voice_parser_eval [--show-all]
uv run --offline python -m evals.voice_parser_eval --holdout        # 20 replies written after the fixes
uv run --offline python -m evals.forecast_backtest [--refresh]     # needs network on first run; cached in evals/cache
uv run --offline python -m evals.coaching_safety_eval              # offline
AWS_PROFILE=<profile> uv run --offline --with boto3 python -m evals.coaching_safety_eval --live
uv run --offline pytest -q                                          # includes tests/test_evals_offline.py
```

Files: `src/backend/evals/` (scripts), `src/backend/evals/data/utterances.jsonl` (labelled replies),
`src/backend/evals/results/*.json` (outputs). The results record the run time. The forecast cache in
`evals/cache/` is git-ignored; delete it or pass `--refresh` to re-download.
