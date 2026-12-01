# Chat (home surface)

One permanent thread per user. Ordinary expense/income records and commitment creation (bills and installments) with a literal amount (or installment total) in the user's own digits save at once in the same turn and show a result card with a 24 h Undo. Only receipt review still asks.

## Sub-features

- Type a sentence and have an expense, income, bill, or installment filed in the same turn
- Literal amount evidence: the amount (or installment total, never the monthly quotient) must appear in the message, and ordinary record dates are resolved on the server (`先週` → the previous Monday–Sunday, no date token → the turn day)
- Undo a saved entry within 24h (`元に戻す`) — ledger records via `/undo/{txn_id}` and unpaid auto-created commitments via `/chat/commitments/undo/{message_id}`
- One Retry action when the provider fails: the draft comes back, the same send key is reused, and a replay returns the first result instead of a second row
- Ask a question; the total is computed in SQL
- Camera button uploads a photo; the photo saves at once as a card, with only undo
- Correct a saved card by typing the field and the new value; the same card and row change

## How to get to it (user POV)

`/` redirects to `/chat` when signed in, or to `/login` when not. The header has レシート and ログアウト. The composer is fixed at the bottom with a 📷 button above it.

## Driving it with Playwright

```python
page.fill('[name="message"]', "今日 ランチ 850円")
page.press('[name="message"]', "Enter")
page.wait_for_function("() => document.getElementById('chat-form').dataset.busy === '0' "
                       "&& !document.querySelector('#thread .thinking')", timeout=180000)
```

- User bubble: `#thread .msg.me` (appears instantly, before the reply, because the page uses fetch)
- Saved card: `#thread .pair` with `.bot.entry` and 記録しました, plus 元に戻す
- Undone card: `#thread .bot.entry.undone` with 取り消し済み
- Thinking indicator: `#thread .thinking` (present while waiting)
- Answer: `#thread .msg.bot.answer` containing 合計
- Retry state: `#chat-form[data-retry="1"]`, `#send-btn` reading 再試行, one status line at `#chat-status`
- Canonical nodes carry `data-message-id`; the page replaces by that id, so a replayed response cannot duplicate a bubble or a card

## Gotchas

- Waiting on `networkidle` proves nothing here: the form never navigates. Wait on `data-busy="0"` and the absence of `.thinking`, otherwise the assertion runs before the reply exists.
- A message with an inferred date (`先週の金曜 ランチ 1200円`) **saves immediately**. Count `transactions` rows before and after; do not look for a confirm card.
- 「来月」 is a future cue and must write nothing. Numbers that are not money must not pass the gate: `2025-11-20` (a date), `10%`, `3個`. `tests/test_gate.py` holds those cases.
- There is exactly one Retry action: the submit button relabelled 再試行. It never submits itself, and an unchanged retry reuses the send key and the existing bubble. Editing the text or tapping a chip starts a new send.
- `tests/ui_instant.py --forced-provider` starts its own server and patches `ai.generate` to fail twice, then succeed. That is the only place a provider failure is faked; there is no production fault switch.
- Old rows still holding an ordinary pending `proposal` render as plain text with 「この記録は保存されていません。」 and no action. Legacy pending commitment proposals keep their confirm/cancel buttons; only receipt review still asks for new saves.
- Undo is limited to 24h in JST; an expired transaction stays in place and produces 「24時間を過ぎた記録は取り消せません。」, while an expired, paid, foreign, or already-canceled commitment undo changes nothing and is idempotent.
- A double submit must not write twice; `tests/test_confirm.py` proves the turn-key lock and replay.
