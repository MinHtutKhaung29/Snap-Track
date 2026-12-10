# Lane G: the chart renders as text, fix it

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

The chart view is broken in the browser. Evidence: `documents/_extract/category-views/D2_chart_desk.png`.

What it shows right now:
1. The y-axis labels run together as `40,00030,00020,00010,0000` on one line instead of four stacked labels.
2. No bars are drawn at all.
3. The month letters run together as `JFMAMJJASOND`, not spaced under the groups.
4. A very tall empty white box sits under the labels, with the legend floating at its bottom.
5. `Go to categories →` floats over the total pill row instead of sitting in the panel header.

The cards view is correct: four cards, her layout. Do not touch it.

## Target

Her chart, from `.pi/tmp/plan/pr10/index.html` (view-graph section) and the bar builder at the end of `updateSummaryViews` in `.pi/tmp/plan/pr10/app.js`: twelve month groups, one expense bar each, a y-axis of four values with real line spacing, month letters under each group, and a legend line. Bars scale against the largest month total.

Money comes from the route: `months` is a list of `{"month": 1..12, "total": number}`. Months with no data draw a zero-height bar, not a missing group.

## Files

Only `app/categories/templates/categories.html` and, if the query shape must change, `app/categories/routes.py`. No `.css` file writes. No comments. No git commands. Keep the existing hooks: `.view-card-panel`, `.category-quick-btn`, `.cat-card`, the tile labels `Add Manually`, `Expense Chart`, `Amount Settings`, and the hidden-view switching.

## Verification, paste the real output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8022` (8022 only).
2. Log in as `demo@example.com` / `ui-test-password-1`.
3. On `/categories`, click the `Expense Chart` tile, then print: the number of month groups, the number of bars with a non-zero height, the tallest bar height in px, the y-axis label texts as a list, and the month labels as a list.
4. Screenshot that view at 1280x900 and 390x844 into `documents/_extract/category-views/` as `F1_chart_desk.png` and `F1_chart_phone.png`.
5. Click back to the cards and screenshot `F2_cards_desk.png`, proving the cards view is unchanged (four cards).
6. Run `tests/test_categories_user_filter.py`, `tests/test_categories_db_isolation.py`, `tests/test_chat_chrome.py`.
7. Stop the server.

## Answer shape

The five printed values, the screenshot paths, the test output, and one line on whether the cards view still shows four cards.
