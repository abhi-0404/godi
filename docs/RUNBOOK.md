# Godi runbooks and playbooks

Runbooks are for routine, well-understood tasks (Well-Architected OPS07-BP03). Playbooks are for
investigating events where the cause is not known yet (OPS07-BP04). Every entry has four parts: **Detect**,
**Diagnose**, **Mitigate**, **Verify**.

Conventions
- Region `ap-south-1`, CloudFormation stack `godi`, local AWS CLI profile `godi`.
- Placeholders in angle brackets: `<ApiUrl>` is the stack output `ApiUrl`, `<AppId>` is the first label of the
  Amplify host name, `<function>` is a physical function name from the stack. No key, token or account value is
  written in this file. Keep secrets in the gitignored `.env` or the local AWS profile.
- PowerShell examples use `curl.exe` and read the admin key from an environment variable you set yourself:
  `$env:ADMIN_KEY = "<value from your .env>"`.
- Find physical names once: `aws cloudformation describe-stack-resources --stack-name godi --profile godi --region ap-south-1`.
- Logs: `aws logs tail /aws/lambda/<function> --since 30m --profile godi --region ap-south-1` (logs are JSON).
- Alarm status: two alarms are in `src/backend/template.yaml` (`godi-api-5xx`, `godi-escalation-failed`).
  `godi-sweep-errors` is specified in `docs/WELL_ARCHITECTED.md` fix F5 and was not in the template at the time
  of writing. **None of the alarms has an action, so nobody is paged. Someone must open the CloudWatch
  console** (this is an ORR gap, see `docs/ORR.md`).
- Untested: these procedures were written from the template and code. Only the seed, backfill, redeploy and
  frontend zip steps have been run. The alarm and key-rotation playbooks have not been drilled.

---

# Part 1. Runbooks

## RB-1 Re-seed the demo data

When: before any recording, and any time baby ages have drifted (the seed anchors ages to today).

**Detect.** `GET <ApiUrl>/tonight` shows stale ages, a leftover RED, test check-ins from earlier runs, or
`GET <ApiUrl>/district` shows odd numbers.

**Diagnose.** `curl.exe <ApiUrl>/health`, then `curl.exe <ApiUrl>/tonight`. Confirm it is the right stack
and that you meant to reset it. Re-seeding with force replaces the 25 fictional babies.

**Mitigate.**
1. Reset: `curl.exe -X POST <ApiUrl>/admin/seed -H "x-admin-key: $env:ADMIN_KEY" -H "Content-Type: application/json" -d '{"force": true}'`
   (without `force` it only seeds an empty table).
2. Rebuild the 7-night history: `curl.exe -X POST <ApiUrl>/admin/backfill -H "x-admin-key: $env:ADMIN_KEY" -H "Content-Type: application/json" -d '{"days": 6}'`
   (`days` is 1 to 14, nights that already have rows are skipped).
3. Run tonight's sweep: `curl.exe -X POST <ApiUrl>/sweep`.

**Verify.** `/tonight` returns 25 babies with a ranked list. `/district` shows a 6 or 7 night history. A
call without the header returns 403 (the admin guard). Check the ASHA list for open alerts left by earlier tests, and clear any
with `POST /visit` (the effect of `force` on old alerts was not checked for this document).

## RB-2 Backend deploy

**Detect.** A code or `template.yaml` change is ready, or a parameter must change.

**Diagnose.** From `src/backend`: `uv run pytest` (387 tests) must pass, then `sam validate --lint`.

**Mitigate.**
1. `sam build`
2. `sam deploy --stack-name godi --region ap-south-1 --profile godi --capabilities CAPABILITY_IAM --resolve-s3 --parameter-overrides TelegramBotToken=<token> AdminKey=<key> EscalationTimeoutSeconds=120 FrontendOrigin=<amplify url> GitSha=<git short sha>`
   (first time, use `--guided`). Pass **every** parameter explicitly on every deploy: `TelegramBotToken` and `AdminKey`
   are `NoEcho` with an empty default, so if a value is ever lost the stack falls back to the empty default,
   which leaves `/admin/*` open and Telegram off. Do not commit a `samconfig.toml` that holds them.
3. Note the previous git sha first, for rollback (RB-4).

