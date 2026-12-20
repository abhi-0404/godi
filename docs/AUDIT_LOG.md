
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
