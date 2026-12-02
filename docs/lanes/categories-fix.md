# Lane — category page user filter fix

Sole writer in my own worktree (`pi-worktree-d7fe754e`, base `a8fa736`). Unfinished category page work cherry-picked in first.

## Step 1 — bring the work in

`git cherry-pick a932a14` → clean, no conflicts (`978f1a6 Add a category page`, 6 files).

## Step 2 — the critical bug

`SPEND_SQL` joined `transactions` on category only, so `SUM(t.amount)` aggregated every user's spending and every logged-in user saw the totals of all users.

Fix: the join carries the owner filter, and the route passes the logged-in user's id first in the params.

```
LEFT JOIN transactions t ON t.category_id = c.category_id AND t.user_id = %s
AND t.kind = 'expense' AND t.deleted_at IS NULL AND t.txn_date BETWEEN %s AND %s
```

- `rows = db.fetch_all(SPEND_SQL, (user["user_id"], start, end))` — 3 placeholders, 3 params, in order.
- Filtering in the `ON` clause (not `WHERE`) keeps the `LEFT JOIN` honest: a category with no transactions for this user still returns `COALESCE(SUM(t.amount), 0) = 0`, so the card list and the total stay per-user.
- Month bounds (`txn_date BETWEEN start AND end`, JST current month) and `deleted_at IS NULL` unchanged.
- The id comes from `auth.current_user(request)` (`request.session["uid"]` → `users` row) before the redirect for anonymous visitors. No query string or form field touches it.

## Step 3 — the bar

`categories.html` claimed in a hint line that the bar showed this month's spend, while `.cat-bar` was a static dashed track. Now:

- With a limit (`r.limit` truthy): `style="width:{{ [r.spent / r.limit * 100, 100] | min | round(1) }}%"`, and the label shows `上限 ¥…`.
- Without one (every row today — the schema has no limit column anywhere, see `db/schema.py`): plain track and `上限 未設定`, and the misleading hint sentence is deleted. No invented percentages.

`app/static/categories.css` is outside this lane's file list, so the width is set inline in the template.

## Verify

```
git grep -c user_id -- app/categories/routes.py   -> 2
IMPORT ok, sql placeholders = 3
PARSE ok categories.html
bar: no limit -> track | limit 4000 -> 30.0 | spent 9000 / limit 4000 -> 100 | limit None -> track
month_bounds 2026-12 -> (2026-12-01, 2026-12-31); 2026-02 -> (2026-02-01, 2026-02-28)
```

Import and parse checks ran through the main checkout venv (`Desktop/snapandtrack/.venv`) with placeholder `DB_USER`/`DB_PASSWORD`/`SECRET_KEY` values, because this worktree has no `.env`.

Not verified here: the query was not executed against a live MySQL — this worktree has no database access.
