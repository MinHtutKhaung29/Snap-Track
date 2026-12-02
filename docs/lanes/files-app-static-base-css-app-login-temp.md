# Lane detail — Fix desktop auth layout, duplicate eye and label gap

- Branch: `feat/ui-polish-from-friends` (unchanged, no push)
- Commit: `14a5b9bfc07cf25470095e54e42710e7d2ed770d` (`Fix desktop auth layout, duplicate eye and label gap`)
- Capability search: `css auth card layout password input` — no matching capability found.

## Root causes and changes (`app/static/base.css`)

Only `app/static/base.css` required changes; `app/login/templates/login.html` and `app/login/templates/register.html` needed no markup edits.

1. **Desktop auth card stuck in 248px left column + ~38px right overflow:**
   - **Cause:** In `app/shared/templates/base.html`, logged-out pages (`/login`, `/register`) omit `<aside class="side">` and `<div class="scrim">`, leaving `.shell-main` as the sole child of `.shell`. Line 33 of `app/static/base.css` unconditionally applied `.shell{display:grid;grid-template-columns:248px minmax(0,1fr);min-height:100dvh}` at `@media (min-width:840px)`, auto-placing `.shell-main` into the `248px` sidebar column (`248px - 48px` `.wrap` padding `- 34px` `.card` padding/border = `166px` inner width). Meanwhile `.form` lacked a `minmax(0,1fr)` column track and `.form input,.form select` lacked `width:100%;min-width:0`, so the email input's ~`204px` intrinsic min-content width forced `.form` and the submit button `~38px` past `.card`'s right edge.
   - **Fix:** Scoped the 2-column grid in `@media (min-width:840px)` to `.shell:has(>.side){display:grid;grid-template-columns:248px minmax(0,1fr)}` (keeping `.shell{min-height:100dvh}`), constrained logged-out desktop `.wrap` with `.shell:not(:has(>.side)) .wrap{max-width:480px}` so the auth card centers cleanly at `432px` without altering logged-in pages or `<840px` phone layouts, and added `grid-template-columns:minmax(0,1fr)` on `.form` plus `width:100%;min-width:0` on `.form input,.form select`.

2. **Duplicate password reveal eye in Edge:**
   - **Fix:** Added `input[type="password"]::-ms-reveal{display:none}` right after `.pw-field input`.

3. **Password label-to-input gap (16px vs email's 8px):**
   - **Cause:** Commit `33c6ae4` moved `<label for="...">` outside `.pw-field`, making `<label>` and `<div class="pw-field">` direct siblings in `.form` (`gap: 16px`), whereas wrapped labels (`名前`, `メールアドレス`) use `.form label{display:grid;gap:8px}`.
   - **Fix:** Added `.form label+.pw-field{margin-top:-8px}` (matching the existing `.field-hint{margin:-8px 0 0;...}` pattern), bringing the password label-to-input gap on both `/login` and `/register` to `8px` while preserving the `8px` `.pw-field`→`.field-hint` gap and `16px` inter-field/submit gaps.

Dark mode (`@media (prefers-color-scheme:dark)`) uses the unchanged `:root` tokens; zero comments and zero `!important` rules were added.

## Validation commands and results

1. `grep -nE '(/\*|\*/|//|!important)' app/static/base.css` -> 0 matches (`CLEAN: no comments or !important`).
2. `awk '{o+=gsub(/\{/,"&"); c+=gsub(/\}/,"&")} END {print "open=" o " close=" c}' app/static/base.css` -> `open=95 close=95`.
3. `curl -s http://127.0.0.1:8010/static/base.css | grep -n '::-ms-reveal'` -> line 74 `input[type="password"]::-ms-reveal{display:none}` served live.
4. `.venv/Scripts/python.exe -m unittest tests/test_chat_chrome.py` -> `Ran 5 tests in 0.376s — OK`.
5. `.venv/Scripts/python.exe tests/smoke_auth.py` -> `SCORE 10/10`.
6. `git show --stat HEAD` -> `app/static/base.css | 8 +++++---` (+5/-3).

## Residual risks and rollback

- `:has()` selector support: already used in `app/static/chat.css` (`.cam-btn:has(input:focus-visible)`) and supported in all current Edge, Chrome, Safari, and Firefox versions; older browsers without `:has()` would keep logged-out `.shell` as single-column block (safe for auth) while stacking `.side` on logged-in desktop.
- Live 1280x900 visual screenshot capture was not re-run in this lane; verify in the next screenshot sweep on `/login` and `/register` (light and dark, 1280x900 and 390x844).
- `docs/lanes/files-app-static-base-css-app-login-temp.md` is intentionally left untracked outside commit `14a5b9b`; parent decides whether to keep or remove it.
- Rollback: `git revert 14a5b9bfc07cf25470095e54e42710e7d2ed770d`.
