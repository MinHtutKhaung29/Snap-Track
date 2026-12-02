# MEMORY.md

## What This App Does
Snap-Track: a spending tracker where you type or photograph a payment in one chat thread and get a confirmed record. The AI files expenses, income, bills and installments; you ask questions in plain language and the answers are computed in SQL.

## Done So Far
- 2026-11-23: Added `AGENTS.md`, `.agents/` guard hooks, `MEMORY.md`, `DECISIONS.md`, `.gitignore`.
- 2026-11-24: Read all school documents, wrote `docs/base-plan.md` (v3), `docs/implementation-plan.md`, `docs/p005-technical-validation.md`.
- 2026-11-24: **P0 base** — MySQL 8.4.9, 8 tables applied twice cleanly, 9 categories seeded, `/health` ok. Branch `feat/p1-auth`.
- 2026-11-24: **P1 chat spine** — sentence → tool call → row → undo, behind a server-side confirm gate. Login scaffold behind `app/shared/auth.py`.
- 2026-11-24: Gemini wiring proven live (key as `?key=`, `.env` wins, retries on timeouts).
- 2026-11-25: **P2 receipts** — swipe queue, single-state receipt UI, any payment evidence accepted, camera inside the composer pill.
- 2026-11-25: **P3 commitments** — due-day clamping (31 → month end), installments that sum exactly, 毎月の支払い restored on the due row.
- 2026-11-25: **M4 UI foundation** — shell rebuilt from studied source, light by default with dark on system preference, split stylesheets, recipient read from transfer screenshots. Contrast sweep passes; hardcoded hex only inside palette blocks.
- 2026-11-25: Handoff claims re-checked, two chat bugs fixed: the greeting card now leaves on the first message, and reply bubbles carry a clock time without a reload.
- 2026-11-26: **M4 review follow-up** — receipt date prints as `2026年11月25日（水）` like the chat card, and a long payee wraps instead of being cut off with `…`. The review also found the receipts journey asserting a class M4 deleted (`.swipe`), so that suite had been passing nothing; it is fixed and now 5/5.
- 2026-11-26: **Merged and handed to the owner for phone testing.** PR #4 merged into `main` (`a235733`), server restarted on the merged code bound to `0.0.0.0:8010`, a scoped firewall rule opened port 8010 to the local subnet, and a Cloudflare quick tunnel published it so a phone on mobile data can use it. Wrote `docs/test-walkthrough.md` from real end-to-end runs (register → chat card → undo → photo → save → bill → dark mode).
- 2026-11-26: **Owner review rework.** Send button is an icon-only arrow outside the pill; every yes/no surface now uses one swipe card (tap + arrow keys still work); the model can ask a binary question as a card (`ask_user` + `/chat/answer`); Gemini thinking is off by default and the request timeout is 10s, which cut the worst-case turn from 124s to ~17s; base accent is `#4F7075` with an Arial stack and Japanese fallbacks; `/favicon.ico` 404 gone; `レシート` tab renamed `写真`; 「日付は推測です」 hidden when the date is today.
- 2026-11-27: **Shade replaced blur, and the dialog focus ring removed** — the owner said the blur hid the chat he wants to read, so the veil is now a 30% tint with no `backdrop-filter`. Focusing the dialog also drew the global accent focus ring as a fat teal border around the card; `outline:none` for the modal card only. Pushed as `0cdb248`.
- 2026-11-28: **New machine, clean setup** — repo re-cloned to `C:\users\user\desktop\snapandtrack`. MySQL 8.4.9 unpacked from the no-install ZIP (no admin needed), data in `%USERPROFILE%\mysql-data`, started by hand on 127.0.0.1:3306. `.venv` built, `.env` written by `db/provision.py`, 8 tables and 9 categories applied twice cleanly, `/health` green on 8010. `requirements.txt` was missing `pillow`, `qrcode` and `playwright`, which is why the app would not even import here; all three are now listed. The AI is live again on a fresh key.
- 2026-11-28: **P4 facts and history** — `save_fact` and `search_history` exist and are wired into the chat. A stated day is stored as a fact (`25日` → `25`), facts ride in every later prompt as `給料日: 25`, and a question like 「コンビニで何買ったっけ?」 searches the user's own messages plus their money. No confirm card, because no money is written. Detail in `docs/p4-facts-and-history.md`, visual report at `documents/_extract/p4-report/report.html`.
- 2026-11-29: **M5 chat only** — every money message in chat saves at once: expenses, income, bills and installments. The confirm card is gone, every save carries a 24 h undo, a retry reuses one turn key and never writes twice, a new bill can no longer start in the past (初回 is floored at JST today), and 家賃 always files under その他 by a server rule. A reload now draws saved bill cards with their undo. Branch `feat/m5-chat-only`, report at `documents/_extract/report_20261129/report.html`.
- 2026-11-29: **P6 chat is the only control** — a saved card is corrected by typing the field and the new value (same card, same row, no second card); the last pay buttons, confirm forms, prompt chips and in-card links are gone; the undo is 元に戻す; and 支払った pays at once instead of asking. Question cards are plain text with 「チャットで答えてください。」 too. Merged to `main` through PR #8 as `e291cc9` (merge commit `80ab2c7`); report at `documents/_extract/report_20261130/report.html`.
- 2026-11-30: **Laptop synced to M5** — this machine pulled everything and switched to `feat/m5-chat-only` (dff920f, up to date with GitHub). No install was needed: `.venv` already had `pillow`, `qrcode` and `playwright`. Check run here: `test_gate` 72/72.
- 2026-11-23: Extracted and integrated the S&T Camera character as the official brand logo. Removed the Muse mascot as requested.
- 2026-11-23: Created Category Hub page (`category.html`) with 5 core feature cards (レシート撮影、支出履歴、手動登録、支出グラフ、金額設定) and preview modal.
- 2026-11-24: Transformed `category.html` into a full-screen application dashboard with sticky navigation bar, monthly budget stats, and wide responsive category cards.
- 2026-11-24: Implemented soft neumorphic UI (sage green, embossed cards, circular S&T mascot badge, live clock, widgets) across `index.html` (pre-login landing) and `login.html` (sign-in) matching user's reference image.
- 2026-11-24: Built full Money Tracking explanation homepage website (`index.html`) featuring interactive app preview mockup, core value propositions (OCR, budget, charts), 3-step guide, and category showcases in the soft neumorphic aesthetic.
- 2026-11-30: Refactored and aligned `index.html` and `style.css` positioning: corrected avatar badge overlap on phone mockup, balanced widget grid symmetry, equalized card heights, created clean 5-column category preview on desktop, and improved responsive behavior across all device widths.
- 2026-11-30: Upgraded `login.html` into a full desktop webpage matching `index.html` (sticky pill navbar, 2-column layout with info cards + neumorphic sign-in frame, footer) and fixed form validation wrapper selectors in `script.js`.

