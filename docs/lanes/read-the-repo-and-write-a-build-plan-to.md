# Lane brief — P6 plan (chat is the only control)

You are a read-only planner. Repo: `C:/users/user/desktop/snapandtrack`, branch `feat/p6-chat-only-control`.

Write the plan to `docs/plans/2026-11-29-p6-chat-only-control.md`. Do not change code.

## Owner rule, verbatim

> why you need button or choices at card if user can say it choice at prompt

> if it is wrong user will say like amout is wrong, and shop name is wrong from chat as a prompt like that. ai is like an agent but not for coding but for tracking expends and income advice. who can manage finical

Interpretation, already agreed with the owner: a card is a read-only record. The only control left anywhere is 元に戻す (undo). Every other choice is typed in chat. Undo was explicitly requested by the owner and stays.

## Work items

1. Photo receipt upload must parse and SAVE at once, then show a saved card with undo in chat. Delete the chips and 保存する form on `/receipts`. An unreadable photo gets one short chat line, never a form.
2. A chat correction path: the user says the amount, shop or category is wrong, and the AI fixes that saved record. Ask one short question only when the new value is missing.
3. The commitments page loses its 支払った button. Payments are said in chat; `mark_paid` already exists.
4. Legacy proposal cards lose 作成する / やめる / 支払った buttons and render as plain text. Keep the server routes if existing tests depend on them.

## What the plan must contain

- Goal and explicit non-goals.
- Exact flow for item 1: request, parse, validation, transaction insert, receipt link, chat card, error path, what happens to `/receipts/{id}/save` and `/discard`.
- Tool contract for item 2: name, args, how the target record is resolved (which transaction), limits, what happens when no record matches or the value is missing, prompt wording.
- Files to change, with real paths verified by reading them.
- Tests to change or add: `test_confirm` (93), `ui_image_forms` (11), `test_commitments`, `smoke_chat`, receipts journey. State which assertions die with the form and what replaces them.
- Rollout order and where `app/chat/service.py` becomes a shared writer, so build lanes can be sequenced rather than colliding.
- Residual risks, including OCR auto-save, ambiguous correction target, double writes, legacy pending rows.

## Constraints

- No comments in code.
- Smallest boring change that works; reuse existing helpers.
- Keep undo, CSRF, auth, amount validation, and the 24 h window.
- A live model must not be able to invent an amount, but may copy digits from the user's sentence or the photo.

## Return

Two short lines: what you wrote and where. Full detail stays in the plan file.
