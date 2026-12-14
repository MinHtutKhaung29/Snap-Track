# Lane brief: demo data for slide screenshots

Goal: a demo account whose screens look full and believable, so screenshots of the app can sit on a PowerPoint slide and not look empty.

Deliverable: `tools/seed_demo.py` plus a screenshot set. No app code changes.

## The script

`tools/seed_demo.py`, run with `.venv/Scripts/python.exe tools/seed_demo.py`:

- Reuses the app's own connection helper (look at `app/shared/db.py` and `db/schema.py`); do not hand-manage a connection if a helper exists.
- Creates or refreshes one account only: `demo@example.com` with password `ui-test-password-1` and name 「デモ 花子」. Hash the password the same way registration does.
- Idempotent: on every run it first deletes that user's own rows (`transactions`, `receipts`, `commitments`, `chat_message` for that `user_id`) and reinserts. It must never touch another user's rows and never `DELETE` or `TRUNCATE` a whole table.
- Seeds, in Japanese, matching the real category codes in `db/schema.py` (`food`, `transport`, `daily`, `social`, `utility`, `other`):
  - about 26 expense transactions spread over the last 45 days, realistic amounts (¥280 to ¥4,900), heavier in the current month so 食費 is the largest slice and the month total lands near ¥35,000
  - 3 fixed commitments: 家賃 ¥68,000 due the 25th, 携帯代 ¥4,500 due the 27th, サブスク ¥1,200 due the 5th
  - 8 receipt rows with plausible shop names (スーパー, コンビニ, カフェ, ドラッグストア), each with an amount and date
  - 6 chat messages, alternating user and assistant, short and natural: 「今日 ランチ 850円」「先週の金曜 コンビニ 480円」「今月の食費いくつ?」 plus a couple of assistant replies consistent with the data
  - monthly category limits if the schema has a place for them, so the 上限 bars stop showing 未設定
- Ends by printing: the login email and password, row counts per table for this user, and this month's total per category.

No comments in code. No new libraries. No git commands.

## Screenshots for the slide

After seeding, with the demo account:

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8014`.
2. Capture full-page PNGs at 1280x900 with `device_scale_factor=2` (sharp when scaled in a slide) for `/chat`, `/receipts`, `/commitments`, `/categories`, and the same four at 390x844, into `documents/_extract/pages/demo/`.
3. Name them `demo_<page>_<desktop|phone>.png`.
4. Confirm each page shows real numbers, not empty states, and name any page that still looks thin.
5. Stop the server you started.

## Answer shape

Paste the script's own summary output, the screenshot paths with pixel sizes, the twice-run idempotency proof (row counts identical after a second run), and one line saying whether any non-demo user's row count changed.
