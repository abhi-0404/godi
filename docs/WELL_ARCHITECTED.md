# Godi against the AWS Well-Architected Framework

Review date: 20 Dec 2026. Scope: the deployed SAM stack in `src/backend/template.yaml` (ap-south-1), the
Python handlers in `src/backend/godi/`, and the design notes in `docs/architecture.md`, `docs/evidence.md`
and `docs/TRUST_CONTRACT.md`. Lenses used: the six Well-Architected pillars, the Serverless Applications
Lens and the Generative AI Lens.

Risk levels follow the Well-Architected Tool: **HRI** (high risk issue), **MRI** (medium), **LRI** (low).
Status as of the evening of 20 Dec: the items that were "in progress" earlier that day are **shipped and
verified live** (build `20d343d-trust`, `docs/AUDIT_LOG.md` cycle 2): X-Ray tracing, the `godi-live`
dashboard, EMF metrics, three alarms, throttling, point-in-time recovery, the sweep dead-letter queue, the
`NotifyAnm` retry, Bedrock IAM scoped to one model, API access logs, confidence and explanations, and the
`/quality` page. Where a risk below is now closed it is marked **Shipped**. The remaining open items are the
honest ones: no authentication on the write routes, secrets in Lambda environment variables, alarms with no
notification target, a single region, and Bedrock blocked on the account. Godi is a demo with fictional
data; each risk is rated for a production rollout with real mothers.

## Summary

| Pillar | Strongest point today | Biggest risk | Level |
|---|---|---|---|
| Operational Excellence | One `sam deploy`, JSON logs, X-Ray, `godi-live` dashboard, EMF metrics, 3 alarms, API access logs, offline evals, public `/quality` | The 3 alarms have no action (nobody is told) | MRI |
| Security | Deterministic rules decide; task token never returned; admin routes use `hmac.compare_digest`; API throttled at 20 rps, burst 40; Bedrock IAM scoped to one model; no names in the LLM prompt | Public write routes with no auth; secrets in Lambda env vars | HRI (production) |
| Reliability | Every external dependency has a safe fallback; escalation timeout is a Step Functions primitive; PITR on, `NotifyAnm` retry, sweep retry plus DLQ | Single region; read-then-write alert lock; retry and DLQ configured but never triggered | LRI to MRI |
| Performance Efficiency | arm64, async Transcribe with polling, Bedrock 6 s timeout, `/tonight` p95 676 ms live | Single-partition `ROSTER` and N+1 queries in the sweep | LRI now, HRI at 100k+ |
| Cost Optimization | All serverless, on-demand, Polly audio cached by text, 7-day S3 expiry, 14-day API log retention | Lambda log groups never expire; self-consistency doubles LLM cost once Bedrock is on | LRI |
| Sustainability | arm64 Graviton, no idle compute, smallest suitable model | 512 MB for every function is not right-sized | LRI |

---

## 1. Operational Excellence

**What Godi does today**
- Infrastructure as code: one SAM template, one `sam deploy` (`template.yaml`). The build has no pip
  dependencies (boto3 comes with the runtime), so a deploy cannot break on a package mirror.
- Structured logging: `LoggingConfig: LogFormat: JSON` in Globals (`template.yaml` lines 38-41), and one
  structured `checkin` log line per check-in with the rules decision and `coaching_source`
  (`godi/api.py` `post_checkin`).
- Tracing: `Tracing: Active` on every function and `Tracing: Enabled` on the state machine. **Shipped, live.**
- Metrics and dashboard: EMF metrics from `godi/metrics.py` (`CheckIns` by status, `RedAlerts`,
  `CheckinLatencyMs`, `CoachingSource`, `LowConfidenceInputs`) and the `godi-live` dashboard. **Shipped, live.**
- Alarms: `godi-api-5xx`, `godi-escalation-failed` and `godi-sweep-errors`. **Shipped, live** (no notification
  target yet, see the first risk below).
