# Remove Duplicate Header on Signed-Out Pages

## Change

- Edited `app/shared/templates/base.html` only.
- Wrapped `<header class="hdr">...</header>` in `{% if user %} ... {% endif %}` so signed-out pages (`/login`, `/register`) no longer render the plain title bar above the auth split.
- Signed-in pages keep `<header class="hdr">` unchanged, including the phone drawer toggle button (`[data-drawer-toggle]`) and `<h1 class="hdr-title">`.

## Verification (`http://127.0.0.1:8039`)

- Server started with `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8039` and stopped after verification.

### Element counts (1280x900)

| Route | Visible `.hdr` | Visible `h1` | Notes |
| --- | --- | --- | --- |
| `/login` | 0 (total 0) | 0 (total 0) | No top header bar rendered |
| `/register` | 0 (total 0) | 0 (total 0) | No top header bar rendered |
| `/chat` (signed in as `demo@example.com`) | 1 (total 1) | 1 (`チャット`) | Drawer button in `.hdr`: 1 (`visible=1` at 390x844) |

### Screenshots (1280x900)

- `documents/_extract/pages-view/login-1280x900.png`
- `documents/_extract/pages-view/register-1280x900.png`

### Smoke test

- Command: `.venv/Scripts/python.exe tests/smoke_auth.py http://127.0.0.1:8039`
- Result: `SCORE 10/10` (exit 0)

## Notes

- `app/login/templates/login.html` and `app/login/templates/register.html` still set `.auth-page { min-height: calc(100dvh - 56px); }` (out of scope for this `base.html`-only lane), leaving a 56px strip at the bottom of the 1280x900 viewport.
