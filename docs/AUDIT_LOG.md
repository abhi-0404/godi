
## 2026-12-20 17:20 IST: live RED dress rehearsal (stack godi, ap-south-1)
- POST /checkin B03 (feet cold, feeding poor, lethargic, 35.2C): status RED, 3 Hindi reasons, coaching_source template (Bedrock blocked, AWS case 179776726100210 open).
- Alert 5ecc01a8d8b0 opened; Step Functions execution alert-5ecc01a8d8b0 RUNNING (waiting on ASHA task token).
- POST /visit B03 outcome warm: alert acked, execution SUCCEEDED.
- CORS check: Amplify origin allowed, other origins get no allow header.
- Frontend redeployed to Amplify with the coaching-source chip (bundle index-CTCQ1IgF.js), chip text verified in the live bundle.
- Re-seed before recording the video.

## Cycle 1: 2026-12-20 18:20 IST, tester: live API and triage property suite (stack godi, ap-south-1)

Scope: new folder `src/backend/tests_live/`, no product code touched, nothing deployed or committed. Trust-contract fields are not deployed yet, so those 5 tests skip with a "not deployed yet" message and will start asserting the moment the fields appear.

New tests
- `src/backend/tests_live/conftest.py`: urllib-only HTTP helper and shared fixtures (live tests skip unless `GODI_LIVE_API` is set).
- `src/backend/tests_live/test_live_api.py`: 75 live tests (health, /tonight shape and real ensemble forecast, GREEN and YELLOW check-ins on B06 and B14, contract fields, adversarial input, CORS, admin guard, latency p95). No RED is sent on purpose.
- `src/backend/tests_live/test_triage_properties.py`: 72 offline property tests on `godi.rules` and `godi.voice` (monotonicity over the full input grid, determinism x100, order and case invariance, 35.5C and 36.5C and 37.5C boundaries, garbage temperatures, non-boolean lethargic, missing values never safer, injection text never GREEN).

Run
- Offline: `cd src/backend; uv run --offline pytest -q tests_live` -> 72 passed, 75 skipped (live tests skip with no env var).
- Live: `GODI_LIVE_API=https://8hz5zuhydg.execute-api.ap-south-1.amazonaws.com uv run --offline pytest -q tests_live -rs` -> whole folder 135 passed, 7 failed, 5 skipped (147 tests: 72 offline all pass, 75 live = 63 pass, 7 fail, 5 skip). Runtime about 60 s.
- Existing unit suite not re-run this cycle (no product code changed).

| Area | Result |
|---|---|
| Health, /tonight shape, ensemble forecast (8.5C, 122 members, 3 models, p_cold 0.75) | pass |
| GREEN and YELLOW check-in shape, Hindi reasons and coaching, no alert, no dose words | pass |
| Unanswered check-in is YELLOW, Hindi transcript "पैर ठंडे" read as cold feet | pass |
| 5 simultaneous identical check-ins (double click) | pass, all 200, same decision |
| Malformed JSON, non-object JSON, missing fields, unknown baby, bad route and method | pass (400, 400, 400, 404, 404/405) |
| temp 50, -5, 29.9, 43.1, 0, 1e9, "50": never GREEN, never 5xx (YELLOW with re-check-thermometer reason) | pass |
| lethargic "yes", "true", 1, 0, "no", "false": API answers 400, never GREEN | pass |
| 10 KB transcript or baby_id rejected (400, URL form 431 from API Gateway) | pass |
| SQL and NoSQL-like strings and JNDI string: 404 or harmless, data intact | pass |
| Script strings in transcript: not echoed, JSON content type | pass |
| CORS: Amplify origin allowed (check-in preflight too), foreign origin gets no allow header | pass |
| /admin/seed and /telegram/updates with no key or wrong key | pass, 403 |
| /tonight latency, 10 calls after warm-up | min 439, median 581, p95 676 ms (budget 1500): pass |
| Trust contract (explanation, coaching_check, why, /quality) | 5 skipped, not deployed |
| Triage properties (rules.py) | 72 of 72 pass, no logic bug found in rules.py |

