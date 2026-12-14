# Fix the 56px Strip Under the Auth Pages

## Change

- Changed `.auth-page { min-height: calc(100dvh - 56px); }` to `min-height: 100dvh;` in:
  - `app/login/templates/login.html`
  - `app/login/templates/register.html`
- Synced the `LOGIN` and `REGISTER` string blocks in `tools/make_assets.py` to match the updated templates without running the generator.

## Viewport Measurements (`http://127.0.0.1:8041`)

Server started with `./.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8041` and stopped after verification.

| Route | Viewport | `window.innerHeight` | `.auth-page` computed height | `document.documentElement.scrollHeight` | Vertical scrollbar |
| --- | --- | ---: | ---: | ---: | --- |
| `/login` | 1280x900 | 900 | `900px` | 900 | No |
| `/register` | 1280x900 | 900 | `900px` | 900 | No |
| `/login` | 390x844 | 844 | `844px` | 844 | No |
| `/register` | 390x844 | 844 | `844px` | 844 | No |

## Screenshots (1280x900)

- `documents/_extract/pages-view/login-1280x900.png`
- `documents/_extract/pages-view/register-1280x900.png`

Both screenshots visually verified: the left brand panel and divider extend all the way to the bottom edge with no 56px strip.

## Generator Sync Check

Verified via static AST parsing of `tools/make_assets.py` (generator not executed):

| Block | Template | Exact line-for-line match | File lines | Generator lines |
| --- | --- | --- | ---: | ---: |
| `LOGIN` | `app/login/templates/login.html` | Yes | 301 | 301 |
| `REGISTER` | `app/login/templates/register.html` | Yes | 310 | 310 |

- Compile check: `./.venv/Scripts/python.exe -m compileall -q tools/make_assets.py` (exit 0)

## Smoke Test

- Command: `./.venv/Scripts/python.exe tests/smoke_auth.py http://127.0.0.1:8041`
- Result: `SCORE 10/10` (exit 0)
