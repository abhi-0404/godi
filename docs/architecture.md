# Godi architecture and API contract

Region: ap-south-1. Bedrock via global inference profile `global.amazon.nova-2-lite-v1:0`.
All data is fictional (demo village near Bahraich, UP).

## Components
```
EventBridge Scheduler (18:00 IST daily) -> SweepFunction
API Gateway HTTP API -> ApiFunction (single router Lambda)
ApiFunction / SweepFunction -> DynamoDB GodiTable, Polly, Bedrock, Transcribe, S3 AudioBucket
RED check-in -> Step Functions EscalationMachine
   NotifyAsha (Lambda, waitForTaskToken, timeout ESCALATION_TIMEOUT_S)
     ack via POST /visit or POST /ack -> SendTaskSuccess -> Resolved
     timeout -> NotifyAnm (Lambda) -> EscalatedToAnm
Notifications -> Telegram Bot API (token in env, NoEcho parameter); in-app always
Frontend (React + Vite) on Amplify Hosting: /mother/:babyId and /asha views
```

## Code layout (src/backend)
```
template.yaml            SAM template
pyproject.toml           uv project (dev: pytest)
godi/
  rules.py               IMNCI danger-sign triage (pure, deterministic)  -> GREEN/YELLOW/RED
  risk.py                nightly risk score per baby (pure)
  forecast.py            Open-Meteo forecast + archive client (urllib, no deps)
  seed.py                fictional village data (25 babies, 1 ASHA, 1 ANM)
  coach.py               Bedrock coaching text + fallback templates
  voice.py               Polly prompt audio, Transcribe parsing
  notify.py              Telegram + escalation helpers
  store.py               DynamoDB access
  api.py                 HTTP router handler
  sweep.py               scheduled sweep handler
  escalation.py          Step Functions task handlers
tests/                   pytest for rules, risk, forecast parsing, api routing
```

## DynamoDB single table `GodiTable` (PK, SK)
| Item | PK | SK | Key attributes |
|---|---|---|---|
| Baby | `BABY#<id>` | `PROFILE` | name, mother_name, village, asha_id, age_days_at_seed, seed_date, birth_weight_g, preterm, house_type, lat, lon |
| Check-in | `BABY#<id>` | `CHECKIN#<iso ts>` | answers, status, reasons, coaching_hi, audio_key |
| Night risk | `NIGHT#<yyyy-mm-dd>` | `BABY#<id>` | score, band, reasons, forecast_min_c, state (pending/green/yellow/red/visited) |
| Alert | `ALERT#<id>` | `META` | baby_id, status (open/acked/escalated), task_token, started_at |
| ASHA/ANM | `WORKER#<id>` | `PROFILE` | name, role, telegram_chat_id |

## HTTP API (JSON, CORS open for the demo)
| Method + path | Body / query | Returns |
|---|---|---|
| GET /health | | `{ok:true}` |
| POST /sweep | `{date?: "YYYY-MM-DD"}` | `{date, forecast_min_c, cold_night, babies:[RiskRow]}` |
| GET /tonight | `?asha_id=A1&date=` | `{date, forecast_min_c, cold_night, babies:[RiskRow + latest_status]}` sorted by score desc |
| GET /babies/{id} | | `{baby, checkins:[...]}` |
| GET /prompt-audio | `?baby_id=` | `{audio_url, text_hi}` (Polly mp3 via presigned S3 URL) |
| POST /checkin | `{baby_id, feet:"warm"/"cold"/"unknown", feeding:"good"/"poor"/"unknown", lethargic?:bool, temp_c?:number, transcript?:string}` | `{status, reasons_hi:[...], coaching_hi, audio_url?, alert_id?}` |
| GET /voice/upload-url | `?baby_id=` | `{upload_url, key}` presigned PUT (audio/webm) |
| POST /voice/parse | `{key}` | `{transcript, answers:{feet,feeding,lethargic,temp_c}}` |
| POST /visit | `{baby_id, outcome:"warm"/"referred"}` | `{ok, state}`; acks any open alert |
| GET /alerts | `?asha_id=` | `{alerts:[...]}` |
| POST /replay | `{start:"2024-01-01", end:"2024-01-15"}` | `{nights:[{date, min_c, cold_night, red:n, high:[ids]}]}` |

RiskRow: `{baby_id, name, mother_name, age_days, birth_weight_g, preterm, house_type, lat, lon, score, band:"high"/"medium"/"low", reasons_hi:[...], state}`

## Decision rules (rules.py) - the AI never decides
- RED: temp < 35.5C, or temp >= 37.5C, or feeding poor, or lethargic.
- YELLOW: temp 35.5-36.4C, or feet cold, or any answer unknown, including an unanswered lethargy question (never reassure on missing data). `lethargic` is true, false or null; null is never read as "no".
- GREEN: otherwise (feet warm, feeding good, no danger sign, temp normal or not given).
- Implausible temperatures (< 30 or > 43C) are ignored and flagged.

## Risk score (risk.py), 0-100
- Age: 0-7 d +25, 8-14 +18, 15-28 +10, 29-42 +4; older than 42 days not tracked.
- Birth weight: < 1500 g +30, < 2000 +22, < 2500 +12.
- Preterm +10. Kachha house +8.
- Night minimum: <= 4C +30, <= 7 +22, <= 10 +12, <= 13 +5.
- Last check-in within 48 h: RED +15, YELLOW +8.
- Band: >= 60 high, >= 35 medium, else low. Cold night = min <= 10C.
