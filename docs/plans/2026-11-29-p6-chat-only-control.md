# P6 — chat is the only control

Status: building, 2026-11-29. Branch `feat/p6-chat-only-control`.

Owner rule, verbatim:

> why you need button or choices at card if user can say it choice at prompt

> if it is wrong user will say like amout is wrong, and shop name is wrong from chat as a prompt like that. ai is like an agent but not for coding but for tracking expends and income advice. who can manage finical

## Goal

A card is a read-only record. The only control left anywhere is 元に戻す (undo). Every other choice is typed in chat.

## Non-goals

- Editing arbitrary old records, income, dates, or commitment-linked payments.
- Financial advice features.
- A background worker, a queue, or global photo dedup.
- Retiring the old server routes. The UI removes the controls; the routes stay for old links and existing tests.

## Decisions

- **Photo gate is conservative, not a form.** A photo saves only when the extractor says it is a paid, single-payment image with an amount and a date. Multi-payment, unpaid, or unreadable photos get one short chat line and no ledger row; the user types the amount instead. No pending-receipt flow in this phase.
- **No Tesseract.** The advisor asked for an independent OCR cross-check. That adds a host dependency and a second reading path for marginal gain on Japanese receipts, and the owner's rule is about controls, not OCR proof. Residual risk: the model can transcribe a wrong amount from a clear-looking photo. Undo is the safety net. Recorded here rather than hidden.
- **Keep file storage.** No BLOB migration. The image is written first; the receipt row, ledger row and chat card commit in one DB transaction. A failed commit deletes the file.
- **Duplicate uploads** are stopped by an `upload_key` generated when the camera form is rendered, with `UNIQUE (user_id, upload_key)`. Same key returns the first outcome; no second row.
- **Correction targets the card the user just saw.** `correct_expense` patches only the named fields on the newest saved expense card, within 24 h, not commitment-linked, not undone. Amount must be a digit written by the user in that message, never the old amount, never a model guess. Missing value: one short question, no partial patch. Stale or ambiguous target: a plain refusal, no fallback.
- **The original card is refreshed in place** through the existing `sync` path (`data-message-id`), plus one short ack. No second card that looks like a second expense.
- **Commitments and legacy proposals lose their buttons.** `mark_paid` already works from chat. Legacy proposal cards render as plain text. The POST routes stay registered but are not reachable from the UI.

## Work items and order

1. **W1 photo path** — extractor gate, upload key, auto-save transaction, chat card, read-only receipts page, image route.
2. **W2 correction** — `correct_expense` tool, prompt, server target resolution, in-place card refresh, deterministic tests.
3. **W3 controls** — commitments page and legacy cards read-only; undo copy unified to 元に戻す.
4. **W4 proof** — rewrite `ui_image_forms`, `ui_receipts`, receipts journey, `smoke_chat` additions, fresh report.

W1 then W2 share `app/chat/service.py`; they run in sequence, not parallel, for that reason.

## Definition of done

- No photo form, chips, save button, pay button, 作成する/やめる anywhere a user can click. Only undo remains on a record.
- A clear synthetic photo saves one `photo` transaction, linked receipt, and one saved card; reload keeps all three; undo removes the ledger row.
- A multi-payment or unpaid photo writes nothing and gets exactly one chat line.
- Messaging the wrong amount, shop, or category fixes the same card in place; the transaction id and count do not change.
- A missing new value asks one short question; an old card, undone card, or commitment payment is refused.
- Commitments are paid by typing; the page has no button.
- Full grid green and a fresh annotated report.