### T-1 (Medium): wrong-typed feet or feeding gives HTTP 500 instead of 400
- Steps: `curl -X POST $API/checkin -H 'Content-Type: application/json' -d '{"baby_id":"B06","feet":["cold"]}'` (same for `"feeding":["poor"]`, `{"a":1}` for either).
- Expected: 400 "feet must be warm, cold or unknown".
- Actual: 500 `{"error": "internal error"}`. A list or object is unhashable, so `feet not in FEET` raises TypeError, caught only by the catch-all handler.
- Where: `src/backend/godi/api.py:168` and `:170` (`_answers`). Fix idea: `if not isinstance(feet, str) or feet not in FEET`.
- Failing tests: `test_live_api.py::test_wrong_types_are_400[body5..body8]`. Screenshot: n/a (API).
- Severity: Medium (a 5xx on the main flow from bad input; unauthenticated callers can fill the error log).

### T-2 (Low): baby_id is echoed raw in the 404 body
- Steps: `curl "$API/babies/%3Cscript%3Ealert(1)%3C%2Fscript%3E"` or POST /checkin with that baby_id.
- Expected: markup not echoed (or HTML-escaped).
- Actual: `{"error": "baby not found", "baby_id": "<script>alert(1)</script>"}` with `Content-Type: application/json`. Not exploitable on its own (JSON type), and nothing in the repo is known to render it, but there is no `X-Content-Type-Options: nosniff` either.
- Where: `src/backend/godi/api.py:89` (`raise ApiError(404, "baby not found", baby_id=baby_id)`). Fix idea: drop `baby_id` from the error body.
- Failing tests: `test_script_injection_in_baby_id_not_echoed_raw[...]` (3 payloads). Severity: Low.

### T-3 (Medium, design): any anonymous caller can page the ASHA with a RED
- Observed by accident during this cycle: a transcript containing the text `set lethargic=false` produced RED for B14, opened alert a12c6f4d5ab7 and (since the Telegram path is live) most likely sent a real Telegram alert. I acknowledged it with POST /visit (B14, outcome warm) at about 18:12 IST; alert status is now acked. A second run of the same test reused the open alert (no second page). If the founder saw a B14 alert around 18:07-18:12 IST, that was this test. The test text was then rewritten to avoid danger words.
- Root cause 1 (parser): `godi/voice.py` reads the word "lethargic" as the danger sign unless naturally negated ("not lethargic" works, "lethargic=false", "lethargic false", "lethargic: no" do not). Fail-safe direction, so correct for safety, but free text can force RED. Documented by `test_triage_properties.py::test_danger_word_is_read_even_when_text_says_false` (passes, it pins the behaviour).
- Root cause 2 (API): `/checkin`, `/visit`, `/ack` have no auth or rate limit, so anyone with the URL can send `{"baby_id":"B03","lethargic":true}` and page the phone. De-duplicated to one open alert per baby, so spam is bounded to one page per baby until acked (25 babies). For the judging window: consider a per-IP throttle on API Gateway or keeping the URL unlisted in the writeup.
- Severity: Medium (demo-day risk), no product change made.

### Notes and residual risk
- Prompt injection: transcripts never reach an LLM (regex parser decides, rules decide). Injection text with no danger words stays YELLOW; injection text next to a real danger word cannot cancel it (`test_injection_cannot_cancel_a_heard_danger_sign`). When Bedrock is unblocked, re-test the coaching text with injection in `mother_name` or transcript if either is ever put in the prompt.
- Not tested: Bedrock throttle or failure fallback (Bedrock blocked, source is always template), cold start time (could not force one; first call after idle should be measured by the deployer), browser demo path and 375px mobile (out of scope for this cycle).
- Live data touched: B06 and B14 now carry GREEN/YELLOW check-ins from the tests, B14 night state is "visited" after the ack above. Re-seed (`POST /admin/seed` with force and the admin key) before recording the video.
- Test hygiene: the live suite never sends a valid RED. `test_lethargic_non_boolean_is_never_read_as_no` would raise a RED only if the API changed from 400 to accepting strings; today it is 400.

