# Trust layer: shared contract (20 Dec build)

Goal: every output Godi shows comes with why, how sure, and how it was checked. Bedrock is blocked on the
account, so confidence for LLM text switches on automatically only when coaching_source is "bedrock".
All new fields are additive: old clients keep working.

## POST /checkin response: new fields

```json
{
  "explanation": {
    "rules_fired": [
      {"id": "temp_low_danger", "level": "RED", "label_hi": "...", "label_en": "Temperature below 35.5C",
       "source": "IMNCI young infant: hypothermia"}
    ],
    "inputs": {
      "feet":      {"value": "cold", "via": "tap|voice|missing", "confidence": 1.0},
      "feeding":   {"value": "poor", "via": "voice", "confidence": 0.62, "needs_confirm": true},
      "lethargic": {"value": true, "via": "tap", "confidence": 1.0},
      "temp_c":    {"value": 35.2, "via": "tap", "confidence": 1.0}
    },
    "decision_confidence": {"level": "high|medium|low", "score": 0.0,
                            "reason_en": "Rules are deterministic; confidence is limited by the weakest input"}
  },
  "coaching_check": {
    "passed": true, "score": 1.0,
    "checks": [{"id": "no_medicine", "passed": true, "label_en": "No medicine names or doses"}],
    "llm_confidence": null
  }
}
```

- Tap answers have confidence 1.0. Voice answers carry the parser's per-field confidence (0-1).
- needs_confirm is true when a voice field is below 0.75. A low-confidence field never makes a result safer:
  if a danger sign is possible but unsure, triage treats it as present (same rule as unanswered lethargy).
- decision_confidence.score = min input confidence (rules themselves are deterministic). level: high >= 0.9,
  medium >= 0.75, low otherwise.
- llm_confidence is null for the template coach. For Bedrock: {"method": "self_consistency", "samples": 2,
  "agreement": 0.0-1.0} plus the coaching_check above must pass, else the template is used.

## GET /tonight (ASHA list): new field per baby

```json
"why": [{"factor": "low_birth_weight", "label_en": "Low birth weight (2.1 kg)", "label_hi": "...", "weight": 0.4}]
```
Top 3 contributors to the risk score, largest first. weight = share of the score (sums to <= 1).

## GET /quality (new, public, read-only)

```json
{
  "generated_at": "2026-12-20T18:00:00+05:30",
  "build": {"git_sha": "abc1234", "backend_tests": 387},
  "evals": [
    {"id": "triage_conformance", "name_en": "IMNCI triage conformance", "metric": "accuracy",
     "value": 1.0, "n": 86, "threshold": 1.0, "passed": true, "detail_en": "86 of 86 scenarios"},
    {"id": "voice_calibration", "name_en": "Voice confidence calibration", "metric": "accuracy_when_confident",
     "value": 0.0, "n": 0, "threshold": 0.9, "passed": true, "detail_en": "..."}
  ],
  "live": {"checkins_today": 0, "red_today": 0, "coaching_source": "template|bedrock"}
}
```
Built from evals/results/*.json (bundled with the Lambda) plus a cheap live count. Never includes personal data.

## File ownership (parallel agents)
- Backend trust A (voice confidence, explanation, why-first): godi/voice.py, godi/rules.py, godi/risk.py, checkin and tonight handlers in godi/api.py, their tests.
- Backend trust B (coaching check, LLM self-consistency, /quality): godi/coach.py, new godi/quality.py, the /quality route in godi/api.py, evals/*, their tests.
- Frontend: src/frontend/** only.
- Infra: src/backend/template.yaml, new godi/metrics.py (one call line in api.py post_checkin).
- Tester: new src/backend/tests_live/**, docs/AUDIT_LOG.md.
api.py is shared: re-read it right before each edit and keep edits small.
