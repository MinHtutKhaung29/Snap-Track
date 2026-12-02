# Lane detail — Polish eye icon, disabled button and Back state

- Branch: `feat/ui-polish-from-friends` (local only, no push)
- Commit: `8ed9a99d16da2a5e86dd0b16cc2adfd20e57fbaf` (`Polish eye icon, disabled button and Back state`)
- Capability search: `password eye icon button UI polish` — no matching capability found; read `C:/Users/user/.agents/skills/make-interfaces-feel-better/SKILL.md` directly as instructed and followed its icon-swap rule (swap two icons with opacity/scale/blur cross-fade and explicit `transition-property`, never morph one or use `transition: all`).
- Dispatch contract (`C:/Users/user/.pi/agent/skills/routing-delegation/SKILL.md`): runtime computes Step Zero as advisory guidance, the parent owns classification, permissions, integration, and acceptance, and a Builder executes one bounded implementation as sole writer for its checkout without overriding safety gates.

## Changes (`app/login/templates/login.html`, `app/login/templates/register.html`, `app/static/base.css`, `app/static/auth.js`)

1. **Password eye icon swap (`login.html`, `register.html`, `base.css`):**
   - Added a second, slashed-eye SVG wrapped in `<span class="eye-off" hidden>` inside all three `.pw-toggle` buttons (`login-password`, `register-password`, `register-password-confirm`), keeping the open eye SVG and every `for`, `id`, `data-pw`, and `csrf_token` attribute unchanged.
   - Stacked `.pw-toggle > svg` and `.pw-toggle .eye-off` on `grid-area: 1/1` in `app/static/base.css` with explicit `transition-property: opacity,transform,filter,visibility` (150ms `ease-out`) and `@media (prefers-reduced-motion:reduce)` transition disable; `.pw-toggle[aria-pressed="true"]` hides the open eye (`opacity: 0; visibility: hidden; transform: scale(.8); filter: blur(2px)`) and shows `.eye-off` (`opacity: 1; visibility: visible; transform: scale(1); filter: blur(0)`), with HTML `hidden` as no-CSS fallback.

2. **Greyed-out disabled auth submit button (`base.css`):**
   - Added `.form > button[type="submit"]:disabled{opacity:.6;cursor:not-allowed}` so only the `/login` and `/register` submit buttons dim and show `not-allowed` while disabled, leaving every other button on the site untouched.

3. **Browser Back bfcache recovery (`auth.js`):**
   - Added a `window.addEventListener("pageshow", ...)` handler that checks `event.persisted`, removes any `.btn-spinner` (plus the single `" "` text node prepended by `submitBtn.append(" ", spinner)`) inside `form button[type="submit"]`, and sets `btn.disabled = false`.

Zero comments and zero `!important` rules in all four touched files.

## Validation commands and results

1. `node --check app/static/auth.js` -> exit 0 (valid syntax).
2. `grep -nE '(/\*|\*/|//|<!--|-->|!important|transition\s*:\s*all)' app/static/base.css app/static/auth.js app/login/templates/login.html app/login/templates/register.html` -> exit 1 (0 matches).
3. `awk '{o+=gsub(/\{/,"&"); c+=gsub(/\}/,"&")} END {print "css_braces open=" o " close=" c}' app/static/base.css` -> `css_braces open=102 close=102`.
4. `curl -s http://127.0.0.1:8010/login | grep -n 'eye-off'` (1 match), `/register` (2 matches), `/static/base.css` (`:disabled` and `.eye-off` rules served live), `/static/auth.js` (`pageshow` listener served live).
5. `.venv/Scripts/python.exe -m unittest tests/test_chat_chrome.py` -> `Ran 5 tests in 0.238s — OK`.
6. `.venv/Scripts/python.exe tests/smoke_auth.py` -> `SCORE 10/10`.
7. `git show --stat HEAD` -> 4 files changed, 28 insertions(+), 4 deletions(-).

## Residual risks and rollback

- Live headless browser bfcache Back-navigation and visual screenshot verification of the icon swap cross-fade and disabled button opacity were not re-run in this lane; verify in the next browser QA sweep on `/login` and `/register` (light and dark).
- `docs/lanes/leftovers.md` is intentionally left untracked outside commit `8ed9a99`, matching the other lane logs in `docs/lanes/`.
- Rollback: `git revert 8ed9a99d16da2a5e86dd0b16cc2adfd20e57fbaf`.