**Verify.** Stack status `UPDATE_COMPLETE`. `GET <ApiUrl>/health` is 200. A GREEN check-in on one demo baby
returns 200 with `coaching_source`. `GET <ApiUrl>/quality` reports the new `GitSha` once that route is live
(in progress, see `docs/TRUST_CONTRACT.md`). `POST /admin/seed` without the key returns 403. If CORS looks
wrong, `FrontendOrigin` was not passed.

## RB-3 Frontend deploy (Amplify manual zip)

**Detect.** A frontend change is ready, or `VITE_API_URL` changed.

**Diagnose.** In `src/frontend`: `pnpm check:mock` passes and `pnpm build` succeeds with
`VITE_API_URL=<ApiUrl>` set. An empty `VITE_API_URL` builds the offline MOCK app, which must never be
deployed (the header shows a MOCK badge).

**Mitigate.**
1. Build: `$env:VITE_API_URL = "<ApiUrl>"; pnpm build`.
2. Zip `dist` with **forward-slash entry names**. Do **not** use `Compress-Archive`: it writes backslashes,
   and Amplify then returns 404 for the assets (see `docs/COE.md`, COE-2). Use Python's `zipfile`, with
   each entry named by its path relative to `dist` using `/`, for example
   `uv run python -c "import zipfile,pathlib; r=pathlib.Path('dist'); z=zipfile.ZipFile('dist.zip','w',zipfile.ZIP_DEFLATED); [z.write(p, p.relative_to(r).as_posix()) for p in r.rglob('*') if p.is_file()]; z.close()"`
3. `aws amplify create-deployment --app-id <AppId> --branch-name main --profile godi --region ap-south-1`
   returns a `jobId` and a `zipUploadUrl`.
4. Upload: `curl.exe -T dist.zip "<zipUploadUrl>"`.
5. `aws amplify start-deployment --app-id <AppId> --branch-name main --job-id <jobId> --profile godi --region ap-south-1`.
6. The SPA rewrite rule must exist (a 200 rewrite to `/index.html`) so `/asha`, `/replay` and `/district`
   resolve. If a deep link 404s, the rule is missing.

**Verify.** Open the app URL in a private window: no MOCK badge, `/asha` and `/district` load on a hard
refresh. Fetch the main JS from the page source and confirm HTTP 200 and the new text (this is how the
coaching chip was checked). Keep the previous `dist.zip` for RB-4.

## RB-4 Rollback

**Detect.** After a deploy: the `godi-api-5xx` alarm, a failing check-in, or a wrong behaviour in the app.

**Diagnose.** Decide the scope: backend only, frontend only, or both. `aws cloudformation describe-stacks --stack-name godi`
shows the status. A failed update rolls back by itself to `UPDATE_ROLLBACK_COMPLETE`, and that is a
successful rollback.

**Mitigate.**
- **Failed backend update:** CloudFormation already rolled back. Fix the cause, then redeploy (RB-2). If the
  status is `UPDATE_ROLLBACK_FAILED`, run `aws cloudformation continue-update-rollback --stack-name godi`
  and read the failing resource in the events list.
- **Bad but successful backend deploy:** redeploy the previous git sha. `git checkout <previous sha>`,
  `sam build`, then `sam deploy` with the same parameters and `GitSha=<previous sha>`. Return to the branch
  afterwards (`git checkout main`).
- **Bad frontend deploy:** rebuild or reuse the previous known-good `dist.zip` and run RB-3 steps 3 to 5.
- There is no automatic canary or alias rollback (`DeploymentPreference` is not set), so rollback is
  manual and takes one deploy time.

**Verify.** `/health` is 200, a GREEN check-in works, the 5xx alarm returns to OK after 5 minutes (it
treats missing data as not breaching), and the bundle in the browser is the old one.

## RB-5 Key rotation

Rotate the Telegram token if it was pasted anywhere public, and the admin key if shared or suspected leaked.
Both live as Lambda environment variables set from stack parameters, so rotation is a redeploy.

**Telegram bot token**
1. **Detect.** The token was exposed, a teammate left, or the alert channel is being abused.
2. **Diagnose.** Confirm which bot. The token is in the gitignored `.env`, never in git.
3. **Mitigate.** In Telegram, ask @BotFather to revoke the bot's token and issue a new one (this invalidates the
   old one at once, so alerts stop until the redeploy). Put the new token in `.env`. Redeploy with
   `TelegramBotToken=<new>` (RB-2). The ASHA and ANM chat links are stored in DynamoDB `WORKER` rows, so they
   do not need re-linking unless the bot itself changed.
