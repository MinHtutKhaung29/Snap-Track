# Lane B: photo page and bills page in her style

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Target look: her screens, already proven on our category page. Read `app/categories/templates/categories.html` first — copy that pattern exactly: one page wrapper class, her values, inline `<style>` block inside the template, no separate CSS file (plain .css writes are blocked here).

Read her sources: `.pi/tmp/plan/pr10/index.html` and `.pi/tmp/plan/pr10/style.css`. Take her surfaces, radii, shadows, pills, icon chips, muted caption text, and big bold amounts. Ignore her JavaScript and her typed-in numbers.

## Files you may touch

Only `app/receipts/templates/receipts.html` and `app/commitments/templates/commitments.html`. Nothing else — not base.html, not any generator, not any other page.

## What each page needs

Keep every existing hook and behaviour, add only classes and styling:

- the `h1.hdr-title` heading and the page wrapper the tests look for
- same empty-state wording and the same links and buttons that work today
- photo page: each saved receipt becomes a card in her card language — rounded thumbnail or icon chip, shop name, date as muted caption, amount big and bold on the right
- bills page: each bill becomes a card with its label, the due date as a muted caption, the amount big and bold, and the same paid/unpaid treatment as today
- empty states: her dashed soft panel with centred muted text
- phone: single column, nothing cut off at 390px, no sideways scroll

## Hard rules

No comments in code. No new files. No libraries. No git commands. Never reuse a class name that already exists in `chat.css` or `base.css`; scope new rules under the page wrapper.

## Verification, paste the output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8017`.
2. Log in as `demo@example.com` / `ui-test-password-1` (26 purchases, 8 photos, 3 bills already seeded).
3. Screenshot `/receipts` and `/commitments` at 1280x900 and 390x844 into `documents/_extract/pages/style/`.
4. Report the rendered amount text of the first card on each page, and `document.documentElement.scrollWidth` at 390px.
5. Screenshot `/chat` and `/categories` proving they did not change.
6. Run `tests/test_chat_chrome.py` and `tests/test_categories_user_filter.py`.
7. Stop the server.

## Answer shape

Screenshot paths, the amounts, the scroll width, the test output, and one line on whether any page outside your two changed.
