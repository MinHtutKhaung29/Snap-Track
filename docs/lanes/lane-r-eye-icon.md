# Lane R: the reveal-eye icon must actually change

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

File: `app/static/auth.js` only. Nothing else.

Defect: reveal works (`input.type` flips between `password` and `text`), but the icon never changes, because the script toggles the type and aria attributes while leaving the `.eye-off` element's `hidden` attribute alone. Scout evidence: `app/static/auth.js:2-16` versus the two icon elements in `app/login/templates/login.html` and `register.html`.

Fix: on toggle set `hidden` on the icon that should disappear and remove it from the icon that should show. Keep `aria-pressed` and `aria-label` correct, keep both forms working, no comments.

Constraints: no libraries, no git, no edits outside `app/static/auth.js`. Do not touch `tools/make_assets.py` — another lane owns it.

## Verify, paste real output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8033` (8033 only).
2. On `/login`, before and after one click: print `input.type` and, for each of the two icon elements, whether `hidden` is set. Repeat on `/register`.
3. Screenshot the password field before and after the click on both pages into `documents/_extract/pages-view/`.
4. Run `tests/smoke_auth.py`.
5. Stop your server.

## Answer shape

Before/after values for both pages, screenshot paths, the smoke test result, and one line confirming no other file changed.