4. **Verify.** Send one controlled RED to a demo baby (this pages the linked phone, see the abuse note in
   `docs/AUDIT_LOG.md` T-3) and confirm the Telegram message, then acknowledge it with `POST /visit`.

**Admin key**
1. **Detect.** The key was exposed.
2. **Diagnose.** Check whether the table or a worker link was changed unexpectedly (`/district` and the
   `WORKER` rows).
3. **Mitigate.** Generate a new random value (16 characters or more), update `.env`, redeploy with
   `AdminKey=<new>` (RB-2). Never leave it empty: an empty key leaves `/admin/*` and `/telegram/*` open.
4. **Verify.** `POST /admin/seed` with the old key returns 403 and with the new key returns 200 (use no
   `force`, so nothing is wiped).

**After the event.** Delete the event IAM user and the downloaded access-key file (HANDOFF), and delete the
stack if unused.

---

# Part 2. Playbooks

## PB-1 Alarm `godi-api-5xx` fired

**Detect.** CloudWatch alarm `godi-api-5xx` (API Gateway `5xx` Sum above 0 in 5 minutes). Nobody is notified
automatically.

**Diagnose.**
1. API Gateway metrics: did all routes fail or one? Open the `godi-live` dashboard, panels "API Gateway 4xx and
   5xx" and "API Lambda errors".
2. Lambda logs for the API function, filter on errors: `aws logs tail /aws/lambda/<ApiFunction> --since 30m`.
3. X-Ray: open the trace for a failing request (tracing is active in the template) to see which downstream
   call failed (DynamoDB, Polly, Transcribe, Step Functions).
4. Known cause: a wrong-typed `feet` or `feeding` returned 500 instead of 400 (`docs/AUDIT_LOG.md` T-1). If
   that is the only error, it is bad input, not an outage.
5. Did a deploy just happen? If yes, treat it as a bad release.

**Mitigate.** Bad input only: no action, the alarm clears after 5 quiet minutes. Bad release: RB-4. A
dependency outage: the API already degrades (Polly down returns text without audio, Bedrock down uses the
template). DynamoDB or IAM errors: check the stack for drift and the function role.

**Verify.** `GET /health` 200, a GREEN check-in 200, no new errors in the log for 10 minutes, alarm OK.

## PB-2 Alarm `godi-escalation-failed` fired

**Detect.** `AWS/States ExecutionsFailed` above 0 for the escalation state machine. This is the most serious
alarm: a RED alert may not have reached a human.

**Diagnose.**
1. `aws stepfunctions list-executions --state-machine-arn <StateMachineArn> --status-filter FAILED --max-results 10`
2. `aws stepfunctions get-execution-history --execution-arn <arn>`: which state failed? A timeout or a failed
   `NotifyAsha` is already caught and sent to `NotifyAnm`, so a **failed execution means `NotifyAnm` itself
   failed** or the state machine had a definition or permission error. `NotifyAnm` has no `Retry`
   (`docs/WELL_ARCHITECTED.md` risk and fix F4).
3. Logs of the notify-ANM function, and whether the Telegram token is valid (PB-4).
4. Look up the alert: `GET /alerts` shows it open or acked.

**Mitigate.**
1. **Human first.** Tell the ASHA or ANM directly by another route (a call), and tell them the baby id from
   the alert. A RED must reach a person even if the automation did not.
2. Once a person has confirmed, record it with `POST /visit` (or `/ack`) for that baby.
3. Fix the cause (token, permission, a transient error) and, if the execution failed on a transient error,
   redrive it: `aws stepfunctions redrive-execution --execution-arn <arn>`.

**Verify.** No failed executions in the last 5 minutes, the alert is acked, and one controlled RED on a demo
baby ends in `Resolved` (ack) or `EscalatedToAnm` (timeout), never `FAILED`.

## PB-3 Alarm `godi-sweep-errors` fired

**Detect.** Alarm `godi-sweep-errors` (`AWS/Lambda Errors` for the sweep function above 0). It is specified in
`docs/WELL_ARCHITECTED.md` fix F5. If it is not in the deployed stack, detect the same thing from the
function's Errors metric or from a missing night on `/district`.

