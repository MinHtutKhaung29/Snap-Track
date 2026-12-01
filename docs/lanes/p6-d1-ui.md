# Lane D1 — browser suites for the photo and receipt path

Sole writer in your own worktree, based on the integrated branch after A merges. No code changes under `app/`.

Owner rule: a photo saves at once, no form, no chips, no save button; only undo remains.

## Rewrite

- `tests/ui_image_forms.py` (was 11/11): upload the paid fixture and assert it returns to `/chat` with exactly one saved card showing ¥3,200 and only an undo action; reload keeps exactly one `photo` row linked to one receipt; the unpaid fixture adds no ledger row and gets exactly one chat line; `/receipts?manual=1` has no editor; keep the logout/session-token regression. Wait for the new card, not for `**/chat` alone.
- `tests/ui_receipts.py` and `.verify/journeys/receipts.py`: no queue, no click-to-save, no discard. Assert automatic linking, Japanese date, long payee wrapping, a chat correction of amount/shop/category that changes the same card, and undo that soft-deletes without re-queuing. Use generated synthetic fixtures; if the private real photos are absent, record a real-photo run as **not run**.
- `tests/ui_capture.py` and `.verify/journeys/chat.py`: update only selectors tied to removed controls.

## Verify

On a fresh server on 8012 with the repo test `.env`: `ui_image_forms`, `ui_receipts`, journeys `receipts` and `chat`. Record exact numerators and denominators. Missing prerequisite = not run, never pass.

## Do not touch

`smoke_chat.py`, `ui_instant.py`, `ui_report.py`, report tools, any `app/` file.

## Return

Three short lines: suites with numbers, not-run items, commit sha.