## Verification (2026-11-28, new machine, live Gemini key)
- `test_gate` 15/15 · `test_confirm` 15/15 · `test_commitments` OK · `smoke_auth` 10/10 · `smoke_chat` 9/9
- `test_extract` 6/6 on the real model — screenshot read as ¥3,200, `2026-11-25`, 東京電力エナジーパートナー; the memo image correctly refused.
- `ui_image_forms` 11/11 live. `ui_instant` 8/8 on three runs in a row after its wait was fixed.
- Journeys: `login` 2/2 · `chat` 12/12, evidence under `documents/_extract/verify/20261128T0656*-standalone`
- Still unproven: `test_extract`'s photo set is synthetic, and `ui_receipts` plus the `receipts` journey cannot run at all — they want real photos in `documents/_extract/p005/real/`, which `.gitignore` keeps off GitHub.
- P4 on 2026-11-28 (branch 8011, not 8010): `test_memory` 33/33 · `test_gate` 15/15 · `test_confirm` 15/15 · `test_commitments` OK · `smoke_auth` 10/10 · `smoke_chat` 11/11 · `check_tool_choice` 6/6 on the real model.
- M5 on 2026-11-29 (fresh server on 8012, commit 01838d8): `test_gate` 72/72 · `test_confirm` 93/93 · `test_commitments` 24/24 · `test_extract` 6/6 · `smoke_auth` 10/10 · `smoke_chat` 14/14 · `ui_instant` 8/8 live and 35/35 under a forced provider failure · `ui_image_forms` 11/11 · journey `chat` 12/12.
- P6 on 2026-11-29 (fresh server on 8012, branch `feat/p6-chat-only-control`): `test_gate` 72/72 · `test_confirm` 93/93 · `test_commitments` 25/25 · `test_correction` 12/12 · `test_receipts` OK · `test_receipt_gate` 9/9 · `test_chat_chrome` 4/4 · `smoke_auth` 10/10 · `smoke_chat` 14/14 · `test_extract` 6/6 live · `ui_image_forms` 11/11 · `ui_receipts` 10/10 plus 2 real-photo checks not run · `ui_instant` 8/8 live and 35/35 forced · journey `chat` 12/12.
- P6 merged on 2026-11-30 (integration tree, commit `e291cc9`, server 8013): `test_gate` 72/72 · `test_confirm` 93/93 · `test_commitments` 25/25 · `test_correction` 13/13 · `test_receipts` 5/5 · `test_receipt_gate` 9/9 · `test_chat_chrome` 5/5 · `test_extract` 6/6 live · `smoke_chat` 14/14 · `ui_instant` 8/8 · `ui_image_forms` 11/11 · `ui_receipts` 10/10 plus 2 real-photo checks not run. Tier-2 review passed on `e291cc9`.

## Next Steps
- PR #5 (`fix/setup-and-test-waits`), PR #6 (`feat/m5-chat-only`) and PR #7 (`feat/phone-rework`) are merged into `main`; `main` runs the phone layout on top of M5.
- P6 is merged to `main` through PR #8 (`e291cc9`, merge commit `80ab2c7`, admin merge on the owner's call). The report is rebuilt at `documents/_extract/report_20261130/report.html`.
- Known non-blocking edge: a multi-field follow-up (e.g. amount and category) that answers only one field applies that one field instead of asking again (P6-03).
- Receipt photos: real-receipt reading is still not run because the owner's 2–3 real images are not in the repo; `ui_receipts` now proves the auto-save flow with the synthetic screenshot and prints the real-photo checks as not run. Drop the photos into `documents/_extract/p005/real/` to make those runnable.
- Monthly summary surface (needs owner go-ahead on chat answer vs card).
- Handoff claim "commitment cards never show a clock time" is wrong: `_commitment_msg.html` renders `show_time` and `app/chat/routes.py` passes it. Re-check before spending a session on it.
- `docs/status-2026-11-28.md` lists everything still unbuilt: P5 hardening, the 年末年始 documents, P6 demo. (`search_history` and `save_fact` are now built, and `query_money` still ignores `keyword`/`group_by`.)
- Untested: iOS Safari at all, real touchscreen swipe, keyboard-only use end to end, AI-timeout/quota error states.
- A stray instance still listens on 8011 (old code); needs an owner decision, not a silent kill.
- Design review still open: the desktop sidebar has a dead zone between the three items and the account row; the header `h1` duplicates the active nav label on desktop.
