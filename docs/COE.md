# Correction of Error (COE) documents

Format follows the AWS COE: Summary, Impact, Timeline, 5 Whys, What went well, Action items with owner and
date. Blame-free: each "why" asks what the system allowed, not who erred. A fix is planned for every why, not
only the last.

Sources: `docs/HANDOFF.md`, `docs/AUDIT_LOG.md`, `README.md`, `docs/evidence.md`, `docs/WELL_ARCHITECTED.md`.
Exact minutes were not logged for every step, so times marked "approx" are taken from the HANDOFF entries.
Where a cause is an inference and not something AWS confirmed, it says so. Dates marked "proposed" are
targets, not commitments made on anyone's behalf. All data in the system is fictional, so there was no
customer impact in either incident.

Owner of every action below is Abhishek (sole author) unless stated.

---

## COE-1: Amazon Bedrock returns "Operation not allowed" on a new AWS account

### Summary
On 20 Dec 2026, the first day the stack ran on a new AWS account, every Amazon Bedrock `Converse` call from
the API Lambda failed with "Operation not allowed", for every model and every region we tried, including from
the admin IAM user. Godi's coaching text therefore came from the fixed Hindi template instead of Amazon Nova 2
Lite on every check-in. The product kept working and said which coach ran (`coaching_source: template`).
AWS Support case 179776726100210 (category Bedrock Allowlisting) is open. As of this writing the case is not
resolved and Bedrock is still blocked.

### Impact
- **Customers:** none. All mothers, babies and ASHAs are fictional.
- **Product:** 100% of check-ins observed so far (for example the live RED rehearsal in `docs/AUDIT_LOG.md`)
  used the template coach. Status colours were unaffected, because the rules engine decides them and Bedrock
  only phrases the text.
- **Evidence and claims:** the live Bedrock safety run (`python -m evals.coaching_safety_eval --live`, 20
  scenarios) has not been run, so there is no measured number for how often Nova's first answer passes the
  guardrail. A live Bedrock call cannot be shown on the AWS console in the demo. The README carries a
  "Blocked" row and a "Bedrock, plainly" note.
- **Cost:** none from Bedrock. The AWS budget `godi-10usd` is the guard against any other drift.

### Timeline (IST, approx)
| When | Event |
|---|---|
| 17 Dec, evening | Backend built with 266 tests, then 387. The coach was tested only with a fake model. The stack was not deployed (HANDOFF) |
| 20 Dec, before 17:05 | First deploy to the new account. The first real `Converse` call returned "Operation not allowed" |
| 20 Dec, before 17:05 | Retried across several models and regions and with the admin IAM user. Same error each time, so not an IAM or code problem |
| 20 Dec | Support case 179776726100210 opened, category Bedrock Allowlisting |
| 20 Dec, 17:05 | HANDOFF records the stack as deployed, with the template fallback live and `coaching_source` `template` |
| 20 Dec, 17:20 | Live RED rehearsal confirms the template path end to end (alert, Step Functions RUNNING, then SUCCEEDED after the visit) |
| 20 Dec, 17:30 | A "coaching source" chip is deployed on YELLOW and RED cards, so users and judges can see which coach spoke. README gets the Blocked row |
| Open | Case unresolved. If Bedrock is enabled, the chip switches to "Coached by Amazon Bedrock" by itself |

### Metrics
- Bedrock calls that succeeded on this account: 0 (every attempt failed).
- Check-ins that fell back to the template: 100% of those observed.
- Detection time: at first deploy, about 3 days after the code was written.
- `CoachingSource` metric (Godi namespace, `Source` = `template` or `bedrock`) is on the `godi-live` dashboard
  (in the template; confirm the latest template is deployed).

### 5 Whys
1. **Why did mothers hear template coaching instead of Nova text?** Every Bedrock call failed, so the code
   fell back to the fixed template.
2. **Why did every call fail?** AWS returned "Operation not allowed" for all models and regions, even for an
   admin user. That points to an account-level restriction, not our IAM policy, region setting or request.
3. **Why does the account have that restriction?** It is a new account on the Free plan. We believe, but AWS
   has not confirmed, that new accounts can have Bedrock access held until allowlisted (inference; the open
   case asks AWS).
4. **Why did we find it only at deploy, about 3 days into the build?** The code path was tested only with a
   fake model, and the live evaluation was written but could not run because the development environment had
   no AWS credentials. No real Bedrock call was made until the account existed and the stack deployed.
5. **Why was there no earlier check that the account could call the services we depend on?** The plan had no
   "account readiness" step: a one-call check of each service (Bedrock, Polly, Transcribe) on the new account
   before building around it. We found none in the docs reviewed.

### What went well
- **The design failed safe.** The AI never sets the status, and any Bedrock failure falls back to the
  template. The product kept working on a blocked account (`docs/WELL_ARCHITECTED.md` section 3).
- **The fallback is honest.** `coaching_source` is in every response, a chip shows it on the card, and the
  README states the block in a "Blocked" row and a plain-language note. We did not hide it.
- **Fast containment.** The case was opened the same day, and the fallback was proven in a live rehearsal
  before any recording.
- **A reversible decision.** Bedrock turns on by itself when access arrives. No code change is needed.

