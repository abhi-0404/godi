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
  forecast.py            Open-Meteo forecast + archive + multi-model ensemble client (urllib, no deps)
  district.py            district impact dashboard aggregation + cost-to-serve estimate (pure)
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
| Night extras | `NIGHT#<yyyy-mm-dd>` | `META` | forecast_min_c, confidence (ensemble summary or null) |
| Alert | `ALERT#<id>` | `META` | baby_id, status (open/acked/escalated), task_token, started_at, acked_at, escalated_at |
| ASHA/ANM | `WORKER#<id>` | `PROFILE` | name, role, telegram_chat_id |

## HTTP API (JSON, CORS open for the demo)
| Method + path | Body / query | Returns |
|---|---|---|
| GET /health | | `{ok:true}` |
| POST /sweep | `{date?: "YYYY-MM-DD", min_c?, notify?}` | `{date, forecast_min_c, cold_night, confidence, babies:[RiskRow]}` |
| GET /tonight | `?asha_id=A1&date=` | `{date, forecast_min_c, cold_night, confidence, babies:[RiskRow + latest_status]}` sorted by score desc |
| GET /district | `?date=&asha_id=A1` | District dashboard, see below |
| GET /babies/{id} | | `{baby, checkins:[...]}` |
| GET /prompt-audio | `?baby_id=` | `{audio_url, text_hi}` (Polly mp3 via presigned S3 URL) |
| POST /checkin | `{baby_id, feet:"warm"/"cold"/"unknown", feeding:"good"/"poor"/"unknown", lethargic?:bool, temp_c?:number, transcript?:string}` | `{status, reasons_hi:[...], coaching_hi, audio_url?, alert_id?}` |
| GET /voice/upload-url | `?baby_id=` | `{upload_url, key}` presigned PUT (audio/webm) |
| POST /voice/parse | `{key}` | `{job}` at once (200): starts a Transcribe job, never waits |
| GET /voice/parse | `?job=<name>` | `{status:"IN_PROGRESS"}` or `{status:"COMPLETED", transcript, answers:{feet,feeding,lethargic,temp_c}}` or `{status:"FAILED", error}`; 400 for a job name this app did not create, 404 if Transcribe does not know it |
| POST /visit | `{baby_id, outcome:"warm"/"referred"}` | `{ok, state}`; acks any open alert |
| GET /alerts | `?asha_id=` | `{alerts:[...]}` |
| POST /admin/backfill | `{days?: 1-14, default 6}` | `{filled:[dates], skipped:[dates]}`: sweeps previous nights that have no rows (archive temperatures, no check-ins) so /district has a 7-night history on a fresh table |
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

## Forecast confidence (`confidence`)
`forecast.ensemble_night_min` calls the Open-Meteo Ensemble API (`models=icon_seamless,gfs_seamless,ecmwf_ifs025`, hourly `temperature_2m`, IST, 3 days). Each member's night minimum is taken over 18:00 on the day to 08:00 next day. The control run counts as a member. Response keys carry the model as a suffix and not always under the requested name (`ncep_gefs_seamless` for `gfs_seamless`, `icon_seamless_eps`, `ecmwf_ifs025_ensemble`); `forecast._MODEL_ALIASES` maps them back. Verified against the live API (122 members: ICON 40, GFS 31, ECMWF 51).

`confidence` is `null` when the ensemble call fails, for past nights, and when the sweep was given a `min_c` override (an override has no ensemble behind it). Otherwise:
`{members, p_cold (share <= 10C), p_severe (share <= 4C), median_c, p10_c, p90_c, models:{model:{members, median_c}}, models_agree:{cold, total}}` where `cold` is the number of models whose median is <= 10C. The deterministic `forecast_min_c` and all risk scores are unchanged; confidence is shown beside them (ASHA banner chip, Telegram line "ठंडी रात की संभावना 82% (3 में से 3 मॉडल सहमत)").

## District dashboard (`GET /district`)
Built from stored NIGHT rows, check-ins and alerts (`started_at`, `acked_at`, `escalated_at`); nothing extra is written.
```
{date, village, district, forecast_min_c, cold_night, tracked,
 bands:{high,medium,low},
 checkins:{total, GREEN, YELLOW, RED, babies_checked},          # today
 high_risk:{total, checked, coverage_pct},                      # high-band babies with a check-in today
 alerts:{red, acked, open (not yet acknowledged), escalated_to_anm, median_ack_min, max_ack_min},  # alerts raised today
 visited_tonight,
 history:[{date, min_c, high, checkins, red, acked_median_min}],   # 7 nights, oldest first
 cost:{estimate:true, usd_inr, usage:{checkins, polly_chars, transcribe_seconds, bedrock_calls},
       observed:{inr, per_mother_inr}, season:{checkins, per_mother_inr, breakdown_inr}, benchmarks_inr, note}}
```
Cost to serve is an estimate from list prices (constants in `district.py`, from docs/idea.md section 8: Polly $16 per 1M characters, Transcribe $0.024 per minute, an assumed $0.0007 per Bedrock call, $0.0005 per check-in for Lambda/DynamoDB/Step Functions/API, $0.10 per mother for production message delivery, Rs 87 per USD). `season` is one mother with 10 check-ins (about Rs 22), compared with Rs 95 (call-centre follow-up) and Rs 2,499 (bracelet). `observed` counts what the stored check-ins used (distinct coaching texts once, because audio is cached by text).

## Async voice
`POST /voice/parse` starts the Transcribe job and returns `{job}` immediately; the Mother page polls `GET /voice/parse?job=` every 2 s for up to 40 s, so no request waits near API Gateway's 30 s limit. `answers.lethargic` is `true`, `false` or `null` (null = not mentioned); the page pre-fills the sleepy question only for true or false.
