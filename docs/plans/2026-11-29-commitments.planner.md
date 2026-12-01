# Summary
Outcome: completed

Conclusion:
- **F2:** Compute the first due date from the later of the requested start and JST today. Enforce this at creation, not just in the card. Never save a date different from the one a user confirmed.
- **F3:** Map recognized rent commitments to `other` / その他 on the server. This is the smallest and safest deployment; a dedicated housing category is better for reporting but is not required to fix the drift.
- **Creation UX:** Recommend auto-save with a result card and 24-hour undo for a clearly requested bill or installment. **The owner must approve extending the lifecycle lane to commitments.** Until then, keep the commitment confirm card and proceed with F2/F3.

Key evidence:
- `docs/base-plan.md` §§4–5 specify JST, due dates derived from `due_day`, the installment remainder, and the future start limit. The visual review records a November 25 first payment on November 28 and rent filed as two different categories.
- `app/chat/service.py:140,226,350` and `app/commitments/store.py:139` separate the preview from the insert. Neither currently floors the schedule at JST today. Payment undo reconstructs the schedule from the stored start date.
- `db/schema.py:143` seeds nine categories without housing. A scheduled payment copies the commitment’s category. The saved commitment card has no creation undo; `/undo/{txn_id}` undoes ledger transactions, not schedules.

Risk or blocker:
- Auto-save is gated on owner approval and the lifecycle lane’s duplicate-write protection. The current creation branch also bypasses the ordinary amount check.
- The handoff records another writer’s uncommitted work. Check ownership and `git status --short --branch` before any implementation; do not touch or stash another writer’s changes.

Next action: Approve the F2/F3 baseline and record the owner’s separate decision on commitment auto-save before changing the lifecycle scope.

# Details

## Scope and decisions

Skill used: **`writing-plans`**, selected after searching the libraries for “commitment due dates rent categorization.” This is a read-only plan; no files were edited, no commits were made, and no tests were run. Runtime output destination: `C:\Users\user\.pi\agent\sessions\--C--users-user-desktop-snapandtrack--\subagent-artifacts\outputs\e62fcee6-e890-445a-a31b-178ba6d68d5e\docs\plans\2026-11-29-commitments.planner.md`.

**Baseline:** Fix new bills and installments, their chat cards, and the rent category inherited by linked payments. Do not rewrite existing schedules or transactions, change ordinary expenses or income, or change `mark_paid` behavior. No code comments or new libraries. The model never receives `user_id`. Calculate dates from the original `due_day`, never by incrementing the previous date’s day. Preserve the installment remainder and 24-hour payment undo.

**Why ask the owner about auto-save?** The [November 29 handoff](../../handoff/2026-11-29-refresh-handoff.md) records “amount in the message → save now” and says not to ask to save repeatedly. That favors auto-save when the message clearly asks to create a schedule. But creating a schedule sets up future obligations, not a ledger expense, and the parallel lifecycle plan explicitly keeps its confirm card. The inspected November 28 decision entries and base-plan tool table do not settle that scope. Approve auto-save for **creation only**, or retain the confirm card as a deliberate exception. Do not infer approval or extend the decision to `mark_paid`.

**Does the owner need to decide F3?** **No** for the existing-category fix. Use `other` / その他, as suggested in the F3 review, but enforce it in code rather than relying on the prompt. It keeps the existing seed, receipt choices, and deployment order. Rent will share a bucket with unrelated spending. A dedicated `housing` / 住居費 category would make future totals clearer, but **requires owner approval** because it changes the shared category list. That alternative needs a `db/schema.py:SEED_CATEGORIES` row, matching app allowlists/tool enums and prompt, and seed, receipt-choice, and payment tests. `TABLES["categories"]` already supports the row; **no DDL change is needed**. Run `.\.venv\Scripts\python.exe db/install.py` twice on the target test DB before enabling the new code; expect eight tables, `expense=7, income=3`, and exactly one `housing` row both times. Keep the same deterministic rent rule. On rollback, never delete a category referenced by commitments or transactions.

## Current-state delta

| State | Evidence and change |
|---|---|
| Existing | `app/commitments/store.py:28–48,222–end`: due-day clamping, monthly advancement, final-installment remainder, and payment undo. Preserve them. |
| Partial | `app/chat/tools.py:318–342,402–437`: both creation tools validate the date format and +12-month limit and check the expense code. They do not stop the resulting first due date from being in the past or choose a fixed rent category. |
| Missing | A shared creation-time date rule and a deterministic rent mapping. Creation undo is also missing, but is outside the baseline. |
| Conflicting | The owner’s broad chat-only rule and the lifecycle lane’s narrower scope differ on schedule creation; that is a product decision, not a technical blocker for F2/F3. |
| Unknown | Current checkout ownership and which revision the process on port 8010 is serving. The handoff and `MEMORY.md` warn against assuming either. |

