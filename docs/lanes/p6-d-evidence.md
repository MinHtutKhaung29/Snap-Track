# Lane D — prove the new rules with tests and a fresh report

Sole writer in the main checkout after A, B and C are merged. No code changes under `app/` except the tiny presentation sweep named below. No comments.

Owner rule: cards are records; only 元に戻す remains; every choice is typed in chat. The evidence must show that, not just assert it.

## Rewrite the old form tests

- `tests/ui_image_forms.py` (was 11/11): the upload now returns to `/chat`. Assert a paid fixture becomes one saved card showing ¥3,200, with only an undo action; reload keeps exactly one `photo` row linked to its receipt; the unpaid fixture adds no ledger row and gets exactly one chat line; `/receipts?manual=1` has no editor; logout/session-token regression stays. Wait for the new card, not for `**/chat` alone.
- `tests/ui_receipts.py` and `.verify/journeys/receipts.py`: no queue, no click-to-save, no discard. Assert automatic linking, Japanese date, long payee wrapping, a chat correction of amount/shop/category that changes the same card, and undo that soft-deletes without re-queuing. Use generated synthetic fixtures; if the private real photos are absent, record a real-photo run as not run.
- `tests/ui_instant.py`: fix any selector that assumed the old receipt or confirm cards; keep 8/8.
- `tests/smoke_chat.py` (14 checks): add a correction check (same `data-message-id`, same txn_id, count unchanged), a typed commitment payment check, and assert the rendered chat has no confirm/cancel/pay action and no quick-fill chips. Keep every existing check.
- `tests/ui_capture.py` and `.verify/journeys/chat.py`: update only selectors tied to removed controls.

## Prove it

Run on a fresh server on 8012 with the repo test `.env`:
`smoke_auth`, `smoke_chat`, `ui_instant` live and `--forced-provider`, `ui_image_forms`, `ui_receipts`, journeys `chat` and `receipts`, and `test_gate`/`test_confirm`/`test_commitments` again. Record exact numerators and denominators. A prerequisite that is missing is **not run**, never a pass.

## Report

- `tests/ui_report.py`: capture chat light/dark with a saved photo card and a corrected card, commitments with no buttons, receipts passive page, desktop. Marks: saved card, corrected card, undo only, no form, no pay button. Use a new output folder `documents/_extract/report_20261129-p6`.
- `tools/make_report.py` copy or parameter: new findings table for P6, every finding fixed or clean, with the test numbers above. Do not touch the old report folder.
- Serve the new report on 18080 and report the URL.

## Return

Three short lines: suites with numbers, report path/URL, commit sha.
