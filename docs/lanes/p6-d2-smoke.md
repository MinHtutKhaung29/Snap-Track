# Lane D2 — smoke and instant UI for chat-only control

Sole writer in your own worktree, based on the integrated branch after A merges. No `app/` changes.

Owner rule: cards are records; only 元に戻す remains; every choice is typed in chat.

## Rewrite

- `tests/smoke_chat.py` (14 checks): keep every existing check. Add:
  1. correction: send an expense, then `金額が違う 900円` (or the Japanese the server accepts), assert the same `data-message-id` card, the same `txn_id`, one row, and the new amount on reload.
  2. typed commitment payment: create a due schedule, say `家賃 支払った`, assert one payment, advanced due date, one saved card.
  3. rendered chat has no confirm/cancel/pay action and no `data-fill` chip.
- `tests/ui_instant.py`: fix selectors that assumed confirm cards; assert the live send path still works; keep 8/8.
- Keep the forced-provider mode working.

## Verify

On a fresh server on 8012: `smoke_chat`, `ui_instant` live and `--forced-provider`. Record exact numbers.

## Do not touch

`ui_image_forms.py`, `ui_receipts.py`, journeys, `ui_report.py`, report tools, any `app/` file.

## Return

Three short lines: suites with numbers, failures, commit sha.
