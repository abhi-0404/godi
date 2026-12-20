# Godi submission video: production spec (single source of truth)

Deadline: final MP4 by 22:15 IST on 20 Dec 2026. Hard limit 2:55 (rule is 3:00). Target 2:45-2:52.
Output: `demo/video/out/godi-demo.mp4`, 1920x1080, 30 fps, H.264 (yuv420p, CRF 18), AAC 192k, loudness about -14 LUFS.
Everything in `demo/video/` except `out/`, `frames/` and `node_modules/` is committed. Large binaries (mp4, wav, png frames) are gitignored.

## Look and feel: modern, minimal, product-launch. NOT "AI-looking".
- Do: flat solid backgrounds, generous whitespace, one accent colour at a time, precise typography, real product screenshots in clean device frames, subtle depth (one soft shadow), eased motion (cubic-bezier(0.22, 1, 0.36, 1) for entrances, 400-700 ms), masked text reveals, counters that tick up, a cursor that moves on a curve and clicks with a small ripple, gentle zoom-ins (scale 1.0 to 1.08) on the part of a screenshot that matters.
- Do not: purple/blue neon gradients, glowing orbs, particle fields, glassmorphism everywhere, stock "AI brain" imagery, emoji, rainbow palettes, text that bounces or spins, more than 2 typefaces.
- Palette (from the app, so video and product match):
  - Night `#1B1F4B` (primary dark background), Night-2 `#2B3170`
  - Cream `#FFF8EF` (primary light background), Paper `#FFFFFF`, Line `#E6DFD3`
  - Saffron `#F28C28` (the single accent), Saffron-light `#FFE9CF`
  - Ink `#1D2140` (text on light), Muted `#5A6086`
  - Status only: Red `#C8372D`, Amber `#E0A100`, Green `#167A43`
- Type: "Inter Tight" (Google Fonts) for Latin, weights 500/600/700, tight tracking (-0.02em) on headlines; "Noto Sans Devanagari" for Hindi. Headlines 72-110 px, body 34-40 px. Never below 28 px on screen.
- Safe area: 96 px margins. Lower-third captions for every spoken line (English), 34 px, cream on Night at 85% opacity, bottom 120 px.
- Every scene carries a tiny corner tag: "Fictional demo data" (bottom-right, 22 px, Muted) where people or data appear.

## Audio
- Voiceover: Amazon Polly, voice Kajal, engine neural, language en-IN (Hindi lines with language hi-IN, same voice). Rate about 150 wpm. Generated per scene into `demo/video/audio/vo/<scene>.mp3` plus `demo/video/audio/timings.json` = [{scene, file, duration_s}].
- Music bed: original, generated (no third-party music). Warm, minimal: soft piano/pad chords at about 80 bpm, ducked to -24 dB under voice, swells to -16 dB in scene gaps. `audio/music.wav`.
- SFX (generated, short, tasteful, -18 to -22 dB): `whoosh.wav` (scene transitions, 300 ms filtered-noise sweep), `click.wav` (cursor click, 40 ms), `pop.wav` (card appear, 80 ms), `buzz.wav` (phone vibration, 2 x 400 ms, 170 Hz), `chime.wav` (success, two soft sine notes), `alert.wav` (RED alert, one low two-tone), `tick.wav` (counter ticks, very quiet).
- Final mix in ffmpeg: VO 0 dB, music ducked by sidechain or volume automation, SFX at the cue times in `cues.json`.

## Storyboard (times are targets; real VO durations from timings.json win)

