# Lane — category page

Sole writer in my own worktree (`pi-worktree-be808ad7`, base `a8fa736`). Task: a real category page for the logged-in user, following the `app/chat` module pattern.

## Scope

- New: `app/categories/__init__.py`, `app/categories/routes.py`, `app/categories/templates/categories.html`, `app/static/categories.css`.
- Edited: `app/main.py` — import, template dir, `include_router` (the same three places chat uses).

## What the page shows

- One card per expense row of the seeded `categories` table (name, icon slot, amount).
- Spend is real: `SUM(transactions.amount)` for the logged-in user, `kind = 'expense'`, `deleted_at IS NULL`, `txn_date` inside the current JST month. Categories with no transactions show `¥0`.
- There is no budget/limit model anywhere in the schema or code (checked `db/schema.py`, `app/chat`, `app/commitments`, `app/receipts`, `app/shared`). So no limit number is invented: the bar is drawn as an empty dashed track and each card is labelled `上限 未設定`, with one line under the list saying the limit is not stored yet.
- `categories` empty (never seeded) → honest empty state instead of cards.

## Verify

`.playwright-cli/check_categories.py` (gitignored, run with the repository venv):

```
ROUTES /, /categories, /chat, ..., /status, /undo/{txn_id}
JINJA ok categories.html blocks=content,head,heading,title
TEMPLATE_PATH ...\app\categories\templates\categories.html
RENDER empty-state ok len=5444
RENDER zero-spend card ok len=6058
DECIMAL format=1,540
RENDER decimal spend ok
```

`app.openapi()["paths"]` covers routers registered through `include_router` on FastAPI 0.165, where `app.routes` only exposes lazy `_IncludedRouter` entries.

Not verified here: the spend SQL was not executed against a live MySQL — this worktree has no `.env` and no database access. The query is written against `db/schema.py` and reuses `db.fetch_all`.

## Notes

- No sidebar link was added: `app/shared/templates/base.html` is outside this lane's file list, so `/categories` is reachable by URL only until the parent adds a nav entry.
- The page pulls `categories.css` through `{% block head %}` in `base.html`, so `base.html` stays untouched and dark mode comes from the `base.css` tokens.
