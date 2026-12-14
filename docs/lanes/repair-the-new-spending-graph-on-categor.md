# Lane brief: repair the spending graph bars

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

The bars on the new `支出グラフ` block of `/categories` are invisible in a real browser screenshot.

## Cause, already confirmed

`app/static/categories.css` lines 12-16 paint `.cat-graph-fill` with `var(--t1)` through `var(--t5)`. Those tokens are font sizes in `app/static/base.css` (`--t1:34px`, `--t2:20px`, `--t3:15px`, `--t4:13px`, `--t5:12px`), not colours. The background value is therefore invalid and the fill renders transparent.

## Fix

In `app/static/categories.css`:

1. Give `.cat-graph-fill` `background:var(--accent)`.
2. Delete the four `nth-child(5n + …)` rules that use `--t2..--t5` as colours.
3. When a category has no limit set, hide the empty dashed `.cat-bar` and its `上限 未設定` line, so a card does not repeat a noisy empty bar. Emit a modifier class from `app/categories/templates/categories.html` (for example `cat-card--nolimit`); that template is allowed to change too. Prefix any new class with `cat-`; never reuse a name that exists in `chat.css` or `base.css`.

No comments in code, no new files, no libraries, no git commands.

## Verification, paste the real output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8014`.
2. Register a throwaway user, send 「今日 ランチ 850円」 and「先週の金曜 コンビニ 480円」.
3. On `/categories` at 390x844 print, for the first `.cat-graph-fill`: `getComputedStyle(el).backgroundColor`, its width in px, and the parent track width in px. The fill must not be transparent, and 食費 must be wider than any ¥0 row.
4. Screenshot `/categories` at 390x844 and 1280x900 into `documents/_extract/pages/style/`.
5. Run `.venv/Scripts/python.exe tests/test_categories_user_filter.py`, `tests/test_categories_db_isolation.py`, `tests/test_chat_chrome.py`. All must pass.
6. Stop your server.

## Answer shape

The pasted numbers, screenshot paths, test output, and one line stating whether anything outside the category page changed.
