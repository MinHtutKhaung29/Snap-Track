# Lane B — commitments and legacy cards lose their buttons

Sole writer in your own worktree. Repo base: `feat/p6-chat-only-control` at `4c82d89`. No comments in code. Commit when green.

Owner rule: a card is a record; the only control is 元に戻す. Paying a bill is said in chat (`mark_paid` already works). No pay button, no 作成する, no やめる.

## Changes

- `app/commitments/templates/commitments.html`: remove the pay form and its button. Replace with passive copy `「支払ったら、チャットで支払い名を教えてください。」`. Keep title, amount, next due date, category, paid count, escaping, and the list layout. No links inside a row.
- `app/commitments/templates/_commitment_msg.html`: render legacy proposal and payment-proposal payloads as plain factual text, e.g. `「この記録は保存されていません。」` plus the escaped historical title. Remove every 作成する / やめる / 支払った form. Keep saved and undone cards, but rename their undo button `取り消す` → `元に戻す`.
- `app/static/commitments.css` and `tools/make_commitment_assets.py`: remove only styles/rules for the deleted forms; leave the rest byte-identical where possible.
- `tests/test_commitments.py`: update expectations. The due page must contain no `/pay` form, no 支払った button, and no row link. A legacy proposal/payment payload renders no form and no confirmation question. Keep all arithmetic, rent category, undo, ownership and escaping coverage. Do not delete coverage; replace only the dead UI assertions with assertions that the UI is inert (the server routes stay registered).

## Do not touch

`app/chat/service.py`, `app/chat/tools.py`, `app/chat/templates/*`, `tests/test_confirm.py`, receipts, UI suites, report tools.

## Verify

Run `tests/test_commitments.py` and confirm the arithmetic prints are unchanged. Then render `/commitments` for a user with one saved bill and one legacy proposal payload; assert no `<form` and no `<button` in the page content. Report exact numbers.

## Return

Three short lines: what changed, test numbers, commit sha.
