# Architecture Decision Records

Short records in the lightweight ADR style: context, decision, consequences. The decisions were made during the
build window (17 to 20 Dec 2026). The records were written on 20 Dec 2026, after the fact, from
`docs/architecture.md`, `docs/evidence.md`, `docs/idea.md`, `docs/WELL_ARCHITECTED.md` and `template.yaml`.
Alternatives listed here are the reasoning we can reconstruct, not minutes of a meeting. All five are
**Accepted**. A record is replaced by a new one, not edited.

---

## ADR-1: Deterministic rules decide the status; the LLM only rewords

**Status:** Accepted. **Date:** 17 Dec 2026 (design), recorded 20 Dec 2026.

**Context.** A mother's answers must become GREEN, YELLOW or RED in a setting where a wrong GREEN can cost a
baby's life, and where a model can be wrong, can be talked into things, and can be unavailable. We also want
warm, personal Hindi, which rules alone do not give. Bedrock turned out to be blocked on our account, which
tested this choice for real.

**Decision.** `godi/rules.py` decides the status deterministically from IMNCI young-infant danger signs. A
missing or unclear answer is YELLOW, never GREEN, and an unanswered lethargy question is never read as "no".
The model (Amazon Nova 2 Lite on Bedrock) only phrases a fixed list of actions for a status the rules already
chose. Its text must pass `coach.acceptable()` (Devanagari share, length, no reassurance, diagnosis, medicine,
URL or digits other than 108, mandatory 108 for RED and ASHA for YELLOW) or a fixed Hindi template is spoken.
The mother's free text never reaches the model.

**Consequences.**
- Good: the safety property can be tested exhaustively. 86 of 86 scenarios and 7,776 combinations give 0
  unsafe GREEN and 0 missed RED. The model cannot lower a status or be prompt-injected through the transcript.
- Good: any Bedrock failure is harmless. The product works while Bedrock is blocked, and says so
  (`coaching_source`).
- Cost: the AI cannot improve triage, and the rules are only as good as the three questions and our reading
  of IMNCI (no paediatrician review yet).
- Cost: the guardrail is a phrase list and cannot be complete (held-out 4 of 12 caught at first). A managed
  Bedrock Guardrail is a planned second layer.
- Cost: the fixed template is less personal than model text.

---

## ADR-2: Step Functions `waitForTaskToken` for RED escalation

**Status:** Accepted. **Date:** 17 Dec 2026, recorded 20 Dec 2026.

**Context.** A RED alert must reach the ASHA, and if she does not acknowledge in time it must reach the ANM.
The wait is minutes long, must survive Lambda ending, must never silently drop, and an acknowledgement can
arrive before, during or after the wait. Alternatives considered: a cron job scanning open alerts, DynamoDB TTL
with a stream, a one-time EventBridge schedule per alert, and a delayed SQS message.

**Decision.** A Standard Step Functions state machine with a `lambda:invoke.waitForTaskToken` task. The ASHA
notification Lambda stores the task token on the alert. The ASHA's ack (or visit) calls
`SendTaskSuccess`. `TimeoutSecondsPath` takes the timeout from the `EscalationTimeoutSeconds` parameter, and
`Catch: States.ALL` routes both a timeout and a failed ASHA notification to the ANM. The execution name is
`alert-<alert_id>`, which makes a retried start idempotent.

**Consequences.**
- Good: a managed, visible timer. The execution graph and trace are what the video shows on the AWS console.
  A failure escalates, it never resolves silently. Ack before the token is stored, and ack after timeout, are
  handled in code.
- Good: tested live (RED, execution `RUNNING`, then `SUCCEEDED` after the visit; `docs/AUDIT_LOG.md`).
- Cost: Standard workflows charge per transition. Volume is RED alerts only, so it is small. Express cannot
  wait for a token for minutes with exactly-once behaviour.
- Cost: `NotifyAnm` has no `Retry`, so a transient error there fails the execution (fix F4 in
  `docs/WELL_ARCHITECTED.md`). The task token must never leave the server (it is stripped from `GET /alerts`).
- Cost: the ANM is the last level. There is no escalation above her.

---

## ADR-3: Single-table DynamoDB

**Status:** Accepted. **Date:** 17 Dec 2026, recorded 20 Dec 2026.

