# Summary

Outcome: completed

Conclusion:
- Remove confirmation for ordinary chat expenses and income. Save only an amount supported by the current message, resolve the date, and return the saved card with Undo.
- Give each send a stable key. A provider failure keeps the text and offers one Retry; replaying a completed send returns its existing result without another write.
- Preserve commitment confirmations, receipt review, `source_kind='chat'`, and the 24-hour undo window. No schema migration is needed.

Key evidence:
- `docs/base-plan.md` §§2 and 4 define the amount check, date tokens, source trace, and undo. The 2026-11-29 handoff supersedes §2’s confirmation requirement for inferred dates.
- `app/chat/service.py` can turn an unverified amount into a proposal that `confirm()` then saves. Removing the card alone would leave that write path open. The requested `app/chat/store.py` does not exist in this checkout.
- `app/chat/routes.py` selects replies by “rows after the previous maximum ID,” and `chat.html` clears the draft before the provider answers. Neither can reliably identify the result of a retry. Skill used: **writing-plans**, selected after searching “chat turn lifecycle retry autosave planning.”

Risk or blocker:
- The handoff reports another writer’s uncommitted work. This planning pass did not verify the working-tree status or run tests. No files were edited or committed.
- No unresolved product decision. The parent must verify checkout ownership before authorizing implementation.

Next action: Verify checkout ownership with `git status --short --branch`, then approve or reject the plan before any build edits.

# Details

## Scope and decisions

**Goal:** A direct expense or income message with a supported literal amount saves in the same turn, including when the date is omitted or inferred. Show the recorded amount and date with one Undo action, not a Save button.

**Constraints:** No new libraries or code comments. Never pass `user_id`, turn keys, or internal row IDs for this lifecycle to the AI. Never take a record amount from history, saved facts, or a model guess. A recording question is allowed only when a required value is genuinely missing. A model or validation failure is not evidence that the user omitted something.

**Non-goals:** F2/F3, commitment scheduling and payment rules, receipt review, provider transport changes, and text-based deduplication. Two deliberately new sends with identical text can describe two real purchases. A retry is the **same send key**, not the same text.

**Evidence read:** `AGENTS.md`; `docs/base-plan.md` §§2 and 4; `docs/handoff/2026-11-29-refresh-handoff.md`; F1 in `docs/design/visual-review-2026-11-28.md`; `MEMORY.md`; `DECISIONS.md` 2026-11-28 entries. Code and test evidence is named in the tasks below.

## Current-state delta

| Area | State | Change |
|---|---|---|
| Amount and date | `tools.money_tokens()` already normalizes NFKC and excludes date fragments and common non-money numbers. `needs_confirmation()` checks token presence, not date agreement, and routes bad amounts into a confirmable proposal. | Make amount evidence a hard write gate. Resolve supported date tokens on the server. Remove ordinary transaction proposals, including the old direct confirm write path. |
| Retry and response | `handle_turn()` stores the user row, then a generic error on `AIError`. A fresh submission gets a new row. `/chat/send` can pick up another same-user turn’s rows. | One durable user-row anchor per send. Lock only while claiming or finishing it; save the record and its reply together; render exact row IDs. |
| Undo and trace | `save_in_cursor()` already records `source_kind='chat'`. `undo_transaction()` checks owner and the database’s 24-hour window; `mark_undone_in_cursor()` updates the saved card. | Reuse these paths. Replay an undone turn as undone; never write a replacement. |
| Tests and generated UI | Smoke and journey tests expect inferred-date confirmation. `tools/make_chat_assets.py` can regenerate the active templates. | Replace obsolete assertions, keep generator and templates in sync, and prove F1 with controlled failure rather than waiting for a live outage. |

## Ordered implementation tasks

### M5-C1 — Make transaction evidence a hard gate

**Objective and ownership:** One writer owns `app/chat/tools.py` (`money_tokens`, `parse_amount`, existing date-token regexes, new `record_amount_error(amount, user_text)` and `resolve_record_date(user_text, proposed_date, turn_day)`) and `tests/test_gate.py` (`CASES` and the date cases). No persistence, transport, or commitment changes in this task. Depends only on baseline checkout approval.

