# Handoff

## Status (2026-12-20, 20:55 IST): video rendered, submission pending
- Final video: `demo/video/out/godi-demo.mp4` (gitignored). 2:50, 1920x1080, 30 fps, H.264 + AAC, -14 LUFS. Shows the real AWS console and CLI evidence (CloudFormation, DynamoDB, Step Functions, X-Ray, CloudWatch).
  Re-render: `cd demo/video/scenes; node render.mjs` (about 10 min). Preview: `--preview`. Audio: `audio/make_audio.py` regenerates music and SFX (wav files are gitignored).
- Writeup `demo/writeup.md` now covers the trust layer, Trust page, X-Ray, CloudWatch, the language toggle and the 511 tests. VIDEO LINK still to add after upload.
- Frontend fixes committed (92c64f7) and live on Amplify (job 7, 20 Dec 21:00, build OK, 32/32 mock checks): per-route tab titles, "Baby not found" on 404, Hindi Trust page text, a tapped answer no longer resends the voice transcript.
- UI polish pass (2765f07) live on Amplify job 8: ASHA cards half height (reasons behind Details, grouped by risk), Trust cards in plain words with Technical detail toggles, District banner and cost fine print trimmed, Home 3-step row and equal role cards, Mother and Replay instruction lines. Reviewer: no blockers; build OK, 32/32 mock checks, live pages load with no console errors.
- Amplify redeploy without the AWS CLI: boto3 via `uv run --offline --no-project --with boto3` (create_deployment, PUT the zip, start_deployment).
- Left: upload video to YouTube (unlisted, check signed-out), make repo public, fill the submission form before 23:59 IST.

## Status (2026-12-17, evening)
- Idea **Godi** approved. Docs: docs/idea.md, docs/architecture.md, research/findings.md, docs/aws-setup.md.
- Private repo: https://github.com/abhi-0404/godi (flip to public at submission).
- Backend (src/backend): SAM stack, 266 pytest tests green, sam validate and sam build OK. NOT deployed yet.
- Frontend (src/frontend): React + Vite + Leaflet, builds, offline mock mode mirrors the Python rules (check-mock.mjs passes).
- Reviewer pass done; fixes applied. Safety change: an unanswered lethargy question is never read as "no" (YELLOW, reason lethargy_unknown).
- Done since: 3-model ensemble forecast confidence, district/payer dashboard (/district), async voice (start + poll), eval suite (docs/evidence.md: triage 86/86 and 7,776-combination sweep with 0 unsafe GREEN; cold-night backtest; voice parser held-out 75% all-fields; coaching guard), cold-night alert at forecast <= 12C (2C margin from backtest). 387 backend tests green.
- In progress: demo/video-script.md, demo/writeup.md, demo/judge-faq.md (pitch writer agent).

## Status (2026-12-20, 17:05 IST): DEPLOYED
- New AWS account (Free plan, KYC verified), admin IAM user for the event,
  local CLI profile `godi` (ap-south-1). Delete the user after the event.
- Budget `godi-10usd`: email to the owner at 50% actual and 100% forecast of $10/month.
- Backend stack `godi` (ap-south-1): API https://8hz5zuhydg.execute-api.ap-south-1.amazonaws.com
  Seeded (25 babies), 6-night backfill done, sweep works, Polly audio works.
- Frontend on Amplify (manual zip deploy, app d4jg9ttpdlup1): https://main.d4jg9ttpdlup1.amplifyapp.com
  Redeploy: `VITE_API_URL=<api> pnpm build`, zip dist with forward-slash paths (Python zipfile, NOT
  Compress-Archive: its backslash paths make Amplify 404 the assets), then amplify create-deployment / start-deployment.
- Telegram bot @godi_asha_alerts_bot: workers A1 (ASHA) and N1 (ANM) both linked to the owner's Telegram chat (id in the WORKER rows, not in git).
- `.env` (gitignored) holds TELEGRAM_BOT_TOKEN and ADMIN_KEY.

## Open issues
- Bedrock: every Converse call returns "Operation not allowed" on this new account (all models, all regions, even
  with admin creds). Not a code problem: new-account Bedrock limit. App falls back to template coaching
  (coaching_source "template"). Retry `aws bedrock-runtime converse --profile godi ...`; if still blocked, open an
  AWS Support case (Account and billing, free) asking to enable Bedrock.
- CORS: fixed and deployed 20 Dec; API allows only FrontendOrigin (the Amplify URL). AWS Support case for Bedrock opened 20 Dec (Bedrock Allowlisting).
- Delete the downloaded IAM access-key CSV (the key now lives in ~/.aws/credentials).

## Deploy checklist (after sign-in)
1. `uvx --from aws-sam-cli sam build` then `sam deploy --guided --profile godi --region ap-south-1` with parameters TelegramBotToken (from .env), AdminKey (random), EscalationTimeoutSeconds=120.
2. POST /admin/seed with header x-admin-key. Re-seed before recording the video (ages drift).
3. Amplify Hosting from the GitHub repo: env AMPLIFY_MONOREPO_APP_ROOT=src/frontend, VITE_API_URL=<ApiUrl>; add the SPA rewrite rule (see reviewer note in git log / architecture). Then redeploy the stack with FrontendOrigin=<amplify url>.
4. Check /checkin returns coaching_source "bedrock"; if "template", set BEDROCK_REGION=us-east-1, MODEL_ID=us.amazon.nova-2-lite-v1:0.

## How to run locally
- Backend tests: `cd src/backend; uv sync; uv run pytest`
- Frontend: `cd src/frontend; pnpm install; pnpm dev` (empty VITE_API_URL = mock mode)

## Status (2026-12-20, 17:30 IST): submission prep
- Done today: CORS pinned to Amplify (deployed, verified); coaching-source chip on YELLOW/RED cards (deployed to Amplify);
  CI workflow (.github/workflows/ci.yml, not yet run on GitHub); judge-ready README (criteria map, build status, hero image);
  video script rewritten to 2:54 + demo/captions.srt; competitor scans and judge score in docs/; live RED rehearsal passed (docs/AUDIT_LOG.md).
- Bedrock still blocked; AWS Support case opened 20 Dec (category Bedrock Allowlisting). If enabled, the chip switches to "Coached by Amazon Bedrock" by itself.
- Left (in order): re-seed (POST /admin/seed) right before recording; record and upload the video (YouTube, unlisted ok, opens signed-out);
  replace VIDEO_LINK_TBD in README and captions end card; commit, push, make repo public, watch CI; fill the form at
  https://www.wemakedevs.org/aws/winter/submit; SheerID verification if not done. All uncommitted until Abhishek asks.

## Status (2026-12-20, 18:35 IST): trust layer + EN/HI live
- Deployed: backend trust layer (confidence on voice answers, "why" on triage and the ASHA list, coaching safety check,
  /quality endpoint 8/8 evals) and frontend trust UI + English/Hindi toggle (Amplify).
- Verified 18:30: backend 511 pytest green, check:mock 32/32, frontend build OK; live /quality shows 8/8,
  toggle switches the interface both ways, ASHA page loads live forecast (122 forecasts, 3 models).
- Known gap: Trust page body text stays English in Hindi mode.
- Committed and pushed 18:55 (f5bbe48, 6d248cc, f4d2f17); CI green on GitHub (backend + frontend). Repo still private.
- Reviewer fixes deployed 18:45 (see AUDIT_LOG). Left: re-seed; record and upload video; replace VIDEO_LINK_TBD; make repo public; submit form.
