# Lane S: build the account page that does not exist

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Scouts confirmed there is no account, settings or profile page anywhere: the only account action is `POST /logout` in `app/shared/templates/base.html:51-54`. Build one real page.

## What it must do

- `GET /account`: show the signed-in user's name, email, and the month they joined if the users table has a created_at column.
- Change display name: one input, POST to `/account`, save through `app/shared/db.py`, redirect back with a one-line 「保存しました」.
- Change password: current password, new password, confirm. Verify the current password with the same hashing helper registration uses, enforce the same rule as registration (length ≥ 8), then save. Wrong current password shows 「現在のパスワードが違います。」, mismatch shows 「新しいパスワードが一致しません。」.
- Logout button, reusing the existing POST `/logout` form and CSRF token pattern.
- Signed-out visitors must be redirected to `/login`, exactly like `/chat`.
- Every POST needs the CSRF token, following the pattern in `app/login/routes.py`.

## Files

New: `app/account/__init__.py`, `app/account/routes.py`, `app/account/templates/account.html`.
Edited: `app/main.py` (include the router) and `app/shared/templates/base.html` (a アカウント entry in the sidebar footer beside the logout form, and make the existing user name block link there).

Do not touch `tools/make_assets.py`, `app/static/base.css`, `app/login/**`, `app/categories/**`, `app/chat/**`, `app/receipts/**`, `app/commitments/**`, or any test. No comments in code. No new libraries. No git commands.

## Design

Follow C:/Users/minht/.pi/agent/skills/app-design/SKILL.md: page content fills the shell, 8px spacing scale, body 15-16px with 22-24px line height, one accent `#4F7075`, hairline borders not heavy shadows, left-aligned, form fields 44px tall with 8px vertical rhythm, one primary button. No gradient island, no centred narrow card.

## Verify, paste real output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8034` (8034 only).
2. Signed out, `GET /account` must redirect to `/login`. Paste the status and location.
3. Log in as `demo@example.com` / `ui-test-password-1`, open `/account`, print the name and email shown.
4. Change the name to `デモ 花子2`, submit, print the flash line, then change it back to `デモ 花子`.
5. Submit a wrong current password and print the error. Submit mismatched new passwords and print the error.
6. Screenshot `/account` at 1280x900 and 390x844 into `documents/_extract/pages-view/`.
7. Run `tests/smoke_auth.py`, `tests/test_chat_chrome.py`.
8. Stop your server.

## Answer shape

The redirect status, the displayed name and email, the three flash/error strings, screenshot paths, test output, and the list of files you created or edited.