1. Write failing gate tests first. Cover full-width and correctly grouped amounts; an unmarked amount such as `ランチ 850`; rejection of a substring of `1850`, a date component, `10%`, `3個`, a negative or fractional value, and malformed comma grouping. Cover missing evidence separately from a wrong tool amount when the text has a valid candidate.
2. Reuse the NFKC money-token check. Prefer explicitly marked yen tokens when present, otherwise allow eligible unmarked tokens. Require a whole matching token, not a substring. Keep the positive whole-yen limit; do not coerce a float or boolean to an integer. `record_amount_error()` returns `None`, `amount_missing`, or `amount_not_in_message`.
3. Resolve dates against the original turn’s JST calendar day. Recognize the existing explicit forms: `今日`/`きょう`, `昨日`/`きのう`, `おととい`, `YYYY-MM-DD`, `M月D日`, `M/D`. An explicit token controls the saved date; a contradictory tool date cannot override it. For yearless month/day use the most recent valid occurrence on or before the turn day. Refuse impossible or conflicting explicit dates rather than silently defaulting. For `先週`, accept a valid tool date only in the previous Monday–Sunday; for bare `先週` with no tool date, use seven days earlier. With no explicit token, a valid nonfuture model inference is allowed; with no date supplied or inferred, default to the turn day. Keep the existing nonfuture and plausible-year checks; a future-only cue such as `来月` must not be silently posted as today. No general-purpose date parser.
4. Keep `needs_confirmation()` temporarily for existing callers; C2 removes it. Leave bill/installment validators untouched.

**Validation:** `.\.venv\Scripts\python.exe tests\test_gate.py` — new assertions fail before the change; afterward every check prints `PASS` and the script exits `0`. Use fixed JST dates including the year boundary in unit tests.

**Acceptance, rollback, handoff:** Produce pure evidence helpers and deterministic fixtures. Reviewer checks whole-token matching and explicit-date agreement; tester hands the fixtures to C2 for save/no-save assertions. Revert this task alone before C2, or with C2 once wired. Residual risk: colloquial numbers remain ambiguous; do not broaden the grammar to make such inputs pass.

### M5-C2 — Atomically finish and replay a keyed turn

**Objective and ownership:** One backend writer, after C1 review. Owns `app/chat/service.py` (`SYSTEM`, `system_prompt`, `load_history`, `store`, `thread`, `handle_turn`, `confirm`, reply preparation for `propose_creation`, `propose_payment`, `answer_commitments`, and new `claim_turn`, `finish_turn`, `recoverable_draft`); `app/chat/tools.py` (`execute`, removal of `needs_confirmation`); `app/chat/routes.py` (`chat_page`, `chat_send_json`, `chat_send`, `PENDING_TYPES`); `tests/test_confirm.py` and the obsolete `needs_confirmation` assertions in `tests/test_memory.py`. `save_in_cursor` and undo behavior are reused. No DDL or new storage module.

1. Write failing DB/service and authenticated route tests first. Mock `ai.generate`, not MySQL. Assert immediate saves for explicit dates, no date, yesterday, and last week; zero writes for a made-up amount or unusable date; one short question for a missing amount; and one bounded repair when the model gets a supplied value wrong. Exercise both expense and income. Assert a forged legacy transaction confirm cannot write, including with form overrides.
2. Add `handle_turn(user_id, text, turn_key=None)`. Accept an optional validated 32-character lowercase hex key; use a fresh server-generated key for callers that omit it. Preserve the original body for retries; reject blank input before claiming. In a short committed transaction, `claim_turn` locks the authenticated `users` row, finds an existing **user-role** `chat_message` for that owner and key, or inserts one. Store metadata in `payload`: `type: "turn"`, `key`, `state: "open" | "failed" | "done"`, and `reply_id` when done. An existing key with different text returns a conflict, not a new turn. All lookups are owner-scoped and parameterized. No DDL and no backfill.
3. Release locks before calling the provider. Rebuild history from rows older than the anchor, exclude failed/open turn anchors from preceding history, then append the anchor’s original text once. Use its creation day for date resolution and the transaction prompt. Tell the model to use a record tool for direct spending/income statements, use only current-message literal amounts, infer dates and categories without asking, and distinguish statements from queries, facts, and commitments. Use existing `ai.reserve_quota()` for actual model calls; replay of `done` does not call or charge the model.
4. On a recording tool call, check literal amount evidence and the resolved date before preparing any effect. If valid evidence exists but the tool output is wrong, request a corrected tool call at most once under the same turn; use the same bounded repair for a tool-less response to a clear recording request, without turning a read/fact request into a record. If the amount is genuinely absent, ask only for the amount. If repair fails validation, return a short non-question explaining that no record was saved. Keep SQL queries, memory, and commitments on their existing dispatch paths.
5. In `finish_turn`, lock the exact owned anchor `FOR UPDATE` and re-read state. If already `done`, return its current reply, including `undone` if applicable. For an `AIError`, mark the anchor `failed` without appending a second user or assistant row. For a successful or terminal outcome, insert the assistant reply and mark the anchor `done` in one transaction. On the direct write branch, call `save_in_cursor()` in **that same transaction**, then insert `{"type":"saved","txn":…}`. Remove the separate transaction insert in `tools.execute()`. Let `store()` accept the active cursor for this path; run the existing `save_fact` upsert with that cursor too. Prepare read replies and commitment proposals before finishing, and keep the existing helper results for their direct callers. No provider call while holding a database lock. Concurrent unsettled attempts may both call the provider, but only the first terminal result can commit. A late provider failure cannot replace a committed result. If quota blocks another attempt on a previously failed turn, retain the draft and failed state.
6. Keep session auth and CSRF on both send routes. `/chat/send` accepts `turn_key`, drops `MAX(message_id)` polling, and returns `ok`, `type`, `error` when applicable, `retryable`, `user_message_id`, `reply_message_id`, and `html` rendered only from those owned rows. Use `409` for key/text conflict. Provider failure is a structured retryable response with no raw provider details. Keep `POST /chat` as the redirecting form path. On GET, supply a fresh form key and recover the most recent user turn only if it is failed; do not resurrect older failures after a newer send. For the native form, prefer the recovered key when the submitted text matches that owned turn, otherwise use the fresh form key. `/chat/confirm/{message_id}` still handles both commitment types; a legacy ordinary `proposal` is a no-op. Remove that legacy type from cancelable pending types as well.