Additional evidence: `AGENTS.md`; `docs/design/visual-review-2026-11-28.md:37–39`; `docs/handoff/2026-11-29-refresh-handoff.md:11–44`; `MEMORY.md`; `DECISIONS.md:103–end`; `app/chat/routes.py`; `app/chat/templates/_msg.html`; `app/commitments/templates/_commitment_msg.html` and `commitments.html`; `tests/test_commitments.py`.

## Ordered implementation tasks

### CMT-01 — F2: Make an overdue first payment impossible at creation

**Owns:** `app/commitments/store.py:new_schedule_dates` (new), `create_commitment`; `app/chat/service.py:propose_creation`, `confirm_creation`; `tests/test_commitments.py:CommitmentTests`, `ChatCommitmentFlowTests`. One commitments writer after the checkout barrier. No schema, template, payment, or tool-interface changes.

- [ ] Add `CommitmentTests.test_store_floors_new_first_due_in_jst` and `ChatCommitmentFlowTests.test_creation_rejects_stale_first_due`. Freeze clocks with `unittest.mock.patch`. On JST `2026-11-28`, a raw start of November 1 and `due_day=25` must produce December 25 for both bills and installments; `due_day=28` must allow today and `due_day=30` must stay in November. A future start must still be honored. Add a proposal on November 25 due that day, then confirm on November 26: zero commitments and a stale message. Confirming again must still write nothing. Keep +12-month validation covered. Freeze **creation time** in existing historical payment fixtures so they create their schedules on their intended dates and still test later payment/undo independently.
- [ ] Run the focused command below before implementing. Expect a failure for the old November 25 calculation and for the old confirmation allowing the stale insert.
- [ ] Add pure `new_schedule_dates(start_date, due_day, as_of)` returning `(effective_start, first_due)`: floor the start at `as_of`, then call the existing `first_due_date` on that start. `propose_creation` uses this helper with one JST snapshot; it preserves the original `raw_args` for revalidation. `create_commitment(cur, user_id, spec, *, expected_first_due=None)` takes a fresh JST snapshot and uses the same helper **before INSERT**, including for direct callers with no expected date. Persist the effective start as well as `next_due_date`, so `due_for_count` restores the same first payment after undo. Leave `commitment_start`’s parsing and future cap unchanged.
- [ ] In `confirm_creation`, pass the server-stored preview’s ISO first due date as `expected_first_due`, not a form value. If missing or malformed, invalidate the proposal. If recomputation differs, reject before INSERT and replace the pending card with a message such as `初回の日付が変わりました。支払い予定をもう一度送ってください。` Use the existing message lock and update path. A same-date confirm still writes one active commitment and no expense. Legacy pending cards use the same check; completed cards and old rows are not rewritten.

**Validation — PowerShell, repository root, seeded test MySQL:**
```powershell
.\.venv\Scripts\python.exe tests/test_commitments.py CommitmentTests.test_store_floors_new_first_due_in_jst ChatCommitmentFlowTests.test_creation_rejects_stale_first_due
.\.venv\Scripts\python.exe tests/test_commitments.py
```
Expect exit 0 and `OK` after the fix, including January 31 → February 28 → March 31, exact ¥100,000 over six payments, and payment undo. **Reviewer handoff:** check that applying the floor only to `next_due_date` would break undo and that the guard runs before INSERT. **Artifact:** tested creation invariant and stale-proposal handling. **Rollback:** revert this task without a data migration. Existing effective starts remain valid. **Residual risk:** an already-open legacy card can display an old date until clicked, but cannot create a past-due schedule; new cards use the corrected preview.

### CMT-02 — F3: Make rent category selection deterministic

**Owns:** `app/chat/tools.py:commitment_category`, `validate_commitment_tool`; `app/chat/service.py:SYSTEM`, `confirm_creation`; `tests/test_commitments.py:CommitmentTests`, `ChatCommitmentFlowTests`. Same writer after CMT-01. `db/schema.py`, receipt code, and `mark_paid` are read-only for this task.

