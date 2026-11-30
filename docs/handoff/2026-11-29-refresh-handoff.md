# Handoff — 2026-11-29 · owner's chat-only rule, then F1/F2/F3 at root cause

## Mission anchor

Goal: A Japanese graduation project — a spending tracker where the user sends an amount in chat and the AI records it, showing a card with undo instead of asking to confirm.

Master plan: `docs/base-plan.md`

Docs / links: `docs/status-2026-11-28.md` · `docs/design/visual-review-2026-11-28.md` · `docs/implementation-plan.md` · `docs/handoff/2026-11-25-m4-close.md` · `MEMORY.md` · `DECISIONS.md` · report at `documents/_extract/report_20261128/report.html`

Current milestone: **M5 — the owner's chat-only rule is implemented and F1/F2/F3 are fixed at the root.** Definition of done, all checkable:

1. A chat message containing an amount writes the record with **no confirm click**, and the transcript shows a result card with undo.
2. No commitment can be created with 初回 in the past (`docs/base-plan.md` §4 contract intact).
3. 家賃 lands in one consistent category across runs.
4. A forced provider failure keeps the typed text, shows one retry action, and cannot write the same record twice.
5. Every suite green: `test_gate`, `test_confirm`, `test_extract`, `test_commitments`, `smoke_auth`, `smoke_chat`, `ui_instant`, `ui_image_forms`, `.verify/journeys/chat.py`.
6. A fresh annotated report shows F1/F2/F3 as fixed, with pins proving each one.

Non-goals / hard constraints: no comments in code; no new libraries unless a few lines cannot do it; the AI never receives `user_id`; the amount must always be the user's own digits; undo stays 24h; never force-push; commit messages are one short everyday sentence; **do not touch another writer's uncommitted files**.

## Owner decisions to obey (2026-11-28, verbatim intent)

- "If the user sends the amount, the rest is what the AI has to do. Giving out a card is ok, but not asking to save or not again and again. My idea is to work only with chat messages."
- Reading confirmed: amount in the message → save now, card as a record, undo available. A **guessed date** (今日/昨日/先週) also saves immediately.
- A plain-text question is allowed only when a required value is genuinely missing, for example no amount at all.
- Fix the findings properly: plan first, review the plan, no fix-over-fix.
- Reports: light theme default, large type, one column, aliases and pins.

## Where things stand

- App running at `http://127.0.0.1:8010/login`, MySQL 8.4.9 local on 3306, venv at `.venv`, live Gemini key in `.env`.
- Report served at `http://127.0.0.1:18080/report.html` from `documents/_extract/report_20261128/` (gitignored). Restart with `python -m http.server 18080 --directory documents/_extract/report_20261128`.
- Skills saved this session: `~/.agents/skills/annotated-report/SKILL.md` (new), plus readability sections added to `~/.agents/skills/html-report/SKILL.md` and `~/.pi/agent/skills/visual-review/SKILL.md`.
- **Uncommitted work belonging to another session sits in this checkout**: `app/chat/store.py`, `app/chat/tools.py`, `db/schema.py`, `tests/*`. It has been left untouched. That writer must commit or stash before any build lane writes here.
- Why this refresh: the old session exhausted a per-turn lane-launch budget (`capability-library.ts:559`, `maxLanes 2`). The reset in `noteTaskShape` did not fire again, and `topologyRefusals: 3` in `lib/delegate-config.json` is parsed but never used. A fresh session restores the budget.

## Next actions

1. Read the anchor, `docs/base-plan.md`, `MEMORY.md`, recent `DECISIONS.md`; restate goal, milestone, definition of done, non-goals and first action before any other work.
2. Check `git status`. If the other writer's files are still uncommitted, stop and ask the owner — one checkout, one writer.
3. Dispatch the planner wave (owner already authorised a team): one lane on the chat turn lifecycle (confirm removal + F1 recovery + duplicate-write safety), one lane on commitments (F2 past 初回, F3 category drift).
4. Save both plans under `docs/plans/`, review them against the decisions above, and record approve/reject with reasons before any code.
5. Build only approved items, one writer per checkout, then verify by suites plus a fresh `tests/ui_report.py` capture.
6. Update `MEMORY.md` and `DECISIONS.md`, regenerate the annotated report, and open a PR — never merge to `main`.

## Teaching state (owner-facing)

- Concepts introduced: a deterministic gate versus model judgement; idempotency (why a retry can write twice); root cause versus symptom fixing; measured pin coordinates instead of eyeballed placement.
- Explainers: `docs/design/visual-review-2026-11-28.md` (how to read the report and point at things), `DECISIONS.md` entries dated 2026-11-28.