- API access logs to a log group with 14-day retention. **Shipped, live.**
- Build provenance: `GitSha` parameter surfaced by `GET /quality` (live: `20d343d-trust`, 511 backend tests).
- Evaluation as code: `src/backend/evals/` regenerates every number in `docs/evidence.md`, and
  `tests/test_evals_offline.py` runs the fast guards inside `pytest`. The results are public at `/quality`.
- A runbook for "Bedrock blocked" and "Telegram down" exists: `docs/RUNBOOK.md` (written, not drilled).

**Risks**
| Risk | Level | Improvement |
|---|---|---|
| All three alarms have no `AlarmActions`, so a failed RED escalation is visible only if someone opens the console | MRI | SNS topic with an email subscription (fix F5, not done) |
| No CI pipeline that blocks a deploy: tests run locally before `sam deploy` (`.github/workflows/ci.yml` runs `pytest` and the frontend build on push, without `sam validate`) | LRI | Add `sam validate --lint` and a secret scan to CI |
| Closed: no alarm on the scheduled sweep, no API access logs | Shipped | `godi-sweep-errors` alarm, sweep DLQ, `AccessLogSettings` (F3, F8) |

---

## 2. Security

**What Godi does today**
- The AI never decides. Triage is `godi/rules.py`, deterministic, and verified exhaustively over 7,776 input
  combinations (`docs/evidence.md` section 1).
- Input validation at the edge of every handler: `_body` rejects non-object JSON, `_str` caps strings at 2,000
  characters, enums are checked for `feet`, `feeding`, `outcome`; `temp_c` rejects NaN and infinity;
  `lethargic` must be a real boolean; S3 keys must start with `uploads/` and may not contain `..`;
  Transcribe job names must carry the `godi-` prefix (`godi/api.py` lines 48-83, 160-199, 265-291).
- Secrets are `NoEcho` parameters, not in code (`TelegramBotToken`, `AdminKey`). Admin and Telegram routes
  need `x-admin-key`, compared in constant time with `hmac.compare_digest` (`godi/api.py` `_check_admin`).
- The Step Functions task token is stripped before `GET /alerts` returns (`godi/api.py` `get_alerts`).
- S3: all four public access blocks on, presigned URLs only (PUT expires in 600 s), objects expire after 7
  days (`template.yaml` `AudioBucket`). S3 encrypts at rest with SSE-S3 by default.
- DynamoDB is encrypted at rest by default (AWS owned key).
- CORS on the API is pinned to the Amplify URL by the `FrontendOrigin` parameter (`docs/HANDOFF.md`).
- Stage-wide throttling of 20 requests per second, burst 40 (`HttpApi.DefaultRouteSettings`), deployed.
  The 429 behaviour itself has not been exercised in a test.
- Wrong-typed `feet` and `feeding` now return 400, and an unknown baby id is no longer echoed in the 404
  (`docs/AUDIT_LOG.md` T-1 and T-2, fixed and covered by the 147-test live suite).
- The LLM prompt carries no mother or baby name (`mother_name` removed from `_facts`); the mother's free text
  never reaches the model.
- All data is fictional.

**IAM least privilege, per function** (`template.yaml`)
| Function | Grants | Wildcards found | Verdict |
|---|---|---|---|
| ApiFunction | `DynamoDBCrudPolicy` (table), `S3CrudPolicy` (bucket), Polly, Transcribe, Bedrock, Marketplace, `states:StartExecution` (machine), `states:SendTaskSuccess/Failure` | `polly:SynthesizeSpeech` on `*`; Transcribe on `*`; `aws-marketplace:Subscribe` on `*`; `states:SendTask*` on `*`. **Bedrock is now scoped to the one model** (`amazon.nova-2-lite-v1:0` foundation model and its inference profiles; fix F6 shipped) | LRI. Polly `*` is normal (no resource type needed for plain synthesis). Marketplace actions have no resource-level support; remove them once the model is enabled. Transcribe and `SendTask*` can be scoped, but test first (section "Not tonight") |
| SweepFunction | `DynamoDBCrudPolicy` (table) | none | OK. Read plus write is genuinely needed |
| NotifyAshaFunction | `DynamoDBCrudPolicy`, `states:SendTaskSuccess` | `states:SendTaskSuccess` on `*` | LRI. Needed for the "acked before the token was stored" race (`godi/escalation.py` `notify_asha`) |
| NotifyAnmFunction | `DynamoDBCrudPolicy` | none | OK |
| EscalationStateMachine | `LambdaInvokePolicy` for exactly the two task functions | none | OK |