- [ ] Add `CommitmentTests.test_rent_category_is_deterministic`: bills and installments titled `家賃` or `マンション賃料` must resolve to `other` whether the model proposes `daily`, `utility`, or `other`. Check `電気代` still resolves to `utility`, `家賃保証料` is not treated as rent, and unknown or income codes still fail. Change the existing strict-validation success fixture to a non-rent title so its `utility` assertion tests the intended behavior.
- [ ] Add `ChatCommitmentFlowTests.test_rent_category_survives_confirmation_and_payment`: check the proposed and saved cards, the stored category ID, and the linked payment category. Also check that a pre-fix pending rent card showing 日用品 cannot silently save as その他: invalidate it and ask the user to resend.
- [ ] Run the focused command below before implementing. Expect the `daily` and `utility` rent cases to retain the model’s choice and fail.
- [ ] Pass the validated title to `commitment_category(code, title)` for both creation tools. Retain the allowed-code check, then choose `other` before the category lookup for rent. Match `家賃` or `賃料` in the NFKC-normalized title, excluding guarantee fees and subsidies (`家賃保証`, `家賃補助`, `賃料保証`, `賃料補助`); also accept the exact case-folded English title `rent`. Do not rename the saved title. In `SYSTEM`, tell the model to preserve `家賃` or `賃料` in rent schedule titles and use `other`. The server, not that instruction, decides the category. On confirm, verify the shown category against the resolved category before inserting; use CMT-01’s invalidation path if it changed.

```powershell
.\.venv\Scripts\python.exe tests/test_commitments.py CommitmentTests.test_rent_category_is_deterministic ChatCommitmentFlowTests.test_rent_category_survives_confirmation_and_payment
.\.venv\Scripts\python.exe tests/test_commitments.py
```
Expect exit 0 and `OK`. **Reviewer handoff:** verify the displayed label, stored ID, and payment category agree, and the seed still has nine rows. **Artifact:** tested mapping and legacy card protection. **Rollback:** revert this task without changing seed or stored rows; already-filed rent in その他 stays valid. **Residual risk:** the narrow rule cannot recognize an opaque model-generated title that drops all rent wording. Include repeated live runs of the original message to check title preservation; do not widen the rule to one-off expenses or unrelated housing charges.

### CMT-03 — Conditional: Auto-save commitment creation with undo

**Do not build this task without owner approval.** It follows CMT-01/02 **and** the lifecycle lane’s integrated, tested same-turn replay contract. Minimum extra change: route creation through that existing write boundary, reuse the commitment result card, and add schedule-specific undo. Do not introduce a second retry mechanism or reuse the transaction undo endpoint.

**Ownership:** After lifecycle handoff, one integration writer owns `app/chat/service.py:handle_turn`’s creation branch, `SYSTEM`, result assembly currently in `confirm_creation`, and new `undo_creation`; `app/commitments/store.py:undo_creation` (new); `app/chat/routes.py:chat_undo_creation` (new); `app/commitments/templates/_commitment_msg.html`’s saved branch; new `ChatCommitmentFlowTests` coverage in `tests/test_commitments.py`. The lifecycle lane owns its turn-key storage and replay implementation; use its reviewed interface rather than inventing one in this plan.

- [ ] Add `test_auto_creation_replays_once_and_checks_amount`, `test_auto_creation_undo_is_scoped_and_expires`, and `test_auto_creation_undo_refuses_paid_schedule`. For a valid current-turn creation, expect one active schedule, no ledger row, one result card, and no confirm form, even under parallel replay. Reject absent, mismatched, or ambiguous amounts without writing: check the bill’s amount or the installment’s **total**, not a monthly quotient. Do not infer creation intent from the presence of an amount alone. Ask a plain-text question only if a necessary schedule value is genuinely missing.
- [ ] Reuse the lifecycle lane’s authenticated, atomic turn boundary to create the schedule and store the result together. Reuse the existing `commitment` payload and add an undo affordance only to newly auto-saved results. Keep old pending confirm handlers compatible; do not auto-process legacy proposals.
- [ ] Add CSRF-protected `POST /chat/commitments/undo/{message_id}`. Lock the session user’s auto-created result message, then the corresponding owner-scoped commitment. Within 24 hours, cancel an active, unpaid schedule with no live linked payment and mark its card undone in the same transaction. Refuse foreign, expired, paid, or stale requests without changing rows; repeated undo and send replay must not recreate the schedule. Keep `mark_paid` and payment undo unchanged.

