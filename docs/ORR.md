# Operational Readiness Review (ORR) for Godi

Self-assessment, 20 Dec 2026, in the spirit of the AWS ORR (OPS05-BP04): curated questions that distill past
incidents, answered honestly, with evidence. Scope: the SAM stack `src/backend/template.yaml` (ap-south-1),
the handlers in `src/backend/godi/`, the frontend, and the docs. Godi is a demo with fictional data. Each "no"
and "partial" is rated for a production rollout with real mothers.

Status key: **yes** (in place and evidenced), **partial** (in place with a named gap), **no** (not in place).
"Configured, never triggered" means the template has it and it is deployed, but no live run has exercised it.

**Updated on the evening of 20 Dec 2026** after the trust layer and the Well-Architected fixes were deployed
and verified live (build `20d343d-trust`, `docs/AUDIT_LOG.md` cycle 2: 511 backend tests, 147 of 147 live
tests, `/quality` live with 8 evals passing, X-Ray, `godi-live` dashboard, 3 alarms, throttling, PITR, sweep
DLQ, `NotifyAnm` retry, scoped Bedrock IAM, API access logs). Rows 2, 3, 20 and 32 moved to yes, and row 16
moved from no to partial. The honest no's stay: no authentication on the write routes (11), secrets in Lambda
environment variables (12), alarms with no notification target (4), single region (22), no gradual deploy
(8), and no live Bedrock measurement because Bedrock is blocked (31).

Related: `docs/WELL_ARCHITECTED.md` (full risk detail and fixes F1 to F9), `docs/AMAZON_BAR.md` (gap table),
`docs/RUNBOOK.md`, `docs/COE.md`, `docs/ADR.md`, `docs/SAFETY.md`, `docs/TRUST_CONTRACT.md`.

## Scorecard

| Status | Count |
|---|---|
| yes | 15 |
| partial | 11 |
| no | 6 |
| Total | 32 |

## Part 1. Checklist

### Operational Excellence

| # | Question | Status | Evidence and notes |
|---|---|---|---|
| 1 | Is infrastructure defined as code and deployable in one command? | yes | One SAM template, `src/backend/template.yaml`. `sam build` then `sam deploy`. No pip dependencies, so a deploy cannot break on a package mirror |
| 2 | Are logs structured, and is each request traceable? | yes | `LoggingConfig: LogFormat: JSON`, `Tracing: Active` (functions) and `Tracing: Enabled` (state machine), plus API Gateway access logs (14-day retention), all deployed on 20 Dec evening (`docs/AUDIT_LOG.md` cycle 2). Lambda log groups themselves never expire |
| 3 | Are there business and service metrics on a dashboard? | yes | `godi/metrics.py` EMF metrics (`CheckIns`, `RedAlerts`, `CheckinLatencyMs`, `CoachingSource`, `LowConfidenceInputs`) and the `godi-live` dashboard, deployed (`docs/AUDIT_LOG.md` cycle 2). The public `/quality` page adds the eval results and a live check-in count |
| 4 | Do alarms notify a human? | no | Three alarms are deployed (`godi-api-5xx`, `godi-escalation-failed`, `godi-sweep-errors`) but none has an `AlarmAction` and there is no SNS topic, so nobody is told. Fix: `docs/WELL_ARCHITECTED.md` F5 (the topic and email part) |
| 5 | Are there runbooks and playbooks for the known failure modes? | partial | `docs/RUNBOOK.md` (5 runbooks, 6 playbooks, now covering all 3 alarms). Written from the template and code, and not drilled |
| 6 | Is there a blameless incident review process? | yes | `docs/COE.md` has two COEs (Bedrock blocked, Amplify 404) with 5 Whys and actions with owners |
| 7 | Is there a CI mechanism that blocks bad changes? | partial | `.github/workflows/ci.yml` runs `uv run pytest -q` and `pnpm build`. HANDOFF says it had not run on GitHub yet. No `sam validate`, no secret scan |
| 8 | Are deployments gradual with automatic rollback? | no | Manual `sam deploy`. No `AutoPublishAlias`, no `DeploymentPreference`. Rollback is a manual redeploy of the previous sha (`docs/RUNBOOK.md` RB-4) |
| 9 | Are decisions and quality measured by code, not opinion? | yes | `src/backend/evals/` regenerates every number in `docs/evidence.md`. `tests/test_evals_offline.py` runs the fast guards in `pytest`. 511 backend tests, 72 property tests, 147 of 147 live API tests (`docs/AUDIT_LOG.md` cycle 2), and the eval results are public at `/quality` |
| 10 | Are architecture decisions recorded? | yes | `docs/ADR.md`, 5 records |