`S3CrudPolicy` also grants `s3:DeleteObject`, which the API never uses. LRI.

**Risks**
| Risk | Level | Improvement |
|---|---|---|
| Public write routes with no authentication: `POST /checkin`, `/visit`, `/ack`, `/sweep`, `/replay`. Anyone who knows a baby id or alert id can record a check-in or acknowledge a RED alert, which would cancel the ANM escalation (`docs/AUDIT_LOG.md` T-3). **Still open.** | HRI for production, acceptable for the fictional demo | Production: Cognito (ASHA and ANM user pools) with a JWT authorizer on the HttpApi; mothers get a signed per-baby link (HMAC of baby id plus expiry) instead of a guessable id. Today: stage throttling (shipped) and one open alert per baby limit abuse |
| Closed: no throttling on the HttpApi stage (`/sweep` and `/replay` call Open-Meteo) | Shipped | Stage throttling 20 rps, burst 40 (fix F1). Not load-tested |
| Telegram token and admin key live as plain Lambda environment variables; anyone with `lambda:GetFunctionConfiguration` reads them | MRI | Production: store in SSM Parameter Store `SecureString` (standard tier, free) and read once per cold start with caching. Note: CloudFormation `{{resolve:ssm-secure}}` is not supported in Lambda environment variables, and `{{resolve:secretsmanager}}` still lands in plain env, so the fix is a runtime fetch, a code change, not tonight |
| `AdminKey` defaults to empty, which leaves `/admin/*` and `/telegram/*` open | MRI | Deploys already pass a random key (`docs/HANDOFF.md`), and the live suite confirms 403 without it. Production: make the parameter mandatory (`MinLength: 16`, no default) |
| S3 CORS allows any origin for presigned PUT/GET | LRI | Pin `AllowedOrigins` to the Amplify URL (same `FrontendOrigin` parameter) |
| Presigned PUT does not limit object size | LRI | Use `generate_presigned_post` with a `content-length-range` condition (code change) |
| Telegram has no webhook, so no webhook secret is needed; good. If a webhook is added later, verify `X-Telegram-Bot-Api-Secret-Token` | Note | |
| No AWS WAF | LRI | HTTP APIs cannot attach WAF directly; put CloudFront plus WAF in front in production, or move to a REST API |

---

## 3. Reliability

**What Godi does today**
- Graceful degradation everywhere it matters (`docs/evidence.md` "What the system does when parts fail"):
  - Bedrock slow, blocked or unsafe: the fixed Hindi template is used (`godi/coach.py`, 6 s read timeout,
    `max_attempts: 1`). This is live today: Bedrock is blocked on the account, and the product still works.
  - Polly fails: the text is returned without audio (`godi/api.py` `post_checkin`).
  - Transcribe fails: 502 with "please tap the answers instead" (`godi/api.py` `post_voice_parse`).
  - Weather API fails: `village_min` never raises and reports `forecast_error` (`godi/sweep.py`).
  - Step Functions fails to start: the ASHA is told directly (`godi/api.py` `_raise_alert`).
- Escalation uses a managed timer: `waitForTaskToken` with `TimeoutSecondsPath`, and `Catch: States.ALL`
  routes both timeout and a failed ASHA notification to the ANM (`template.yaml` `EscalationStateMachine`).
  A failure escalates; it never silently resolves.