| # | Scene id | ~Dur | Visual | Voiceover (English; keep it this short) |
|---|---|---|---|---|
| 1 | s01_cold_open | 8s | Night background. A phone (minimal frame) lights up; a Telegram-style card slides in: "RED: Sunita ki beti, 9 days, 1.8 kg. Check now." Buzz SFX. Top-left small text types in: "Bahraich, Uttar Pradesh. 9:40 PM. 4°C." | "It is 9:40 on a cold-wave night in Bahraich. An ASHA worker's phone buzzes." |
| 2 | s02_problem | 18s | Cream background. Kinetic type: "19%" counts up, label "of newborns found cold at home in winter", then "3%" "in summer" side by side as two bars. Then "+80% mortality for every 1°C drop". Sources in 22 px under each. | "In winter, one in five newborns at home is found cold, against three in a hundred in summer. Every degree lost raises the risk of death by eighty percent. And no one is watching the forecast for the baby." |
| 3 | s03_logo | 7s | Night. The word "Godi" (and गोदी under it) reveals with a mask wipe, saffron dot. One-liner below. | "Godi tells the ASHA which newborn to check first, on the nights that matter." |
| 4 | s04_how | 16s | Cream. Three steps draw left to right with a thin connecting line: 1 "6 PM: forecast sweep" (EventBridge icon), 2 "Mother answers by voice, in Hindi" (mic), 3 "RED goes to the ASHA, then the ANM" (Step Functions). Each step lights saffron as the VO reaches it. | "Every evening at six, Godi checks tonight's forecast against every newborn. Mothers answer three questions by voice, in Hindi. If a baby is in danger, the ASHA is alerted, and if she does not respond, her supervisor is." |
| 5 | s05_mother | 26s | Phone frame on Cream, live app screenshots: voice prompt screen, then answers, then the RED result card; cursor taps; zoom on the "Why this result" panel showing rules fired and decision confidence. Hindi audio snippet optional. | "Sunita hears the questions in Hindi and simply says what she sees: the feet are cold, she is not feeding well. Godi applies fixed WHO newborn rules, not a guess from a language model. The result is RED, and Godi shows exactly why, and how sure it is." |
| 6 | s06_asha | 20s | Desktop browser frame (minimal, no real browser chrome clutter). ASHA page: forecast confidence chip "75% chance of a cold night, 2 of 3 models agree" zooms; then the list with High/Medium/Low; zoom on "why this baby first"; the RED alert appears with alert SFX. | "Meena, the ASHA, sees tonight's list, ordered by risk. The forecast comes with its own confidence: 122 forecasts from three weather models. Each baby shows why it is on top. When Sunita's alert arrives, Meena knows where to go first." |
| 7 | s07_aws | 30s | Night. Animated architecture: EventBridge Scheduler -> Lambda -> DynamoDB; API Gateway -> Lambda; Step Functions (wait for task token) -> Telegram; Polly; Transcribe/S3; Amplify; CloudWatch; X-Ray. Services light in flow order. Then a fast, clean sequence of REAL console screenshots in a framed card, 2.5-3 s each, with a saffron highlight box on the key detail: EventBridge schedule (cron 18:00 Asia/Kolkata), Step Functions graph (execution SUCCEEDED), DynamoDB items, X-Ray trace map, CloudWatch JSON log line, Amplify deployed. | "Godi runs entirely on AWS. EventBridge Scheduler starts the six PM sweep. Lambda and DynamoDB score every baby. Step Functions waits for the ASHA's response and escalates if it never comes. Polly speaks Hindi to the mother. Every request is traced in X-Ray and logged in CloudWatch, and the app is served by Amplify." |
| 8 | s08_trust | 22s | Cream. Trust page screenshot slides in; then four big counters tick up in a 2x2 grid: "86/86 triage scenarios", "7,776 answer combinations, 0 unsafe GREEN", "511 automated tests", "101/102 confident voice answers correct". Badge "8/8 evaluations passing". | "Trust is built in. Every number on Godi's trust page comes from a test you can re-run: eighty-six of eighty-six triage scenarios, a sweep of seven thousand seven hundred seventy-six answer combinations with zero unsafe greens, and five hundred eleven automated tests." |
| 9 | s09_impact | 16s | District dashboard screenshot (cost per mother), then the Replay of January 2024 cold wave as a quick zoom. English/Hindi toggle flips once on screen. | "For a district, Godi costs a few rupees per mother per winter. Replaying the January 2024 cold wave shows which nights it would have raised the alarm. And the whole app works in English and Hindi." |
| 10 | s10_close | 10s | Night. "Godi" mark, line: "Warmth, on the nights that matter." Live URL and GitHub URL in 30 px. Bottom: "Fictional demo data. Decision support, not a medical device. Built on AWS." | "Godi. Because the coldest nights should never catch a newborn alone." |

Transitions: 300-400 ms slide/fade with whoosh; never more than one transition style per pair of scenes.

## Files and owners
- `demo/video/capture/` (capture agent): Playwright scripts; screenshots at deviceScaleFactor 2 into `demo/video/assets/app/<name>.png` and `manifest.json` describing each (what it shows, key element bounding boxes in CSS px for zoom/highlight targets).
- `demo/video/assets/aws/` (lead): real AWS console screenshots, account id blurred.
- `demo/video/audio/` (audio agent): `vo/*.mp3`, `timings.json`, `music.wav`, `sfx/*.wav`, `make_audio.py`.
- `demo/video/scenes/` (compositor agent): one HTML file per scene, pure HTML/CSS/JS animations driven by a single `window.__seek(t)` function (deterministic, no wall-clock timers), plus `render.mjs` that loads each scene in Playwright at 1920x1080, seeks every 1/30 s, screenshots frames to `demo/video/frames/<scene>/%05d.png`, then ffmpeg assembles, adds transitions, mixes audio from `cues.json` and writes `out/godi-demo.mp4`.
- Toolchain package: `demo/video/package.json` with `playwright@1.65.2` only (already in the pnpm store; browsers already installed). Run with `pnpm install --offline` inside `demo/video`.

## Facts you may show (all verified)
- Live app: https://main.d4jg9ttpdlup1.amplifyapp.com ; repo: https://github.com/abhi-0404/godi ; region ap-south-1.
- 19% newborns cold at home in winter vs 3% in summer (Lunze 2013 review, Haryana); mortality +80% per 1°C drop (Nepal cohort, same review); 46% of newborn deaths at home (DLHS-4).
- 86/86 triage scenarios; 7,776-combination sweep, 0 unsafe GREEN; 511 backend tests; voice fields at confidence >= 0.9 right 101 of 102; Trust page 8/8 evals; forecast 122 members from 3 models (ICON, GFS, ECMWF).
- Bedrock is wired but blocked on this new account; coaching uses a fixed Hindi template that passes the same safety checks. Do NOT show or say "coached by Bedrock".
- No em dashes or en dashes in any on-screen text.