```powershell
.\.venv\Scripts\python.exe tests/test_commitments.py ChatCommitmentFlowTests.test_auto_creation_replays_once_and_checks_amount ChatCommitmentFlowTests.test_auto_creation_undo_is_scoped_and_expires ChatCommitmentFlowTests.test_auto_creation_undo_refuses_paid_schedule
.\.venv\Scripts\python.exe tests/test_commitments.py
```
Expect the new tests to fail before the extension and pass afterward, with existing legacy and payment tests still green. **Reviewer handoff:** inspect the retry/commit boundary, owner scoping, and payment-versus-undo locking. **Artifact:** one-click-free creation and a distinct undo for it. **Rollback:** stop auto-creating new schedules first, but keep the undo route and rendering for already-issued cards through their 24-hour window. Do not delete existing records. **Residual risk:** the lifecycle interface and scheduling defaults for genuinely incomplete requests must be confirmed before implementation.

## Ownership and dependencies

| Barrier | Parallel work and parent decision |
|---|---|
| **B0 — approval and ownership** | Read-only review may run in parallel. Parent checks `git status --short --branch`, identifies the current writer, and clears ownership before assigning writes. Approve the existing-category baseline; record the owner’s UX decision separately. |
| **B1 — root fix review** | CMT-01 → CMT-02 with one writer. Lifecycle work may run only in a separate checkout, if authorized. Both lanes touch `app/chat/service.py` and potentially `tools.py`; no simultaneous writes to the same checkout. Parent accepts the focused tests before integration. |
| **B2 — integration** | Land roots first. Integrate lifecycle behavior onto them and preserve the F2 write boundary, F3 mapping, and legacy handlers. Only after owner approval and an idempotent lifecycle green run may the integration writer start CMT-03. Parent explicitly drops CMT-03 from this release if either gate is unmet. |
| **B3 — release evidence** | Review the merged diff and run the suites and capture below on the integrated app. The parent owns report-script changes and any post-build `MEMORY.md` / `DECISIONS.md` updates; this plan makes none. |

Complexity: CMT-01 and CMT-02 **medium**; medium reasoning is sufficient. CMT-03 **high**; recommend high reasoning for transaction, retry, and undo review. Parent selects models and reasoning levels.

## Validation and rollback

At B3, start the integrated revision on port 8010 against a test DB. Use the configured live provider for model-backed suites; stub mode is useful for deterministic failure tests but does not prove live classification. Then run:

```powershell
.\.venv\Scripts\python.exe tests/test_gate.py
.\.venv\Scripts\python.exe tests/test_confirm.py
.\.venv\Scripts\python.exe tools/make_test_images.py
.\.venv\Scripts\python.exe tests/test_extract.py
.\.venv\Scripts\python.exe tests/test_commitments.py
.\.venv\Scripts\python.exe tests/smoke_auth.py
.\.venv\Scripts\python.exe tests/smoke_chat.py
.\.venv\Scripts\python.exe tests/ui_instant.py
.\.venv\Scripts\python.exe tests/ui_image_forms.py
.\.venv\Scripts\python.exe .verify/journeys/chat.py
.\.venv\Scripts\python.exe tests/ui_report.py
.\.venv\Scripts\python.exe tools/make_report.py
```

Expected: zero failed checks, after the lifecycle lane updates old ordinary-expense confirm expectations. The report owner must adapt `tests/ui_report.py:CHAT_MARKS,seed` and `tools/make_report.py:SHOTS,PINS,FINDINGS` to the approved flow; the current scripts target the old proposal and describe the findings as open. Capture `毎月25日 家賃 80000円` in three independent threads and pin **初回** and **その他** on the saved commitment. Confirm only if the baseline UX is retained. Verify the persisted first date is not before captured JST today, every rent run resolves to the same category, and creating the schedule adds no expense. Include the frozen-date test result because a live capture before the 25th does not reproduce F2. Expected artifacts: updated screenshots, `annotations.json`, `report.html`, and check output. Do not mark F1 fixed based on these commitment captures.

## Risks, assumptions, and gaps

- Keeping confirmation is the compatibility default, not a determination that the owner’s chat-only rule excludes commitments. Also, the existing confirm flow does not prove current-turn amount grounding; that is a known gap, not a capability delivered by F2/F3.
- Historical overdue commitments and past rent classifications are deliberately unchanged. Any catch-up or reclassification would need a separate policy and data plan.
- The report runner hardcodes port 8010; verify the running revision before using its output as evidence. No validation outcome is claimed for this planning run.