- Idempotency already in place:
  - `StartExecution` uses the deterministic name `alert-<alert_id>`, so a retried start cannot create a
    second execution for the same alert (`godi/escalation.py` `start_escalation`).
  - One open alert per baby: a repeated RED reuses the open alert (`godi/api.py` `_raise_alert`).
  - Ack before the token is stored is handled (`godi/escalation.py` `notify_asha`); ack after timeout catches
    `TaskTimedOut` (`godi/api.py` `_ack_alert`); `notify_anm` skips if already acked.
- Voice is asynchronous: `POST /voice/parse` returns at once and the browser polls, so no request nears the
  30 s API Gateway limit (`docs/architecture.md` "Async voice").
- DynamoDB on-demand absorbs bursts with no capacity planning.
- Shipped on 20 Dec evening (fixes F2, F3, F4): DynamoDB point-in-time recovery is on; `NotifyAnm` retries
  Lambda service errors 3 times (2 s, backoff 2); the 18:00 sweep has a retry policy (2 attempts), an SQS
  dead-letter queue and a 120 s timeout. The retry and the DLQ are configured but have never been triggered
  in a live run, and have no automated test.

**Risks**
| Risk | Level | Improvement |
|---|---|---|
| Closed: PITR off, no retry on `NotifyAnm`, no DLQ or retry on the sweep, a 30 s sweep timeout | Shipped | Fixes F2, F3, F4. Verify with a deliberate failure drill after the event |
| One-open-alert-per-baby is read-then-write, not a conditional write: two RED check-ins in the same second could both create alerts | LRI | A lock item `OPENALERT#<baby_id>` written with `ConditionExpression: attribute_not_exists(PK)`, deleted on ack (code change) |
| `notify_anm` reads status then writes `escalated` without a condition; an ack landing in between is overwritten | LRI (fails safe: the ANM is told once more) | `ConditionExpression: #s = :open` on the update (code change) |
| `POST /checkin` has no idempotency key; a double tap stores two check-ins (alerts are deduplicated, so no double page) | LRI | Client-generated `request_id`, stored with `attribute_not_exists` (code change) |
| Telegram is the only push channel | MRI | In-app alert list always works; production adds SNS SMS as the fallback channel for the ANM |
| Single region (ap-south-1) | LRI | Correct for a public-health app with Indian data residency (DPDP Act 2023). Production DR: PITR plus on-demand backups; a pilot-light copy in ap-south-2 (Hyderabad) keeps data in India |
| `DeletionPolicy` defaults to Delete on the table and bucket | LRI | `DeletionPolicy: Retain` on `GodiTable` in production (not for the demo, it blocks clean teardown) |

---

## 4. Performance Efficiency

**What Godi does today**
- arm64 (Graviton) for every function (`template.yaml` Globals).
- Lazy, module-level boto3 clients (`godi/escalation.py` `_sfn`) reuse connections across warm invokes.
- Bedrock calls are bounded (6 s read timeout, 400 max tokens) and the samples for self-consistency run in
  a thread pool, not one after another (`godi/coach.py`).
- Polly audio is cached in S3 by text, so the three template texts are synthesized once
  (`docs/architecture.md` cost note).
- `CheckinLatencyMs` p50 and p95 on the `godi-live` dashboard (live). Live `/tonight` latency over 10 calls
  after warm-up: min 439, median 581, p95 676 ms against a 1,500 ms budget (`docs/AUDIT_LOG.md` cycle 1).

**Risks**
| Risk | Level | Improvement |
|---|---|---|
| All babies sit in one partition (`ROSTER`), and `list_babies(asha_id)` filters in memory (`godi/store.py`) | LRI at 25 babies, HRI at 100k+ | Partition by ASHA: `PK=ASHA#<id>`, `SK=BABY#<id>`, one Query per ASHA |
| The sweep does one Query per baby for the latest check-in, and one `PutItem` per night row (`godi/store.py` `latest_checkins`, `put_night_rows`) | LRI now, HRI at scale | Keep `last_status` and `last_checkin_at` on the baby item; write night rows with `batch_writer`; fan the sweep out per ASHA with a Step Functions Distributed Map |
| `NIGHT#<date>` holds every baby for the night: a hot partition at a million babies | LRI now | Shard as `NIGHT#<date>#<asha_id>` |
| `list_alerts` is a pointer query plus one GetItem per alert | LRI | Store the alert summary on the pointer item, or `BatchGetItem` |
| Cold starts on a Python 3.12 arm64 function with no heavy imports are small, and boto3 is imported lazily | LRI | Provisioned concurrency is not worth the cost here |