**Validation** against local MySQL, with dedicated test users and cleanup:

```powershell
.\.venv\Scripts\python.exe tests\test_gate.py
.\.venv\Scripts\python.exe tests\test_confirm.py
.\.venv\Scripts\python.exe tests\test_memory.py
.\.venv\Scripts\python.exe tests\test_commitments.py
```

Expect all checks green (`SCORE N/N` or unittest `OK`). In `test_confirm.py`, prove provider failure → same key → saved → repeated replay returns the same transaction and reply IDs; concurrent same-key attempts write one total row; a late failure cannot clobber success; and a forced exception after the ledger insert but before reply completion rolls back both. Assert one user row and one final reply for the key, `source_kind='chat'`, same-text/different-key independent writes, conflict on same-key/different-text, owner isolation and CSRF, and no user/turn metadata in provider inputs. Keep fresh/expired/foreign/repeated undo checks and prove replay after undo does not create another row.

**Acceptance, rollback, handoff:** Produce the tested service and HTTP contract above. Backend reviewer checks transaction boundaries, ownership on every lookup, the only direct-save entry point, and both commitment confirms. Hand the exact response fields and recovery context to C3. Old message rows are readable with no migration; leave historical saved and undone cards intact. Residual risks: JSON-key lookup scans one user’s thread and simultaneous retries may consume more than one provider call. Neither permits duplicate ledger writes.

### M5-C3 — Wire one Retry action and verify the full chat flow

**Objective and ownership:** One UI/test writer after C2 contract review. Owns `app/chat/templates/chat.html` (composer and script), `app/chat/templates/_msg.html` (message roots and legacy branch), `app/commitments/templates/_commitment_msg.html` (message identity only), and `tools/make_chat_assets.py` (`MSG`, `CHAT`; do not overwrite unrelated CSS). Also owns `tests/ui_instant.py`, `tests/smoke_chat.py`, `tests/ui_capture.py`, `.verify/journeys/chat.py`, `.verify/features/chat.md`, and `docs/base-plan.md` §2 only. No changes to commitment content, receipt flow, or the historical visual review.

1. Add failing browser cases before wiring the UI. Add `tests/ui_instant.py --forced-provider`, using an isolated local test server and a test-only `ai.generate` patch that fails twice for the F1 fixture, then succeeds. No production fault switch. Control response timing in this test rather than sampling the thinking indicator after a fixed sleep. Use a separate browser case that lets the real send commit, then discards its HTTP response before retry.
2. Keep the optimistic user bubble and thinking indicator. Capture the draft and one key before clearing the composer; rotate the key only for a deliberately new send. On provider or ambiguous transport failure, restore the original text, show one status message, and relabel the existing submit action `再試行`; do not add a second retry button or auto-submit. An unchanged retry reuses the key and existing bubble. Editing or choosing a chip starts a new send. Prevent another submit while one is in flight. On success, clear retry state and replace or append only the canonical nodes by `data-message-id`, so returned HTML cannot duplicate a bubble or card. On reload, a recoverable draft gets the same text and one Retry action. Preserve Enter/IME behavior and the native form fallback. Render historical pending transaction proposals as unsaved text with no action; preserve saved/undone and commitment controls.
3. Update generator and active templates together. Replace the inferred-date confirm assertions in smoke, capture, and journey tests with one saved row, saved date/card and Undo, and no ordinary confirm action. In `smoke_chat.py`, use a totals range covering today and last week so the test does not fail at a month boundary. In §2 and `.verify/features/chat.md`, document literal amount evidence, inferred-date auto-save, and same-key retry. Leave the 2026-11-28 report as historical evidence.

