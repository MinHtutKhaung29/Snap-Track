# Lane brief: use her category page directly

Owner's question: why rebuild a lookalike instead of using her page. Answer: use hers.

Her files are already on disk, no network needed:
- `.pi/tmp/plan/pr11/category.html`
- `.pi/tmp/plan/pr11/style.css`

## What to do

Replace our `/categories` screen with her markup, keeping our data.

1. Read her `category.html` and `style.css` fully first.
2. Copy her structure into `app/categories/templates/categories.html`:
   - the whole page content: header with title and back link, the three action tiles, the Spending by Category section with the total pill, the category cards, the progress bars, the Transactions block with its filter pills, and the manual-add screen if it lives in the same file
   - keep her class names and element nesting; do not rename things for taste
3. Keep our server shell: render through `app/shared/templates/base.html` so the sidebar and logo stay, and keep our `h1.hdr-title` hook the tests use. If her layout cannot live inside our shell width, say so instead of flattening her design.
4. Fill it with our real data: replace her JavaScript arrays with Jinja loops over the rows the category route already passes. Amounts in ¥ with thousands separators, percentages as integers, expense counts as `N expense`, progress width from the share of the month total.
5. Bring only the CSS her page needs: extract her category rules from `style.css` into `app/static/categories.css`, scoped under one wrapper class so nothing leaks into chat, receipts, commitments, login or the sidebar. Keep her exact values: radii, shadows, colours, type sizes, spacing.
6. Dropping her fake interactions is fine. Filter pills must still work (a server-side query parameter is acceptable). The `+` and delete buttons may be omitted if our route has no such action, but list what you dropped.

## Hard rules

Only these files: `app/categories/templates/categories.html`, `app/categories/routes.py` (only if a filter needs a query parameter), `app/static/categories.css`. No comments in code. No new files. No libraries. No git commands.

## Verification, paste the output

1. `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8014` (if busy, 8015).
2. Log in as `demo@example.com` / `ui-test-password-1` (already seeded: 26 purchases, 8 photos, 3 bills).
3. Screenshot `/categories` at 1280x900 and 390x844 into `documents/_extract/pages/style/`.
4. Print: the month total text, the number of category cards, each card's progress-bar width in px.
5. Screenshot `/chat`, `/receipts` and `/login` to prove her CSS did not leak.
6. Run `tests/test_categories_user_filter.py`, `tests/test_categories_db_isolation.py`, `tests/test_chat_chrome.py`.
7. Stop the server.

## Answer shape

Screenshot paths, the printed values, the test output, one list of what you dropped from her page, and one line on whether her CSS leaked anywhere else.