---

## 5. Cost Optimization

**What Godi does today**
- Fully serverless and pay per request: Lambda, HTTP API (cheaper than REST API), DynamoDB on-demand,
  Step Functions, EventBridge Scheduler. Idle cost is near zero.
- S3 objects expire after 7 days (`template.yaml` lifecycle rule).
- Polly output cached by text; tap answers skip Transcribe entirely.
- Smallest suitable model, Nova 2 Lite, and it is optional: the template path costs nothing.
- A cost-to-serve estimate is computed live on `GET /district` (`godi/district.py`) from list prices.
- The API access-log group expires after 14 days (`template.yaml` `ApiAccessLogs`).

**Risks**
| Risk | Level | Improvement |
|---|---|---|
| The four Lambda log groups never expire (only the API access-log group has retention; F7 is not in the template) | LRI | 14-day retention (fix F7) |
| No AWS Budget alarm in the template | LRI | An `AWS::Budgets::Budget` with a USD 5 monthly limit and email alert, or create it once in the console (check whether one already exists from setup) |
| Self-consistency calls Bedrock twice per check-in, and personalised text defeats the Polly cache | LRI | Already the right trade for safety. At scale: serve the cached template audio for GREEN and use the model only for YELLOW and RED |
| Step Functions Standard costs per transition | LRI | Correct choice: Express cannot wait for a task token for minutes with exactly-once semantics; volume is RED alerts only |

---

## 6. Sustainability

**What Godi does today**
- arm64 Graviton for every function (up to 60% less energy than x86 for the same work, per AWS).
- No always-on compute: everything scales to zero between the evening sweep and check-ins.
- Data minimisation: voice recordings deleted after 7 days; the forecast is fetched once per night, not per
  check-in; cached Polly audio avoids re-synthesis.
- A small model (Nova 2 Lite) used only for phrasing, with a zero-inference template path.
- The low-tech channel (a basic phone, voice and Telegram) reaches mothers without new devices.

**Risks**
| Risk | Level | Improvement |
|---|---|---|
| 512 MB on every function is a guess | LRI | Run AWS Lambda Power Tuning once; the task Lambdas probably fit 256 MB |
| Two Bedrock samples per check-in when Bedrock is on | LRI | Sample once for GREEN; keep self-consistency where a wrong word matters (YELLOW, RED) |

---

## 7. Generative AI Lens

Godi is a good fit for the GenAI Lens because the model sits at the edge of the decision, not in it.

