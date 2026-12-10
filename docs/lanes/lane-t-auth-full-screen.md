# Lane T: make ログイン and 新規登録 fill the screen

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Measured facts: `app/static/base.css:34` caps signed-out pages with `.shell:not(:has(>.side)) .wrap{max-width:480px}`, and `app/login/templates/login.html:23` caps the card at 400px. On a 1280 screen the form floats in a 480px column — that is why it still looks small while the rest of the app is now 1032px wide.

## Target

At 840px and wider: a two-panel page filling the viewport.
- Left panel: product mark, Snap & Track in Japanese, one line 「チャットに1行送るだけで、支出が記録されます。」, then three short points: 写真から自動で記録 / カテゴリ別に集計 / 支払い予定をまとめて管理.
- Right panel: the existing form, 420-460px wide, left-aligned inside its panel padding, vertically centred.
- One hairline divider between panels, one accent `#4F7075`, no gradient, no glass, no rounded island in white space.
- Below 840px: the left panel collapses to the brand row, the form spans the width minus 16px padding.

Apply the same to `register.html`.

Interaction rules from the emil-design-eng skill: name the exact properties in transitions (never `transition: all`), ease-out for anything entering, a visible `:active` press state on the submit button and on the eye toggle, focus rings kept, no animation on keystrokes.

## Files

`app/login/templates/login.html`, `app/login/templates/register.html`, and the matching `LOGIN` and `REGISTER` strings in `tools/make_assets.py` so a regenerate keeps it. Do not run the generator. Do not touch `app/static/base.css`, other templates, tests, or git.

Keep every hook: form method and action, `csrf_token`, `email`, `password`, `password_confirm`, `name`, the `.pw-toggle` buttons with both icons, the `.form` submit button, the error block with its Japanese strings, the `.hint` link between pages, `h1.hdr-title`.

Follow C:/Users/minht/.pi/agent/skills/app-design/SKILL.md for spacing and type.

## Verify, paste the real output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8037` (8037 only).
2. At 1280x900 on `/login`: print the left panel width, the form width, `document.documentElement.scrollWidth`. Repeat on `/register`.
3. At 390x844: print the form width and scroll width on both pages.
4. Screenshot both pages at both sizes into `documents/_extract/pages-view/`.
5. Click the eye on each page, print the password field type before and after.
6. Submit empty, then a wrong password, print the exact Japanese error each time.
7. Log in as `demo@example.com` / `ui-test-password-1`, confirm it lands on `/chat`.
8. Run `tests/smoke_auth.py`.
9. Stop your server.

## Answer shape

The six widths, screenshot paths, the type pair, the two error strings, the login result, the smoke result, and the files you edited.
