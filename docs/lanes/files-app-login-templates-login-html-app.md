# Lane detail — Move password labels outside `.pw-field`

- Branch: `feat/ui-polish-from-friends` (unchanged, no push)
- Commit: `33c6ae43e2669962d3896e761b612a3025059af6` (`Move password labels outside the field wrapper`)
- Capability search: `flask jinja html password form label` — no matching capability found.

## Changes

No CSS or JS changes. Only the two assigned templates were modified and committed:

- `app/login/templates/login.html`: moved `<label for="login-password">パスワード</label>` immediately before `<div class="pw-field">`, keeping `<input id="login-password" type="password" name="password" required autocomplete="current-password">` followed by `<button type="button" class="pw-toggle" ... data-pw="login-password">` inside `.pw-field`.
- `app/login/templates/register.html`: moved `<label for="register-password">パスワード</label>` and `<label for="register-password-confirm">パスワード（確認）</label>` immediately before their respective `<div class="pw-field">` wrappers, keeping all input attributes, Japanese labels/placeholders, `id`, `for`, and `data-pw` attributes identical.

## Checks run

1. `grep -c 'type="password"' app/login/templates/login.html app/login/templates/register.html`
   - Output:
     - `app/login/templates/login.html:1`
     - `app/login/templates/register.html:2`
2. `git diff -U0 -- app/login/templates | grep -E '^-.*(csrf_token|action=|method=)'` (pre-commit and against `HEAD~1..HEAD`)
   - Output: empty (0 matching lines).
3. `grep -nE 'for=|id=|data-pw=' app/login/templates/login.html app/login/templates/register.html`
   - Verified 1:1 matching across all three fields:
     - `login-password` (`for`, `id`, `data-pw`)
     - `register-password` (`for`, `id`, `data-pw`)
     - `register-password-confirm` (`for`, `id`, `data-pw`)
4. `git show --stat HEAD`
   - Confirmed only `app/login/templates/login.html` (+2/-1) and `app/login/templates/register.html` (+4/-2) were committed.

## Risks and rollback

- Because `.form` uses `display:grid; gap:16px`, separating `<label>` and `<div class="pw-field">` into sibling grid items introduces the form's 16px grid gap between the label text and the password input (whereas wrapped `<label>` elements use `.form label { gap: 8px }`). No CSS changes were permitted in this lane; parent can adjust spacing in CSS separately if desired.
- `docs/lanes/files-app-login-templates-login-html-app.md` is intentionally left untracked outside commit `33c6ae4`; parent decides whether to commit or remove it.
- Rollback: `git revert 33c6ae43e2669962d3896e761b612a3025059af6`.