| Area | What Godi does | Where |
|---|---|---|
| Model choice | Amazon Nova 2 Lite: low cost, low latency, multilingual, good enough to phrase 2 to 4 Hindi sentences. A larger model would add cost with no safety gain, because the content is fixed by `MANDATORY` | `godi/coach.py` `DEFAULT_MODEL`, `template.yaml` `MODEL_ID` |
| Responsibility split | The rules engine decides GREEN, YELLOW or RED. The model only phrases a fixed list of actions for that status | `godi/rules.py`, `godi/coach.py` `SYSTEM_PROMPT`, `MANDATORY` |
| Prompt injection | The prompt is built only from server-side facts: the status and reasons from the rules engine, age and weight from the baby record, tonight's minimum. The mother's free text (the Transcribe transcript) never reaches the model; it goes to a deterministic keyword parser | `godi/coach.py` `_facts`, `godi/api.py` `post_checkin` |
| Output guardrails | `acceptable()` and `verify()` (10 checks): Devanagari share, length and sentence count, no reassurance or diagnosis phrases, no medicines or doses, no URLs or phone numbers, no digits other than 108, mandatory 108 (RED) and ASHA (YELLOW). The check result is returned to the client as `coaching_check`. **Live** | `godi/coach.py`, `docs/TRUST_CONTRACT.md`, `docs/SAFETY.md` rule 5 |
| Confidence | Per-field input confidence for voice answers (a doubtful reassuring answer becomes unanswered), decision confidence is the weakest input (**live**). Self-consistency over 2 samples with a 0.5 agreement bar is built and tested with scripted samples; it **switches on only when Bedrock is available** (blocked today) | `godi/coach.py`, `godi/rules.py` `apply_confidence`, `docs/TRUST_CONTRACT.md` |
| Evaluation | Offline adversarial eval of the guard with an honest held-out number (4 of 12 caught on first try; 12 of 16 on unseen outputs against the 10 checks), voice calibration (101 of 102 right at confidence 0.9 or more), all published live at `/quality` (8 evals passing). The live Bedrock eval is scripted but not run (Bedrock blocked) | `docs/evidence.md` section 4, `src/backend/evals/`, `godi/quality.py` |
| Fallback | Timeout, error, guard failure or low agreement all serve the fixed template. Proven in production today: Bedrock is blocked and the product works | `godi/coach.py` |
| Human in the loop | Every RED goes to a human (the ASHA), with a Step Functions task token that waits for her acknowledgement, and a second human (the ANM) on timeout. The ASHA's visit outcome (`warm` or `referred`) closes the loop | `template.yaml` `EscalationStateMachine`, `godi/api.py` `post_visit` |
| Transparency | `coaching_source` says whether the words came from the template or Bedrock; `explanation.rules_fired` cites the IMNCI source; the "Why this result" panel and the public `/quality` page show both | `godi/api.py`, `docs/TRUST_CONTRACT.md` |

**GenAI risks and improvements**
| Risk | Level | Improvement |
|---|---|---|
| The phrase-list guard cannot be complete (`docs/evidence.md` says so; 12 of 16 unseen unsafe outputs caught by the 10 checks) | MRI | Add an Amazon Bedrock Guardrail (denied topics: diagnosis, medication; word filters; contextual grounding against `MANDATORY`) as a second, managed layer, applied through `guardrailConfig` on `Converse`. Keep the template fallback |
| The global inference profile `global.amazon.nova-2-lite-v1:0` may process the prompt in any commercial AWS region. **Reduced:** `mother_name` is no longer in the prompt (shipped, with a test over every seeded baby), but age in days and birth weight are still sent | LRI to MRI (privacy, DPDP Act) | Use an in-region or APAC geographic profile when it is available for the model |
| No live measurement of how often Nova's first answer passes the guard | MRI | Run `evals.coaching_safety_eval --live` once Bedrock is unblocked; publish the number on `/quality` (Bedrock still blocked, support case open) |
| Bedrock model invocation logging state is unknown | LRI | Keep it off, or send it to an encrypted log group with short retention, because prompts carry health data |

---

## 8. Fixes (ranked by reviewer impact), with status

Each one is a template change, Free Tier or a few cents, low risk, and testable in under 20 minutes with
`sam validate --lint`, `sam deploy`, and the check shown. The snippets below are the original proposals,
kept as a record.

| Fix | What | Status on 20 Dec evening |
|---|---|---|
| F1 | Throttle the HttpApi stage | **Shipped** (20 rps, burst 40). The 429 path has not been tested |
| F2 | DynamoDB point-in-time recovery | **Shipped** |
| F3 | Sweep timeout 120 s, retry policy and DLQ | **Shipped** (never triggered) |
| F4 | Retry on `NotifyAnm` | **Shipped** (never triggered) |
| F5 | Alarms that tell someone | **Partly shipped**: the `godi-sweep-errors` alarm exists (3 alarms in total), but there is no SNS topic and no `AlarmActions`, so nobody is notified |
| F6 | Scope Bedrock to one model | **Shipped** |
| F7 | 14-day Lambda log retention | **Not in the template** (only the API access-log group has 14-day retention) |
| F8 | HttpApi access logs | **Shipped** |
| F9 | Reserved concurrency | **Not applied** (depends on the account limit) |

