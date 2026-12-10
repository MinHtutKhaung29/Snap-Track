# Remove the duplicate header on signed-out pages

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

On ログイン and 新規登録 the app renders a plain title bar with the page name, directly above the new full-screen auth split, so each page looks like it has two headers.

## Do

Edit `app/shared/templates/base.html` only. When nobody is signed in, do not render that title bar. Keep the signed-in header exactly as it is, including the phone drawer button.

## Verify

- Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8039` (8039 only).
- On `/login` and `/register`: number of visible `.hdr` elements and visible `h1` elements.
- Screenshot both at 1280x900 into `documents/_extract/pages-view/`.
- Log in as `demo@example.com` / `ui-test-password-1`, confirm `/chat` still shows its header, print its `.hdr` count.
- Run `tests/smoke_auth.py`, stop the server.

## Answer shape

Two lines: what changed, and where the detail lives. Put the counts, screenshot paths and smoke result in `docs/plans/2026-12-03-auth-header.md`.
