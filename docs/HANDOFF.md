# Handoff

## Status (2026-12-17, evening)
- Idea **Godi** approved. Docs: docs/idea.md, docs/architecture.md, research/findings.md, docs/aws-setup.md.
- Private repo: https://github.com/abhi-0404/godi (flip to public at submission).
- Backend (src/backend): SAM stack, 266 pytest tests green, sam validate and sam build OK. NOT deployed yet.
- Frontend (src/frontend): React + Vite + Leaflet, builds, offline mock mode mirrors the Python rules (check-mock.mjs passes).
- Reviewer pass done; fixes applied. Safety change: an unanswered lethargy question is never read as "no" (YELLOW, reason lethargy_unknown).
- Done since: 3-model ensemble forecast confidence, district/payer dashboard (/district), async voice (start + poll), eval suite (docs/evidence.md: triage 86/86 and 7,776-combination sweep with 0 unsafe GREEN; cold-night backtest; voice parser held-out 75% all-fields; coaching guard), cold-night alert at forecast <= 12C (2C margin from backtest). 387 backend tests green.
- In progress: demo/video-script.md, demo/writeup.md, demo/judge-faq.md (pitch writer agent).

## Blocked on the user
- Sign in to the AWS console and Telegram Web in the Chrome tabs (Claude tab group). Then Claude creates the IAM deploy user/profile `godi`, the Telegram bot, and deploys.

## Deploy checklist (after sign-in)
1. `uvx --from aws-sam-cli sam build` then `sam deploy --guided --profile godi --region ap-south-1` with parameters TelegramBotToken (from .env), AdminKey (random), EscalationTimeoutSeconds=120.
2. POST /admin/seed with header x-admin-key. Re-seed before recording the video (ages drift).
3. Amplify Hosting from the GitHub repo: env AMPLIFY_MONOREPO_APP_ROOT=src/frontend, VITE_API_URL=<ApiUrl>; add the SPA rewrite rule (see reviewer note in git log / architecture). Then redeploy the stack with FrontendOrigin=<amplify url>.
4. Check /checkin returns coaching_source "bedrock"; if "template", set BEDROCK_REGION=us-east-1, MODEL_ID=us.amazon.nova-2-lite-v1:0.

## How to run locally
- Backend tests: `cd src/backend; uv sync; uv run pytest`
- Frontend: `cd src/frontend; pnpm install; pnpm dev` (empty VITE_API_URL = mock mode)