### Action items
| # | Action | Fixes which why | Owner | Date | Status |
|---|---|---|---|---|---|
| 1 | Template fallback, `coaching_source` field and UI chip | 1, 2 | Abhishek | 20 Dec 2026 | Done |
| 2 | Open AWS Support case (Bedrock Allowlisting): 179776726100210 | 3 | Abhishek | 20 Dec 2026 | Done, awaiting AWS |
| 3 | README "Blocked" row and "Bedrock, plainly" note | 2 | Abhishek | 20 Dec 2026 | Done |
| 4 | Follow up on the case, retry `aws bedrock-runtime converse` with the `godi` profile | 3 | Abhishek | proposed 22 Dec 2026 | Open |
| 5 | When enabled: run `coaching_safety_eval --live` and publish the pass rate on `/quality` (in progress, see `docs/TRUST_CONTRACT.md`) | 4 | Abhishek | on enablement | Open |
| 6 | Write an account-readiness checklist (one real call per service on a new account, before building) and add it to `docs/RUNBOOK.md` | 5 | Abhishek | proposed 22 Dec 2026 | Open |
| 7 | When enabled: scope the Bedrock IAM grant to the one model and add a Bedrock Guardrail as a second layer (`docs/WELL_ARCHITECTED.md` F6, section 7) | 4 | Abhishek | on enablement | Open |

### Related items
`docs/HANDOFF.md` (Open issues), `docs/AUDIT_LOG.md` (17:20 rehearsal), `docs/evidence.md` section 4,
`docs/ADR.md` ADR-1, `docs/RUNBOOK.md` playbook "Bedrock blocked".

---

## COE-2: Amplify manual-zip deploy served 404 for the frontend assets

### Summary
On 20 Dec 2026 the React frontend was deployed to AWS Amplify Hosting by uploading a zip built with the
PowerShell `Compress-Archive` command. The zip stored entry paths with backslashes, and Amplify returned 404
for the built assets (the JS and CSS under `assets/`). The fix was to build the zip with Python's `zipfile`
module, which writes forward-slash paths. The site was redeployed and the live bundle was verified.

### Impact
- **Customers:** none (fictional data, no public users yet).
- **Product:** the live app URL would not load its code until the fix, so the demo and judging link would have
  shown a broken page (inference: a single-page app with 404 assets renders blank). It was found before any
  recording or submission.
- **Cost:** a few wasted deployments, no money.

### Timeline (IST, approx)
| When | Event |
|---|---|
| 20 Dec, before 17:05 | First Amplify manual deploy. The original plan was Amplify connected to the GitHub repo (HANDOFF checklist step 3), but the manual zip route was used |
| 20 Dec, before 17:05 | The app URL returned 404 for assets. Cause traced to backslash paths in the `Compress-Archive` zip |
| 20 Dec, before 17:05 | Zip rebuilt with Python `zipfile`, deployed with `amplify create-deployment` and `start-deployment`. HANDOFF records the procedure and a warning against `Compress-Archive` |
| 20 Dec, 17:05 | HANDOFF records the frontend live on Amplify |
| 20 Dec, 17:20 | Frontend redeployed with the coaching-source chip. The chip text was checked in the live bundle (`index-CTCQ1IgF.js`) |
| 20 Dec | README Deploy section updated: "build the zip with forward-slash paths", plus the SPA rewrite rule |

### Metrics
- Failed or broken deployments before the fix: not logged (at least 1).
- Time to detect and time to fix: not logged. Both happened on 20 Dec, before the 17:05 IST status entry.

### 5 Whys
1. **Why did users see a broken page?** The JS and CSS files returned 404.
2. **Why 404?** The zip's entry names used backslashes (`assets\index-xxxx.js`), and Amplify serves files by
   forward-slash path, so `/assets/index-xxxx.js` matched nothing (inference from the observed fix; Amplify
   behaviour was not read from its documentation).
3. **Why backslashes?** `Compress-Archive` on the Windows development machine wrote them (HANDOFF).
4. **Why was a hand-built zip used at all?** The deploy was a manual one-off instead of a pipeline build
   (Amplify from the GitHub repo), so the artifact was made by a local command whose output was never checked.
5. **Why was the broken artifact not caught before upload?** No step inspected the zip or fetched an asset URL
   after the deploy, and the procedure was not written down until after the failure.

### What went well
- It was caught on first load, before any recording, submission or judging.
- The root cause was isolated to one command, and the working method was written into `docs/HANDOFF.md` and
  `README.md` the same day.
- Later frontend deploys were verified by fetching the live bundle and checking for the new text.

### Action items
| # | Action | Fixes which why | Owner | Date | Status |
|---|---|---|---|---|---|
| 1 | Build the zip with Python `zipfile` (forward-slash paths) | 3 | Abhishek | 20 Dec 2026 | Done |
| 2 | Record the warning and the procedure in `docs/HANDOFF.md` and `README.md` | 5 | Abhishek | 20 Dec 2026 | Done |
| 3 | Write the exact steps as a runbook (`docs/RUNBOOK.md`, "Frontend deploy"), including a post-deploy asset check | 5 | Abhishek | 20 Dec 2026 | Done |
| 4 | Commit a small `zip_dist` script to `app` tooling so the zip is never hand-made (needs a code change, not done in this docs pass) | 3, 4 | Abhishek | proposed 22 Dec 2026 | Open |
| 5 | Add a scheduled smoke check that fetches `/` and the main JS asset and fails on non-200 (`.github/workflows/smoke.yml`, see `docs/AMAZON_BAR.md`) | 5 | Abhishek | proposed 22 Dec 2026 | Open |
| 6 | Connect Amplify to the GitHub repo (monorepo root `src/frontend`) so Amplify builds the artifact | 4 | Abhishek | proposed after the event | Open |

### Related items
`docs/HANDOFF.md` (Status 20 Dec 17:05), `README.md` Deploy, `docs/RUNBOOK.md` "Frontend deploy" and "Rollback".
