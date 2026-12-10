# Lane E: her category screen and her chart, working on our data

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Goal: our `/categories` page should be her Category Manager, working from our database. Read her code, not just her picture:
- `.pi/tmp/plan/pr10/index.html` — the `view-category`, `view-graph`, `view-budget`, `view-manual` sections and their exact class names
- `.pi/tmp/plan/pr10/style.css` — her values
- `.pi/tmp/plan/pr10/app.js` — `switchView`, `getCategoryTotals`, `getCategoryCounts`, `updateSummaryViews`, and the `bar-chart-container` builder at the bottom of `updateSummaryViews`

Working reference for our house pattern (scoped inline `<style>`, our Jinja, our hooks): `app/categories/templates/categories.html` as it stands now, and the house rules at C:/Users/minht/.agents/skills/snap-track-shell/SKILL.md.

## What to build

1. Only categories with money. Her grid shows just the categories that have expenses; ours lists all six including ¥0. Keep only rows with `spent > 0`, in cards, in the filter pills, and in the chart.
2. Her chart, on the same page. Port `bar-chart-container`: twelve month groups, two bars per month (expense in her orange, income in her blue), a y scale with four labels, month letters under each group, and her legend. Ours has no income data, so read monthly expense totals from `transactions` for the current user and current year. When a month has no income recorded, draw only the expense bar rather than inventing a number.
3. The tiles switch between her views without leaving the page: `switchView('category')` and `switchView('graph')` using her exact class names, with the graph view holding the chart. Manual add and amount settings stay as tiles that show her empty panel text — they are a later lane, do not fake them as working.
4. Add the query the chart needs in `app/categories/routes.py`: one grouped query returning `month, SUM(amount)` for the current user's expenses in the current year, passed to the template as `months`.

## Keep working

`h1.hdr-title`, the current route path, `selected_category` filtering, the shell, the sidebar, and every existing test hook.

## Hard rules

Files: `app/categories/templates/categories.html`, `app/categories/routes.py`. No other file. No `.css` file writes (blocked). No comments in code. No new libraries. No git commands.

## Verification, paste the output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8020`.
2. Log in as `demo@example.com` / `ui-test-password-1`.
3. On `/categories` print: the number of category cards, the number of chart groups, the computed height in px of the tallest expense bar, and the month label under it.
4. Print the SQL result feeding the chart as a list of `(month, total)` pairs.
5. Screenshot `/categories` at 1280x900 and 390x844, one with the chart view open, into `documents/_extract/pages/style/`.
6. Confirm clicking the Expense Chart tile still shows the chart and clicking back returns the cards, and print the visible section id after each click.
7. Run `tests/test_categories_user_filter.py`, `tests/test_categories_db_isolation.py`, `tests/test_chat_chrome.py`.
8. Stop the server.

## Answer shape

The four numbers, the `(month, total)` list, the section ids after the two clicks, the test output, and screenshot paths.
