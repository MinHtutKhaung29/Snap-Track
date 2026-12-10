# Lane O: remove the floating island from every page

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Owner's complaint: the pages look like a small white sheet pasted onto the web. 写真 is the clear example — a nearly empty page with one rounded gradient panel floating in the middle. Screenshot evidence: `documents/_extract/pages-view/receipts_desk.png`.

Categories was already fixed this way; copy that outcome. Files: `app/receipts/templates/receipts.html`, `app/commitments/templates/commitments.html`, `app/chat/templates/chat.html`. Nothing else. No `.css` file writes (blocked here) — put rules in each template's inline `<style>`.

## The rule

The page content must fill the app's content area, flush under the header, with one left margin shared by everything on the page. No centred narrow sheet, no gradient backdrop, no outer rounded card that frames the whole page, no big dead space on the right.

Keep the inner components: cards, rows, pills, the composer. Those may keep their own surface and 12-16px radius.

## Design numbers to apply (sourced)

- 8px spacing scale: 4, 8, 12, 16, 24, 32, 40, 48. Page padding 24px desktop, 16px phone. Gaps between cards 12px.
- Type: body 15-16px with 22-24px line height; page title 20-22px; captions 12-13px; amounts in tabular numbers (`font-variant-numeric: tabular-nums`) and right-aligned in a fixed column.
- Group with space first, borders second. Use a hairline `1px #e2e8f0` only where two zones touch.
- One accent `#4F7075`, used for the active nav item and the primary action only.
- Contrast: body text at least 7:1 on its surface.
- Empty states: a short title, one line of help, one action. No giant blank area.

## Verify, paste real output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8031` (8031 only).
2. Log in as `demo@example.com` / `ui-test-password-1`.
3. For `/receipts`, `/commitments`, `/chat`: print the bounding box of the main content element and `document.documentElement.scrollWidth` at 1280x900, then at 390x844.
4. Screenshot each page at both sizes into `documents/_extract/pages-view/`.
5. The main content element's width must be at least 90% of the content area at 1280px. Print the percentage you measured for each page.
6. Screenshot `/categories` to prove it did not change.
7. Run `tests/test_chat_chrome.py` and `tests/test_categories_user_filter.py`.
8. Stop your server.

## Answer shape

The three percentages, the scroll widths, screenshot paths, the test output, and one line on anything that still looks like a pasted sheet.