**Diagnose.**
1. Logs of the sweep function around 18:00 IST (the schedule is `cron(0 18 * * ? *)`, `Asia/Kolkata`).
2. A timeout? The function has the global 30 second timeout and makes two network calls plus one query per
   baby, so growth or a slow Open-Meteo response can time out (`docs/WELL_ARCHITECTED.md` Reliability).
3. A weather failure does not raise: the sweep reports `forecast_error` instead. Check `/tonight` for it.
4. The schedule has no retry policy and no dead-letter queue, so a failed run is not retried.

**Mitigate.** Run the sweep by hand: `curl.exe -X POST <ApiUrl>/sweep`. If a past night is missing, use
`POST /admin/backfill` (RB-1 step 2). If it times out, raise the sweep timeout (fix F3) through RB-2.

**Verify.** `/tonight` shows today's date, a ranked list and a forecast with its model agreement.
`/district` has no gap in the history. Alarm OK.

## PB-4 Telegram alerts are not arriving

**Detect.** A RED was raised (an open alert shows in the ASHA dashboard) but no Telegram message, or
the Step Functions run reached the ANM step without the ASHA message.

**Diagnose.**
1. Is the token set? The `TelegramBotToken` parameter defaults to empty, which disables Telegram. A redeploy
   without it blanks it.
2. Is the token valid? Revoked tokens fail. Check the notify-ASHA function logs for a Telegram API error.
3. Is the worker linked? The ASHA and ANM chat links are in the DynamoDB `WORKER` rows. The person must have
   started the bot, and `POST /telegram/register` or the `/telegram/updates` route (both need `x-admin-key`)
   links them.
4. Telegram itself down, or a network error from the Lambda: check the logs.

**Mitigate.** The in-app alert list on the ASHA dashboard always works, so tell the ASHA to watch it (and call
her). Fix the token (RB-5) or re-link the worker. There is no second channel in the demo (production would add
SMS or voice, `docs/ADR.md` ADR-4).

**Verify.** One controlled RED to a demo baby reaches the phone, the ASHA acks with `POST /visit`, and the
state machine run ends `SUCCEEDED`.

## PB-5 Bedrock is blocked or failing

**Detect.** `coaching_source` is `template` in check-in responses, the chip on the card says so, and the
`CoachingSource` metric shows `template` only. This is the expected state on the current account.

**Diagnose.** Try a direct call: `aws bedrock-runtime converse` with the `godi` profile, a model id and region
from the template (`MODEL_ID`, `BEDROCK_REGION`). "Operation not allowed" means the account restriction in
`docs/COE.md` COE-1. An access-denied error means IAM. A throttling or timeout error means load (the client
uses a 6 second read timeout and one attempt).

**Mitigate.** No customer action is needed: the rules still decide and the template speaks. For the account
block, follow up on AWS Support case 179776726100210. For IAM, check the function role against the Bedrock
statement in `template.yaml`. Do not claim Bedrock coaching in the demo while the source says `template`.

**Verify.** Once enabled, a check-in returns `coaching_source: bedrock`, the guardrail still passes or falls
back, and `python -m evals.coaching_safety_eval --live` is run and its result published.

## PB-6 A Step Functions execution seems stuck waiting

**Detect.** An escalation execution stays `RUNNING` after the escalation timeout. Remember it is **meant** to
wait: `NotifyAsha` uses `waitForTaskToken`, and waiting for up to `EscalationTimeoutSeconds` (120 by default in
the demo) is normal. Only worry past that.

**Diagnose.**
1. `aws stepfunctions describe-execution --execution-arn <arn>` and the history: is it in `NotifyAsha`?
2. The timeout comes from `TimeoutSecondsPath: $.timeout_s`, so check what `timeout_s` the API passed in the
   input. A very large value would wait very long.
3. Was the alert already acked in DynamoDB? An ack that raced the token being stored is handled, but check
   the alert status with `GET /alerts`.
4. Did the notify-ASHA function fail before storing the token? Check its logs.

**Mitigate.** If a person has handled the baby, ack it with `POST /visit` or `POST /ack` for the alert, which
completes the task. If the ASHA has not been reached, tell the ANM directly, then ack. As a last resort,
`aws stepfunctions stop-execution --execution-arn <arn>` after a human has the case (stopping does not alert
anyone).

**Verify.** The execution is `SUCCEEDED` (ack path) or `SUCCEEDED` through `EscalatedToAnm` (timeout path),
and the alert is acked in `GET /alerts`.
