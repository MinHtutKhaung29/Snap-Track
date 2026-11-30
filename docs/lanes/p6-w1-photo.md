# Lane brief — P6 W1: photo saves at once, no form

You are the sole writer for this checkout: `C:/users/user/desktop/snapandtrack`, branch `feat/p6-chat-only-control`. Read `AGENTS.md` first. No comments in code. Commit when green with one short sentence.

Owner rule: a card is a read-only record; the only control is 元に戻す. A photo must save at once, never show chips or a save button. If the photo is not a clear paid single receipt, write nothing and say one short line in chat.

## Task 1 — schema

- `db/schema.py`: add `upload_key CHAR(32) NULL` to `receipts`, plus `UNIQUE KEY uq_rcpt_user_key (user_id, upload_key)`.
- `apply_schema` must add the column and index to an existing database, not just fresh installs. Use `information_schema.columns` / `information_schema.statistics`, `ALTER TABLE receipts ADD COLUMN ...` and `ADD UNIQUE KEY ...` only when missing. Idempotent.
- Verify by running `db/install.py` twice; both exit 0, `tables=8`.

## Task 2 — extractor gate

- `app/receipts/extract.py`: add required `single_payment` (boolean) to `SCHEMA`.
- Rewrite the prompt: never pick "the largest payment". If several different payments appear, `single_payment` is false and `amount` is null. If the image is not money the user paid, `is_payment` false. Never invent a digit.
- Add `photo_gate(extracted) -> tuple[bool, str]` in `app/receipts/extract.py`: true only when `is_payment is True`, `single_payment is True`, `amount` is an int 1..10_000_000, and `date` is ISO YYYY-MM-DD, year >= 2000, not in the future (JST today). Return a short reason code otherwise.
- New `tests/test_receipt_gate.py`: clear paid single passes; multi, unpaid, null amount, 0, future date, garbage date, non-int amount all fail. Run it red before the gate exists.

## Task 3 — upload saves in one transaction

`app/receipts/routes.py:upload`:

- Keep auth, CSRF, 6 MiB request limit, 5 MiB photo limit, bounded stream, image check.
- Accept `upload_key` from the form; require exactly 32 lowercase hex. Same owner+key already present: redirect `/chat` and write nothing.
- Save the image, parse with `extract.read_receipt`.
- If `photo_gate` fails: delete the just-saved file, insert exactly one assistant `chat_message` with a short body and payload `{"type": "text"}`, redirect `/chat`. Body: `「写真を自動で記録できませんでした。金額とお店を送ってください。」` (use one line, no form).
- If the gate passes: build args for `toolbox.validate("record_expense", {...})` with the parsed amount/date/source/category (category defaults `other`); then in ONE `db.cursor(commit=True)`:
  - insert `receipts` with `upload_key`, `image_path`, `read_status='done'`, `extracted`;
  - `service.save_in_cursor(cur, args, user_id, source_kind="photo", receipt_id=receipt_id)`;
  - `service.insert_reply(cur, user_id, "記録しました: " + service.describe(saved), {"type": "saved", "txn": saved})`.
  Extend `save_in_cursor(cur, args, user_id, *, source_kind="chat", receipt_id=None)` in `app/chat/service.py`; keep every existing caller working.
- On any DB error: roll back, delete the file, re-raise or return a short chat line; never leave a receipt without its transaction.
- Redirect `/chat` in all success and refusal cases.

## Task 4 — receipts page is passive

- `app/receipts/templates/receipts.html`: no form, no chips, no 保存する, no 捨てる. One short line: `「写真はチャットのカメラから送れます。記録した写真はここで見られます。」` plus a read-only thumbnail grid of the user's saved receipts (link to `/receipts/{id}/image` only). Keep the page reachable.
- `app/chat/templates/chat.html`: the photo form carries a hidden `upload_key` with a fresh 32-hex value rendered by the page. Generate it in `chat_page` (and the JSON send path if it renders the form) with `service.new_turn_key()` if that returns 32 hex; otherwise `uuid.uuid4().hex`.
- Keep `/receipts/{id}/image` and `/receipts/{id}/save`/`discard` registered (the UI no longer links them), so old links and existing tests do not 404.

## Task 5 — deterministic tests

New `tests/test_receipts.py` (unittest, same style as `test_confirm.py`), mocked extractor:
1. clear photo: one receipt, one linked `photo` transaction, one saved assistant card; reload shows it.
2. same upload_key twice: one receipt, one transaction, two redirects.
3. multi-payment and unpaid: zero rows, one text message.
4. unreadable (extract raises): zero rows, one text message, no 500.
5. injected failure in `service.insert_reply`: zero receipts, zero transactions, file removed.

Run: `python tests/test_receipts.py`, `python tests/test_gate.py`, `python tests/test_confirm.py`, `python tests/test_commitments.py`. All must pass. Report the exact numbers.

## Out of scope

Corrections, commitments UI, legacy cards, journey/UI-suite rewrites, report regeneration. Do not touch `app/commitments/`.

## Return

Three short lines: what changed, test numbers, commit sha. Full detail stays in the files.