### Security

| # | Question | Status | Evidence and notes |
|---|---|---|---|
| 11 | Are callers authenticated and authorised? | **no** | `POST /checkin`, `/visit`, `/ack`, `/sweep`, `/replay` have no auth. Anyone with a baby id can record a check-in or ack an alert, and a RED pages a real phone (`docs/AUDIT_LOG.md` T-3). Acceptable for fictional data only. Production: Cognito with a JWT authorizer, signed per-baby links for mothers |
| 12 | Are secrets stored in a managed secret store? | **no** | `TelegramBotToken` and `AdminKey` are `NoEcho` parameters, but land as plain Lambda environment variables, readable with `lambda:GetFunctionConfiguration`. Production: SSM `SecureString` read at cold start (a code change) |
| 13 | Is input validated at every entry point? | yes | `godi/api.py`: `_body`, `_str` (2,000 chars), enum checks, `temp_c` rejects NaN and infinity, S3 keys must start `uploads/`. Live tests send adversarial input (`src/backend/tests_live/`). The list-for-`feet` 500 and the echoed baby id (`AUDIT_LOG` T-1, T-2) are fixed, and the 147-test live suite passes |
| 14 | Is IAM least privilege? | partial | Table and bucket are scoped by SAM policies. Bedrock is now scoped to the one Nova 2 Lite model (fix F6 shipped). `polly:*`, Transcribe, `states:SendTask*` and `aws-marketplace:*` still use `Resource: '*'`. `S3CrudPolicy` also grants delete. "Not tonight" list in `docs/WELL_ARCHITECTED.md` |
| 15 | Is data encrypted and exposure minimised? | yes | S3 public access fully blocked, presigned URLs only, 7-day expiry, SSE-S3 by default. DynamoDB encrypted at rest by default. HTTPS API. Task token stripped from `GET /alerts`. Gap: S3 CORS allows any origin (demo only) |
| 16 | Is the API throttled and protected from abuse? | partial | Stage throttling is deployed: 20 requests per second, burst 40 (fix F1). The 429 behaviour has not been tested, there is no load test, no WAF (an HTTP API cannot attach one directly), and the write routes have no authentication (item 11). One open alert per baby bounds paging abuse |
| 17 | Is browser access restricted? | yes | API CORS pinned to the Amplify URL via `FrontendOrigin` (verified in `AUDIT_LOG`: other origins get no allow header) |

### Reliability

| # | Question | Status | Evidence and notes |
|---|---|---|---|
| 18 | Does every external dependency have a safe fallback? | yes | Bedrock to template, Polly to text only, Transcribe to "tap the answers", weather to `forecast_error`, Step Functions start failure to a direct ASHA message. Proven live: Bedrock is blocked and the product works (`docs/COE.md` COE-1) |
| 19 | Is the critical timer durable and idempotent? | yes | Escalation uses `waitForTaskToken` with `Catch: States.ALL` to the ANM. Execution name `alert-<alert_id>`. One open alert per baby. Ack-before-token and ack-after-timeout handled. Live rehearsal in `AUDIT_LOG` |
| 20 | Are there backups and a restore path? | yes | DynamoDB point-in-time recovery is on (fix F2, deployed). Caveats: no restore has been drilled, and `DeletionPolicy` is the default (Delete) on the table and bucket, which suits a demo teardown but not production |
| 21 | Do async paths retry and dead-letter? | partial | Shipped: `Catch` routes failures to the ANM, `NotifyAnm` retries Lambda service errors 3 times (F4), the 18:00 sweep has a retry policy (2 attempts), an SQS DLQ and a 120 s timeout (F3). All configured and deployed, but none was ever triggered, and there is no automated test or failure drill. `NotifyAsha` deliberately has no retry |
| 22 | Is there multi-AZ and multi-region resilience? | no | Single region, ap-south-1. Managed services are multi-AZ within it, but there is no disaster recovery. A deliberate trade for Indian data residency (DPDP Act); production would add backups and a pilot-light copy in an Indian region |
| 23 | Are race conditions and double writes safe? | partial | Alerts are deduplicated. Open-alert check is read then write, not conditional, and `POST /checkin` has no idempotency key (`docs/WELL_ARCHITECTED.md`, LRI items) |

### Performance Efficiency