**Focused validation:**

```powershell
.\.venv\Scripts\python.exe tests\ui_instant.py --forced-provider
git diff --check
```

Expect exit `0`: draft restored after each forced failure, one `再試行` action, no record before recovery, one total row and one saved card after recovery, and the same one row/card after replay of a lost response. Verify reload of a failed draft, one user bubble, Undo changing the saved card, and immediate UI feedback. Capture `f1-failed.png` and `f1-recovered.png` in the existing `documents\_extract\ui_instant\` evidence directory. Check generation in a scratch copy if running `tools\make_chat_assets.py`; generated templates must match the tracked templates without clobbering unrelated assets.

**Integrated validation:** Start a fresh process from the approved checkout, with local MySQL and the real provider configured in `.env`; use a free port rather than the existing 8010 process.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8012
```

In a second PowerShell:

```powershell
.\.venv\Scripts\python.exe tests\smoke_auth.py http://127.0.0.1:8012
.\.venv\Scripts\python.exe tests\smoke_chat.py http://127.0.0.1:8012
.\.venv\Scripts\python.exe tests\ui_instant.py http://127.0.0.1:8012
$env:VERIFY_BASE_URL = 'http://127.0.0.1:8012'
.\.venv\Scripts\python.exe .verify\journeys\chat.py
.\.venv\Scripts\python.exe tools\make_test_images.py
.\.venv\Scripts\python.exe tests\test_extract.py
.\.venv\Scripts\python.exe tests\ui_image_forms.py http://127.0.0.1:8012
.\.venv\Scripts\python.exe tests\ui_capture.py http://127.0.0.1:8012
```

Expect each suite to exit `0`, with all scored checks passing. Keep forced-failure evidence separate from live-provider results; neither substitutes for the other. The full M5 annotated report is a parent integration artifact after F2/F3, not a reason to change their code in this task.

**Acceptance, rollback, handoff:** Produce the synchronized UI, updated checks, and failure/recovery captures. Tester hands off screenshots and DB-backed replay results; reviewer verifies one retry action, no hidden second submit, no transaction confirm controls, and unchanged receipt/commitment behavior. Roll back UI and endpoint contracts together. Residual risk: an unsent draft or an unacknowledged request can be lost on tab close; actual provider failures are recoverable from the stored turn, and retry after an ambiguous response is safe while the client still has the key.

## Ownership and dependencies

- **Before build:** Parent runs `git status --short --branch`, verifies who owns the checkout, and approves the amount/date and retry contracts before assigning edits. The handoff is not proof of current Git status.
- **Integration order:** C1 → C2 → C3. C1 and C2 both touch `tools.py`; no parallel writers there. A separate commitments lane must not edit `tools.py`, `service.py`, shared tests, or the commitment partial concurrently with the owner of those files. Read-only review and preparation of isolated fixtures may proceed in parallel.
- **Review barriers:** After C1, parent approves only if the gate fixtures pass. After C2, parent approves only if replay, rollback-on-exception, ownership, and undo tests pass. After C3, parent accepts or rejects the integrated change using forced F1 evidence plus live regressions. Do not release intermediate steps. After acceptance, record the result in `MEMORY.md` and append to `DECISIONS.md` under the repository’s normal handoff rules.
- **Complexity:** C1 medium; C2 high because it guards money writes under concurrency; C3 medium-high. Recommend at least medium reasoning for C1/C3 and high for C2 and its transaction review. Parent selects the model and reasoning level.

## Validation and rollback

No migration or destructive cleanup. Keep existing ledger records and transcript rows on rollback. Drain in-flight sends and roll back the client/API together; keep the guard rejecting legacy ordinary transaction proposals, or disable that write path until it can be fixed. A full rollback that reactivates unverified legacy proposals is not safe. Do not delete saved rows to “undo” a deploy; the user’s 24-hour Undo remains the intended record-level action.

## Risks, assumptions, and gaps

- The AI still classifies whether a message is a record, a question, or something else. Test bare and labeled amounts as well as read questions containing numbers. A bad classification must not cause a guessed write.
- Tests were inspected, not executed in this plan-only pass. The parent must verify the local MySQL, browser, live provider, and checkout state before relying on the validation commands.