# Lane V: remove the duplicate header on signed-out pages

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

On ログイン and 新規登録 the app renders a plain title bar with the page name, directly above the new full-screen auth split. Each page therefore looks like it has two headers.

## Do

Edit `app/shared/templates/base.html` only. When nobody is signed in, do not render that title bar. Keep the signed-in header byte-for-byte as it is, including the drawer button on phones.

## Verify, paste the output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8039` (8039 only).
2. On `/login` and `/register`: print the number of visible `.hdr` elements and the number of visible `h1` elements.
3. Screenshot both pages at 1280x900 into `documents/_extract/pages-view/`.
4. Log in as `demo@example.com` / `ui-test-password-1` and confirm `/chat` still shows its header: print the `.hdr` count there.
5. Run `tests/smoke_auth.py`.
6. Stop your server.

## Answer shape

The visible counts on the three pages, screenshot paths, the smoke result, and one line confirming the signed-in header is unchanged.