| # | Question | Status | Evidence and notes |
|---|---|---|---|
| 24 | Is latency measured against a budget? | partial | Live test: `/tonight` min 439, median 581, p95 676 ms against a 1,500 ms budget (`AUDIT_LOG` Cycle 1). `CheckinLatencyMs` p50 and p95 on the live `godi-live` dashboard. No load test, no cold-start measurement |
| 25 | Does the data model hold at 100,000 mothers? | partial | Fine at 25 babies. Single `ROSTER` partition, in-memory ASHA filter, N+1 queries in the sweep. The partition-by-ASHA and fan-out plan is in `docs/WELL_ARCHITECTED.md` section 4. Memory is 512 MB for every function, which is a guess and has not been right-sized |

### Cost Optimization

| # | Question | Status | Evidence and notes |
|---|---|---|---|
| 26 | Is spend bounded, visible and attributable? | partial | Budget `godi-10usd` exists (console, not in IaC, per HANDOFF). Pay-per-request everywhere, cost per mother estimated at about Rs 22 on `/district`. No resource tags, and the Lambda log groups never expire (fix F7; only the API access-log group has 14-day retention) |

### Sustainability

| # | Question | Status | Evidence and notes |
|---|---|---|---|
| 27 | Is compute efficient and idle-free? | yes | arm64 Graviton for every function, no always-on compute, S3 expiry 7 days, Polly audio cached by text, smallest suitable model |

### Serverless Applications Lens

| # | Question | Status | Evidence and notes |
|---|---|---|---|
| 28 | Are function timeouts, memory and concurrency set deliberately? | partial | Global 30 s and 512 MB, except the sweep, which now has 120 s. No reserved concurrency (fix F9 depends on the account limit), and stage throttling is the only concurrency guard. The API is behind the 30 s API Gateway limit, so voice is asynchronous: start then poll |
| 29 | Is the state machine type and error handling appropriate? | yes | Standard workflow (Express cannot wait for a token for minutes), explicit `Catch`, tracing enabled |

### Generative AI Lens

| # | Question | Status | Evidence and notes |
|---|---|---|---|
| 30 | Is output checked, and is there a fallback? | partial | Custom guardrail `coach.acceptable()`: 30 of 30 adversarial outputs caught on the set it was designed on, **4 of 12 held-out at first** (`docs/evidence.md` section 4). Every coaching text now also passes 10 output checks (`coach.verify`): 42 of 42 tuned unsafe outputs caught, **12 of 16 (75%) on unseen ones**. Fixed template fallback. Self-consistency over 2 samples is built but only runs once Bedrock is on. No Amazon Bedrock Guardrails resource |
| 31 | Is the model's real-world quality measured? | no | The live Bedrock eval (`evals.coaching_safety_eval --live`, 20 scenarios) has not been run, because Bedrock is blocked (support case open). No measured pass rate for Nova's first answer. The offline evals are measured and public at `/quality` |
| 32 | Are confidence, explanations and quality visible to users? | yes | Live and asserted by the 147-test live suite: per-input confidence and `decision_confidence`, `explanation.rules_fired` with IMNCI sources, `coaching_check`, `coaching_source`, the `why` list on the ASHA ranking, and the public `/quality` page (8 evals, all passing). Contract: `docs/TRUST_CONTRACT.md`. The screens that show them are in `src/frontend` (`WhyPanel`, `Quality`) |

Also noted (not scored): no data-retention or deletion process for real data, no consent flow, no
paediatrician or regulatory review (`README.md` Limitations).

## Part 2. Risk register for the "no" items

| Risk | Item | Level for production | Cheapest next step | Needs redeploy |
|---|---|---|---|---|
| Anonymous callers can page the ASHA and ack alerts | 11 | High (fine for fictional data) | Stage throttling is on (F1, shipped); next Cognito and signed links for a pilot | Yes |
| Secrets readable as env vars | 12 | Medium | SSM `SecureString` fetched at cold start | Yes and a code change |
| Nobody paged on alarm | 4 | Medium | SNS topic with an email parameter and `AlarmActions` (F5, the alarms exist, the topic does not) | Yes |
| No gradual deploy | 8 | Low | `AutoPublishAlias` with `DeploymentPreference: Canary10Percent5Minutes`, alarms as hooks | Yes |
| Single region | 22 | Low | PITR is on; next a pilot-light copy in an Indian region | Yes |
| No live model measurement | 31 | Medium | Unblock Bedrock (`docs/COE.md` COE-1), run the live eval | No |

## Part 3. Responsible AI: Godi against the eight AWS dimensions