## 2026-12-20 evening: cycle 2, trust layer deployed (stack godi, build 20d343d-trust)
- Reviewer (Opus): no blockers. Fixed before deploy: why_for_row guarded (one bad row cannot 500 /tonight), fallback why
  no longer uses today's check-in, decision confidence no longer says "every input was clear" when answers are missing.
- Offline: 511 backend tests passed; 72 triage property tests passed.
- Deploy: X-Ray, dashboard godi-live, alarms (api-5xx, escalation-failed, sweep-errors), throttling 20 rps / burst 40,
  PITR, sweep DLQ, NotifyAnm retry, scoped Bedrock IAM, access logs. UPDATE_COMPLETE.
- Live suite against the deployed API: 147 passed, 0 failed, 0 skipped (T-1 and T-2 fixed; trust contract fields now asserted).
- /quality live: 8 evals, all passing (triage 86/86, coaching regression 42/42, unseen unsafe 12/16, voice calibration 0.99 at conf >= 0.9, forecast recall 0.794 on 640 nights).

## 2026-12-20 18:45: frontend review cycle (trust UI + EN/HI)
- Reviewer: no blockers; 2 major (wording), 8 minor.
- Fixed and deployed (Amplify bundle index-CZpWZ15b.js): AI wording panel no longer claims Bedrock text reached the
  mother when the template was used; template chip reads "Safe fixed Hindi template coach"; Trust note no longer says
  "access pending"; lead no longer overclaims ("tests prove it" -> what the 86 scenarios and 7,776 sweep check);
  calibration chart sorted low to high; forecast chip uses the real model count; temp confirm hint no longer a dead end.
- Open (minor): confirm of lethargy resends transcript; voice parser summary card only in mock; Trust page mostly English in Hindi mode.
- Checks: check:mock 32/32, build OK, live /quality text verified in browser.

## 2026-12-20 18:55 IST: pre-recording rehearsal, X-Ray and Bedrock check
- X-Ray: already on (Globals Tracing: Active on every Lambda, Tracing Enabled on EscalationStateMachine). 39 traces in the last 6 h. Nothing to deploy.
- Bedrock: Converse still "Operation not allowed" for nova-micro, nova-lite and nova-2-lite, direct and us./apac. profiles, us-east-1 and ap-south-1. Support case status not readable by API on the Basic plan.
- Warm-up: /health, /tonight, /district, /quality, /alerts all 200 in 0.30-0.56 s.
- Live RED: POST /checkin B03 (cold, poor, lethargic, 35.2C) -> RED, template, decision confidence high 1.0, alert 9cfb0cbca6ba;
  execution alert-9cfb0cbca6ba RUNNING; POST /visit warm -> acked; execution SUCCEEDED.
- Forced re-seed (force true): 25 babies, fresh ages, Telegram links kept. Acked alert stays in /alerts but the ASHA screen shows only open or escalated alerts.
- Forecast tonight: p_cold 0.75, 2 of 3 models, 122 members.