**Context.** Godi stores babies, nightly risk rows, check-ins, alerts and workers. Access patterns are known
and few: list babies, the night's ranked rows, a baby's latest check-ins, open alerts, workers. We want near
zero idle cost, no capacity planning and no connection management from Lambda.

**Decision.** One DynamoDB table `GodiTable`, `PK` and `SK` strings, `PAY_PER_REQUEST`. Item families are
separated by key prefix (for example `ROSTER` for babies and `NIGHT#<date>` for a night's rows). One table, one
IAM scope, one `DynamoDBCrudPolicy`.

**Consequences.**
- Good: pay per request, cheap at demo scale, encrypted at rest by default, one resource to secure and tear
  down, millisecond reads.
- Cost: all babies sit in a single `ROSTER` partition, `list_babies(asha_id)` filters in memory, and the sweep
  does one query per baby. Fine at 25 babies. Before 100,000 mothers the key design must change (partition by
  ASHA, shard `NIGHT#<date>#<asha_id>`, fan the sweep out). See `docs/WELL_ARCHITECTED.md` section 4.
- Cost: no ad hoc queries. A new access pattern needs a key or index change.
- Cost: no point-in-time recovery yet, and the table has no `Retain` policy (fix F2, ORR item 20).

---

## ADR-4: Telegram for the demo alert channel, not SMS

**Status:** Accepted for the demo only. **Date:** 17 Dec 2026, recorded 20 Dec 2026.

**Context.** The ASHA and ANM must get a push alert on a phone. Production channels would be WhatsApp or a
voice call. SMS in India needs DLT registration, which is not possible in the event window. WhatsApp Business
adds approval steps and a per-message cost (about USD 0.10 per mother, an assumption in
`docs/architecture.md`). The demo needs a real phone buzzing on camera.

**Decision.** Use the Telegram Bot API. The bot is created with @BotFather, the token is a stack parameter
(`TelegramBotToken`), and workers are linked by chat (stored in `WORKER` rows, not in git). The in-app ASHA
alert list always works, with or without Telegram.

**Consequences.**
- Good: free, no approval, set up in minutes, a real alert in the video.
- Cost: Telegram is the only push channel. A mother without a smartphone is not reached, and an ASHA must have
  Telegram. This is a demo channel, not a product channel.
- Cost: if the token is missing or revoked, alerts fail quietly except in logs (`docs/RUNBOOK.md` PB-4).
- Next: WhatsApp or a voice call, with SMS as an ANM fallback once DLT is available.

---

## ADR-5: Alert on a forecast of 12C or below (the cold-night threshold)

**Status:** Accepted, with the caveat below. **Date:** 17 Dec 2026 (HANDOFF records the 12C alert after the backtest), recorded 20 Dec 2026.

**Context.** A "cold night" in the risk score means an actual night minimum of 10C or lower
(`risk.COLD_NIGHT_C`). The forecast alert originally fired at 10C. The backtest (`evals/forecast_backtest.py`,
5 cold-belt locations, 640 nights over winters 2024-25 and 2023-24) showed the forecast ran about 1.3C too
warm in the January 2024 cold wave. At 10C the alert caught 85.4% and 74.5% of cold nights, so it missed
the coldest nights to come in fog.

**Decision.** Alert when the forecast night minimum is 12C or below, which is the 10C line plus a 2C safety
margin.

| Threshold | Winter | Recall | Precision | False alarms per 30 nights |
|---|---|---|---|---|
| 10C | 2024-25 | 85.4% | 84.9% | 2.05 |
| 12C | 2024-25 | 99.4% | 60.7% | 8.68 |
| 10C | 2023-24 | 74.5% | 98.1% | 0.35 |
| 12C | 2023-24 | 95.8% | 91.0% | 2.31 |

**Consequences.**
- Good: fewer missed cold nights (99% and 96% caught). For Patna, 10C caught 4 of 11 cold nights and 12C
  caught all 11.
- Cost: lower precision. About three nights in four are flagged in the mild winter, so the weather flag alone
  does not select babies. The risk score and the mother's check-in do that job.
- Caveat, stated plainly: the margin was tuned on the same two winters it is evaluated on, so it is a choice
  and not a proof. It needs a third winter or other regions to confirm. Persistence matched or beat the
  forecast on some measures, which supports keeping the nightly check-in rather than relying on weather.
- Revisit when real check-in data exists.