Dimensions from the AWS Generative AI Lens Responsible AI page (see `docs/AMAZON_BAR.md` section 1).

| Dimension | What Godi does | Evidence | Gap |
|---|---|---|---|
| Fairness | Triage is rule based and identical for every mother. The rules read only four answers: feet, feeding, lethargy and temperature | `src/backend/godi/rules.py`, `docs/evidence.md` section 1 | **Not evidenced.** No analysis across dialects, literacy or gender. Voice parser accuracy by language group exists only on developer-written text (dialect 50.0% before fixes, 100% after, on the same replies). Risk weights are hand-set. Real Bahraich speech is unmeasured |
| Explainability | Hindi reasons accompany every result. Live: `explanation.rules_fired` with the IMNCI source for each rule, per-input confidence and a decision confidence, and a `why` list (top 3 risk contributors) on every baby in the ASHA ranking | The 147-test live suite asserts the trust-contract fields (`docs/AUDIT_LOG.md` cycle 2); `docs/TRUST_CONTRACT.md`; "Why this result" panel in the app | Explanations describe the rules and inputs, not a learned model. The risk-score weights are hand-set, not fitted to outcomes |
| Privacy and security | Fictional data only. Recordings expire in 7 days, S3 is private, data is in ap-south-1, a task token is never returned. The LLM prompt carries no mother or baby name or id (`mother_name` removed, with a test over every seeded baby) | `template.yaml`, `docs/WELL_ARCHITECTED.md` section 2, `docs/SAFETY.md` rule 7 | No consent flow. The model uses a global inference profile that can process prompts in other regions, and age in days and birth weight are still sent. No auth on write routes. Secrets as env vars. Invocation logging state unknown |
| Safety | The AI never decides status. Missing answer is YELLOW, and a doubtful reassuring voice answer becomes unanswered. Every model text passes 10 output checks, with a template fallback. Every RED goes to a human, then a second human | 86 of 86 scenarios, 7,776 combinations, 0 unsafe GREEN, 0 missed RED (`docs/evidence.md`). Live RED rehearsal (`AUDIT_LOG`). Rule-by-rule map in `docs/SAFETY.md` | The checks are a phrase list that cannot be complete (12 of 16 unseen unsafe outputs caught; held-out guard 4 of 12 at first). No managed Bedrock Guardrail. No clinician review. Not a medical device, no regulatory review |
| Controllability | A human owns every RED. The model is optional: any failure uses the template. The mother can always tap the answers. Escalation timeout is a stack parameter | `template.yaml` (`EscalationTimeoutSeconds`), `godi/coach.py` | No runtime switch to turn the model off (it needs a redeploy or removing Bedrock access). No override for a wrong status other than a visit and ack |
| Veracity and robustness | Offline evals with held-out sets disclosed, an exhaustive sweep, 511 backend tests, 72 property tests, 147 live API tests (all passing) with adversarial input, a forecast backtest, and a voice calibration eval (fields heard at confidence 0.9 or more were right 101 of 102). All 8 evals are public at `/quality` | `docs/evidence.md`, `src/backend/tests_live/`, `AUDIT_LOG` cycles 1 and 2 | Datasets are small and developer written. The calibration set has only 7 fields below 0.75 confidence. Live Bedrock eval not run. Held-out voice result was 75.0% |
| Governance | Decisions recorded as ADRs, incidents as COEs, a risk register here, an audit log of test and fix cycles, a rule-by-rule safety map | `docs/ADR.md`, `docs/COE.md`, `docs/AUDIT_LOG.md`, `docs/SAFETY.md` | Single author, no independent reviewer of the clinical logic, no model card, no owner for clinical sign-off |
| Transparency | `coaching_source` says template or Bedrock, shown as a chip. Per-answer confidence, the rules that fired and the checks run on the coaching text are returned and shown. `/quality` publishes the eval results, build sha and a live check-in count. README and evidence state limits, held-out numbers and the Bedrock block. The screen says it is not a doctor's advice | `README.md` Limitations and Build status, `docs/evidence.md`, `docs/TRUST_CONTRACT.md` | No public model card or data card |

## Part 4. Verdict

Ready for a demo with fictional data: yes. Ready for real mothers: no. The blockers are no authentication on
write routes (item 11), no human is paged by an alarm (item 4), secrets in environment variables (item 12),
and no clinical or regulatory review. Backups (item 20) and throttling (item 16) were closed on 20 Dec
evening. The strongest assets are safe-failure design, evaluation as code with disclosed held-out
numbers, and honest status labelling.
