# Integration fix lane — typed payment must actually pay

Sole writer in `C:/Users/user/pi-worktrees/snapandtrack/integration-p6` (set worktree false; this checkout is yours). Read `C:/Users/user/.pi/agent/instructions/worktree-waves.md` before editing. No comments. Commit on `integration/p6`.

Two regressions found by the final review:
1. `mark_paid` still goes through `payment_message()` and returns a pending proposal, but the confirm button was removed from `_commitment_msg.html`, so a user cannot pay from chat at all.
2. `tests/test_commitments.py` asserts the exact tool list and is red because `correct_expense` was added.

## Fix

- `app/chat/service.py`:
  - In `prepare_turn`, `mark_paid` resolves the schedule with `payment_message` (snapshot values), then returns an immediate outcome `{"kind": "payment", "commitment_id": ..., "expected_due_date": ..., "expected_last_txn_id": ...}`. No proposal payload for new payments.
  - In `finish_turn`, add `elif outcome["kind"] == "payment":` that calls `commitment_store.mark_paid(cur, user_id, id, date.fromisoformat(expected_due_date), expected_last_txn_id, "chat")` inside the turn cursor. On `CommitmentError`, write the mapped short error body and no ledger row. On success, set `txn_id`, body `支払いを記録しました: ...`, reply `{"type": "saved", "txn": saved}` so the existing undo form restores the schedule.
  - Keep `propose_payment`, `confirm_payment` and the legacy routes unchanged for old pending rows and tests.
- `tests/test_commitments.py`:
  - Add `correct_expense` to the exact tool list.
  - Replace `test_payment_proposal_writes_nothing_until_confirmed` with: (a) the legacy `propose_payment` payload still renders plain text with no form/button (keep that half), and (b) a typed `mark_paid` turn through `prepare_turn` + `finish_turn` writes exactly one payment, one saved card, advances the schedule, and undo restores it.
  - Drive the turn with a fake model result `{"calls": [{"name": "mark_paid", "args": {"commitment_id": id}}], "text": ""}` using the existing anchor helper pattern in the test file.

## Verify

Run `tests/test_commitments.py`, `tests/test_confirm.py`, `tests/test_correction.py`, `tests/test_gate.py`. All green; report exact numbers. The payment test must fail before the fix.

## Return

Three short lines: what changed, test numbers, commit sha.