**F1. Throttle the HttpApi stage** (Security, Reliability, Cost). Test: the app works; 30 quick `curl`s to
`/health` start returning 429.
```yaml
  HttpApi:
    Type: AWS::Serverless::HttpApi
    Properties:
      DefaultRouteSettings:
        ThrottlingBurstLimit: 40
        ThrottlingRateLimit: 20
      # CorsConfiguration unchanged
```

**F2. DynamoDB Point-in-Time Recovery** (Reliability). Cost: cents per month at this size. Test:
`aws dynamodb describe-continuous-backups --table-name <TableName>` shows `ENABLED`.
```yaml
  GodiTable:
    Type: AWS::DynamoDB::Table
    Properties:
      PointInTimeRecoverySpecification:
        PointInTimeRecoveryEnabled: true
      # BillingMode, AttributeDefinitions, KeySchema unchanged
```

**F3. Sweep: longer timeout, retry policy and DLQ** (Reliability, Operational Excellence). SAM creates the
SQS queue and its policy. Test: the Scheduler console shows the DLQ; invoke the function once.
```yaml
  SweepFunction:
    Properties:
      Timeout: 120
      Events:
        EveningSweep:
          Type: ScheduleV2
          Properties:
            ScheduleExpression: cron(0 18 * * ? *)
            ScheduleExpressionTimezone: Asia/Kolkata
            RetryPolicy:
              MaximumRetryAttempts: 2
              MaximumEventAgeInSeconds: 3600
            DeadLetterConfig:
              Type: SQS
```

**F4. Retry on the ANM step** (Reliability: the last safety net must not fail on a transient error).
Test: one RED check-in with no ack still ends in `EscalatedToAnm`.
```yaml
          NotifyAnm:
            Type: Task
            Resource: arn:aws:states:::lambda:invoke
            Retry:
              - ErrorEquals: [Lambda.ServiceException, Lambda.AWSLambdaException,
                              Lambda.SdkClientException, Lambda.TooManyRequestsException]
                IntervalSeconds: 2
                MaxAttempts: 3
                BackoffRate: 2
            # Parameters, ResultPath, Next unchanged
```

**F5. Alarms that tell someone** (Operational Excellence). Add the parameter, the topic, and `AlarmActions`
to both alarms (and an alarm for sweep errors). The email must be confirmed once from the inbox.
```yaml
Parameters:
  AlarmEmail:
    Type: String
    Default: ''
Conditions:
  HasAlarmEmail: !Not [!Equals [!Ref AlarmEmail, '']]
Resources:
  AlarmTopic:
    Type: AWS::SNS::Topic
    Properties:
      Subscription: !If [HasAlarmEmail, [{Protocol: email, Endpoint: !Ref AlarmEmail}], !Ref AWS::NoValue]
  SweepErrorsAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmName: godi-sweep-errors
      Namespace: AWS/Lambda
      MetricName: Errors
      Dimensions: [{Name: FunctionName, Value: !Ref SweepFunction}]
      Statistic: Sum
      Period: 300
      EvaluationPeriods: 1
      Threshold: 0
      ComparisonOperator: GreaterThanThreshold
      TreatMissingData: notBreaching
      AlarmActions: [!Ref AlarmTopic]
  # and on Api5xxAlarm and EscalationFailedAlarm:
  #     AlarmActions: [!Ref AlarmTopic]
```

**F6. Scope Bedrock to the one model** (Security: removes the widest wildcard). Safe even if wrong, because
any Bedrock failure falls back to the template; Bedrock is blocked today anyway. Test: a check-in still
returns 200.
```yaml
            - Effect: Allow
              Action: [bedrock:InvokeModel, bedrock:Converse]
              Resource:
                - !Sub arn:aws:bedrock:*:${AWS::AccountId}:inference-profile/global.amazon.nova-2-lite-v1:0
                - arn:aws:bedrock:*::foundation-model/amazon.nova-2-lite-v1:0
                - arn:aws:bedrock:::foundation-model/amazon.nova-2-lite-v1:0
```

