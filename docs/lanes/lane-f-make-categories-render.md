# Lane F: make /categories render again, with her chart

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

State right now: `/categories` returns HTTP 500. Two causes are already fixed on disk, but nothing is verified:
1. `MONTHS_SQL` in `app/categories/routes.py` used Postgres `EXTRACT(...)::int`; it now uses MySQL `MONTH(t.txn_date)`.
2. MySQL returns `Decimal` for `SUM(amount)`, which broke `{{ months|tojson }}` at `app/categories/templates/categories.html:265`; the route now casts each row to `{"month": int, "total": float}`.

## Your job

Verify, and fix whatever is still broken. Likely spots: the chart markup expects fields the route does not pass, `shown` may be undefined in some branch, or the chart container ids do not match the JS.

Stay inside these files: `app/categories/routes.py`, `app/categories/templates/categories.html`. Do not touch any `.css` file, `base.html`, `tools/`, tests, or `MEMORY.md`. No comments in code. No git commands.

## Target, from her code

Her screen, read it: `.pi/tmp/plan/pr10/index.html` (view-category and view-graph sections), `.pi/tmp/plan/pr10/app.js` (`switchView`, the `bar-chart-container` builder).

- Only categories with money get a card (her four: 食費, 日用品, 交通費, その他 — the seed now produces exactly these).
- Her twelve-month bar chart, expense bars only (we have no income data), y scale with four labels, month letters under each group.
- The three tiles switch views on the same page: cards, chart, and a "coming next" panel for the two not built yet.

## Verification, paste the real output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8021`. Do not use 8012 or any other port.
2. Log in as `demo@example.com` / `ui-test-password-1`.
3. `GET /categories` must return 200. Paste the status.
4. Print: number of category cards, number of chart groups, the tallest expense bar height in px, and the month label under it.
5. Print `{{ months|tojson }}` as returned in the page source.
6. Screenshot `/categories` at 1280x900 and 390x844 into `documents/_extract/pages/style/`, one shot per view (cards, chart).
7. Click the Expense Chart tile, print which section is visible, then click back to the cards and print it again.
8. Run `tests/test_categories_user_filter.py`, `tests/test_categories_db_isolation.py`, `tests/test_chat_chrome.py`.
9. Stop your server.

## Answer shape

The status code, the four numbers, the json, the two visible sections, the test output, and the screenshot paths.
