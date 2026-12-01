# Lane A — correct the record the user just saw

Sole writer in your own worktree. Repo base: `feat/p6-chat-only-control` at `4c82d89`. No comments in code. Commit when green.

Owner rule: the card is a record; the only control is 元に戻す (undo). A wrong amount, shop or category is fixed by a chat sentence. Never by a form.

## Tool

Add `correct_expense` to `app/chat/tools.py` (declaration + validate + dispatch):

- `fields`: non-empty, unique subset of `amount`, `source`, `category_code`.
- `amount`: int 1..10_000_000. The value MUST appear as a literal money token in the user's message (`money_tokens` / `parse_amount`), and must not equal the current amount. A model-only digit is invalid.
- `source`: non-empty string, trimmed, ≤120 chars, no control characters.
- `category_code`: one of the seeded expense codes (`toolbox.EXPENSE_CODES`).
- Only the named fields may be supplied or patched. Extra keys invalid.

## Server

`app/chat/service.py`:

- Prompt line: corrections use `correct_expense` with only the named fields, never an ID, never the old amount, never a new expense. Missing new value → ask one short line for that field only. No partial patch.
- Before the generic save dispatch, recognize correction wording (金額/店名/お店/分類/カテゴリ with 違う/間違い/直して/変更, and amount/shop/category with wrong/correct/change). A correction must never fall through to `record_expense`.
- Target: the newest assistant message of type `saved` for this user whose payload txn is a non-deleted `expense` with `commitment_id IS NULL`, created within 24 h, and with no newer saved card after it. No client field, no template change.
- Refuse with one plain line (`「直せる記録が見つかりませんでした。」`) when the target is old, undone, commitment-linked, or missing. No retarget, no question.
- On a valid patch, in ONE `db.cursor(commit=True)`: update only the requested `transactions` columns; update the original message's payload txn snapshot and body in place; insert a short ack `「記録を直しました。」` with `{"type": "text"}`. Do not create a second card; do not change the txn id, kind, date, receipt link, or created_at.
- The turn response must let the browser replace the original card node: return `refresh_message_id` and the freshly rendered card HTML for that message, plus the ack. Reuse the existing `sync` behavior (`data-message-id`). Replay with the same turn key returns the same ack and the current card.

## Tests

New `tests/test_correction.py` (unittest, same style as `test_confirm.py`, mocked model), isolated user:
1. wrong amount, wrong shop, wrong category each patch only that field; txn count and id unchanged.
2. two named fields patch both.
3. missing value: one question, no write.
4. old amount echoed as the new value: refused.
5. model invents an amount not in the text: refused.
6. undone card, commitment-linked card, foreign user: refused.
7. retry: same ack, no second write; card id stable after reload.

Run `tests/test_correction.py`, `tests/test_gate.py`, `tests/test_confirm.py`. All green. Report exact numbers.

## Do not touch

`app/chat/templates/*`, any CSS, commitments, receipts, UI suites, report tools. Another lane owns those.

## Return

Three short lines: what changed, test numbers, commit sha.