**F7. Log retention 14 days** (Cost, Sustainability). The `/aws/lambda/<fn>` groups already exist (the
functions have run), so declaring them in the template fails with "already exists". Two safe options:
(a) one-off CLI, zero template risk:
```
aws logs put-retention-policy --log-group-name /aws/lambda/<ApiFunction physical name> --retention-in-days 14 --profile godi --region ap-south-1
```
(repeat for the other three functions); or (b) a new shared group used by every function:
```yaml
  GodiLogGroup:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub /godi/${AWS::StackName}/lambda
      RetentionInDays: 14
# Globals.Function.LoggingConfig: add  LogGroup: !Ref GodiLogGroup
```
Option (b) moves new logs to the new group, so any saved Logs Insights query or demo shot that names
`/aws/lambda/...` must be updated. Prefer (a) on the last night.

**F8. HttpApi access logs** (Operational Excellence). Test: one request appears in the group.
```yaml
  ApiAccessLogs:
    Type: AWS::Logs::LogGroup
    Properties:
      RetentionInDays: 14
  HttpApi:
    Properties:
      AccessLogSettings:
        DestinationArn: !GetAtt ApiAccessLogs.Arn
        Format: '{"requestId":"$context.requestId","route":"$context.routeKey","status":"$context.status","latencyMs":"$context.responseLatency","ip":"$context.identity.sourceIp"}'
```

**F9 (conditional). Reserved concurrency on ApiFunction** (Cost, blast radius). Check first:
`aws lambda get-account-settings` must show `ConcurrentExecutions` above 100. New accounts often have 10,
and reserving any concurrency then fails the deploy (AWS keeps 10 unreserved). If the limit is 10, skip
this and rely on F1.
```yaml
  ApiFunction:
    Properties:
      ReservedConcurrentExecutions: 20
```

**Not tonight** (worth it, but needs a code change or a careful test): scope Transcribe to
`arn:aws:transcribe:${AWS::Region}:${AWS::AccountId}:transcription-job/godi-*` and `states:SendTask*` to
the state machine, each verified with one voice check-in and one RED plus ack; runtime fetch of the
Telegram token from SSM `SecureString`; conditional writes for the open-alert lock and the ANM update;
Cognito for the ASHA and ANM views; Bedrock Guardrails. (Dropping `mother_name` from the prompt is done.)

---

## 9. Cost model

Per mother, one 42-day winter window with about 10 check-ins, `docs/idea.md` section 8 and
`godi/district.py` estimate about USD 0.20-0.30 (about Rs 20-25, shown live as about Rs 22 on `/district`):
Polly about USD 0.08, Transcribe about USD 0.06, Bedrock under USD 0.01, Lambda, DynamoDB, Step Functions and
API under USD 0.01 (USD 0.0005 per check-in), and production message delivery about USD 0.05-0.15. Scaled
linearly (an estimate; volume discounts ignored): **1,000 mothers** cost about USD 200-300 a season (Rs
17,000-26,000), and the fixed AWS cost is near zero because every service is pay per request and much of it
falls inside the Free Tier; **100,000 mothers** cost about USD 20,000-30,000 (Rs 17-26 lakh) against Rs 60-100
lakh of revenue at the Rs 60-100 price; **1,000,000 mothers** (about a third of India's yearly preterm births)
cost about USD 200,000-300,000 (Rs 1.7-2.6 crore) against Rs 6-10 crore, so gross margin stays at roughly
65-75%. The compute layer is the smallest part at every scale (about USD 5,000 for 10 million check-ins at
1M mothers, an estimate); speech and messaging dominate. Two levers, both labelled estimates: serving the
cached template audio for GREEN check-ins removes most Polly cost, and tap-first answers (voice only when the
mother chooses it) cut Transcribe roughly in half, which together bring the cost to about Rs 12-15 per mother
at 1M mothers. Reaching 100k+ also needs the data-model changes in section 4 (partition by ASHA, sharded
night rows, a fanned-out sweep), not more money.