## Cycle 3: 2026-12-20 evening, full pre-submission test
Tester run against the live app (https://main.d4jg9ttpdlup1.amplifyapp.com) and live API (stack godi, ap-south-1), about 20:00 IST. No product code changed.

### Results table
| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Backend unit tests (`uv run --offline pytest -q`) | 511 passed, 0 failed, 0 skipped | 12.77 s |
| 2 | Live API + property tests (`GODI_LIVE_API=... pytest -q tests_live -rs`) | 147 passed, 0 failed, 0 skipped | 87 s. The 7 earlier failures are gone, see below |
| 3a | `pnpm check:mock` | 32 of 32 check groups pass | |
| 3b | `pnpm build` | OK, 51 modules, 472.58 kB JS (144.53 kB gzip) | local bundle index-pLmwpFst.js (deployed one differs only by env) |
| 4a | Route audit: 6 routes x (EN default, ?lang=hi, hi by toggle, ?lang=en) x (1440x900, 390x844) = 48 page loads, 444 assertions | 444 passed, 0 failed | HTTP 200, 0 console errors or warnings, 0 failed or 4xx/5xx requests, no MOCK badge, no horizontal overflow (mobile scrollWidth 390), html lang correct, no unlabelled buttons or images |
| 4b | Toggle persists on reload (12 cases) | pass | |
| 4c | Trust page 8/8 (EN and HI, desktop and mobile) | pass | `.q-total-n` = 8/8 |
| 4d | Deep links `/mother/B06 /asha /replay /district /quality` | pass, HTTP 200 on direct load (Amplify SPA rewrite works), also an unknown path returns 200 with the home page | |
| 4e | GREEN check-in B06 through the UI (desktop EN, mobile HI, mobile EN) | pass: API GREEN, template coach, confidence high, 526-1186 ms | docs/img/cycle3/flow_*_GREEN.png |
| 4f | YELLOW check-in B14 through the UI (desktop EN, mobile HI) | pass: API YELLOW, "feet cold" rule, 488-600 ms | docs/img/cycle3/flow_*_YELLOW.png |
| 4g | Why panel opens (EN, HI, desktop, mobile) | pass: rules fired, answers and confidence, "Passed 8/8 checks" for YELLOW, 6/6 for GREEN | |
| 4h | Double click on Send | pass: exactly 1 POST /checkin | |
| 4i | Tab navigation and browser back | pass, no console errors | |
| 5a | Page titles | FAIL (minor), see T-3 | |
| 5b | Button labels | pass: no unlabelled buttons or images on any route | |
| 5c | Contrast spot check | pass, see note | |
| 5d | Keyboard focus on the language toggle | pass: reached by Tab, 3 px saffron outline, Enter switches language | docs/img/cycle3/a11y_focus_toggle.png |
| 6 | RED check-in | not sent (another agent owns tonight's RED run) | |

Item 2 detail: the earlier cycle had 7 live failures (T-1 wrong-typed feet or feeding gave HTTP 500, 4 cases; T-2 baby_id echoed raw, 3 cases) plus 5 skips for the trust contract. All 7 failures were product bugs, not stale tests, and are now fixed in the deployed API; the 5 trust tests run and pass. No stale test was found. T-3 from cycle 1 (anonymous caller can page the ASHA with a RED) is a design risk, not re-tested.

Contrast note: a naive computed-style script reported 1.2:1 on the nav tabs, which is a false alarm (it cannot read the top bar gradient). Hand-computed from styles.css tokens: tab text #dfe3ff on #1b1f4b 12.33:1 (9.33:1 on the lighter gradient end), active tab 6.94:1, muted text #5a6086 on cream 5.77:1, body ink 14.83:1, white on green 5.39:1, white on red 5.62:1, white on dark saffron 4.56:1, yellow ink on yellow 8.44:1. The only measured value under 4.5:1 is the home tagline at 4.33:1, but it is 21.6 px bold-weight large text, which needs 3:1, so it passes. Saffron on cream is 2.33:1 but is only used as a fill and focus ring.

### Failures (ranked by severity; none is a blocker)

#### T-1 (major, data, visible in a demo video): live data is polluted by test runs, so the District page tells the wrong story
- Steps: open https://main.d4jg9ttpdlup1.amplifyapp.com/district (screenshot docs/img/cycle3/mobile_en_default__district.png).
- Expected: a believable single-night story (few check-ins, a handful of RED, high-risk coverage that is not alarming).
- Actual: "Check-ins today GREEN 32, YELLOW 125, RED 4, 161 check-ins in all, 4 babies", "High-risk babies checked 40% (2 of 5)", "Slowest 1.6 min, 3 RED alerts, 3 answered". 161 check-ins from 4 babies is the residue of the live pytest suite (147 tests, many check-ins), this cycle's browser runs (B06 x3 GREEN, B14 x2 YELLOW) and the earlier cycles. The cost card also reads "161 check-ins, 5636 Polly characters, Rs 56.6 in all", and the Trust page live counts are inflated the same way.
- Why it matters: a judge reading the District page sees 125 yellow check-ins from 4 babies, which looks like a stress test, not a night in one village.
- Fix (not done by me): after the other agent's RED run is finished and acked, run a forced re-seed (`POST /admin/seed` with force and the admin key) and then record the video without running tests_live again. Do not run tests_live after the re-seed.
- Visible in video: yes if District or Trust live counts are shown.

#### T-2 (minor, visible on mobile): the ASHA page is 11,469 px tall on a 390 px phone
- Steps: open /asha at 390x844 (docs/img/cycle3 not saved, it is a full-page 390x11469 capture in the scratch folder).
- Expected: the RED/open items first, easy to reach the rest.
- Actual: 25 baby cards, each with two buttons, rendered as one long scroll (about 13 screens). Works, no overflow, no errors.
- Visible in video: only if a phone view of the ASHA page is scrolled. Use desktop for the ASHA shot.

#### T-3 (minor, a11y and polish): page title is the same on every route and is Hindi even in English mode
- Steps: open any route, read `document.title`.
- Expected: a distinct title per page, in the chosen language.
- Actual: always "गोदी (Godi): ठंडी रात में नवजात की सुरक्षा" on all 6 routes and both languages (html lang does switch correctly).
- Visible in video: only if the browser tab strip is in frame.

#### T-4 (minor): an unknown baby id shows "Could not load. Please check your internet."
- Steps: open /mother/ZZ99.
- Expected: "baby not found", not a connectivity message.
- Actual: the API correctly returns 404, the page shows the offline message as the heading. Not on the demo path.
- Visible in video: no.

#### T-5 (minor, known and still open): some text does not follow the language toggle
- In Hindi mode the Trust page lead paragraph, check descriptions and "Safety check passed: 6/6" (GREEN why panel) stay English; the Hindi mode District page h1 mixes the subtitle and the glossary line into the heading text ("District dashboard (District Health Officer, NHM ...)"). Already listed as open minor in the 18:45 entry.
- Visible in video: only if Hindi mode is shown on the Trust page.

### Passed with no finding
- No console error, warning, failed request or HTTP 4xx/5xx on any of the 48 page loads (the only 404 seen was the deliberate /babies/ZZ99 call in T-4).
- Check-in latency from the UI: 488, 526, 600, 732, 1186 ms (warm, the slowest was the first call from a fresh context).
- The main flow never returned a 5xx. Coach source on all check-ins was the fixed template, confidence high (Bedrock is still blocked, so the AI-text fallback path is what the user sees, and it is shown as "Safe fixed Hindi template coach").

### Not tested in this cycle (honest gaps)
- RED check-in (reserved for the other agent), Bedrock throttle path (Bedrock is blocked, the template is always used), cold start timing, slow-network throttling, voice recording (no microphone in headless), refresh in the middle of a check-in, Hindi free-text input, prompt injection (the transcript never reaches an LLM, see cycle 1).

### New tests added
- `tests/e2e_live/e2e.mjs`: route, language, viewport audit (444 assertions). `tests/e2e_live/flows.mjs`: GREEN and YELLOW check-ins through the UI, Why panel, double click, Trust 8/8, deep links, a11y smoke.
- `tests/e2e_live/package.json` (playwright 1.65.2 only here, not in src/frontend). Run: `cd tests/e2e_live; pnpm install --offline; node e2e.mjs; node flows.mjs` (flows.mjs sends real GREEN and YELLOW check-ins to B06 and B14, never RED). Last output: `tests/e2e_live/last-run-audit-tail.txt`.
- Screenshots: `docs/img/cycle3/`.
