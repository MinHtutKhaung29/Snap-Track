# Lane C: login and register pages in her style

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Her auth screens are the target. Read them first, local copies, no network:
- `.pi/tmp/plan/pr11/login.html`
- `.pi/tmp/plan/pr11/signup.html`
- `.pi/tmp/plan/pr11/style.css` (auth rules only)

Working reference for our approach (scoped inline `<style>`, her values, our markup hooks): `app/categories/templates/categories.html`.

Also read the house rules: C:/Users/minht/.agents/skills/snap-track-shell/SKILL.md.

## What to change

`app/login/templates/login.html` and `app/login/templates/register.html`, plus `tools/make_assets.py` (it generates those two templates — change the generator's strings to match, or a regenerate reverts your work).

Bring her look: the soft gradient backdrop, the white rounded card floating in the middle, pill inputs with light borders, one full-width deep-teal submit button with a soft shadow, muted helper text under it, and the eye toggle kept on the password field. Use her palette `#4F7075`, her radii and her spacing.

## Kill nothing

Keep every hook: form method and action, `input[name="email"]`, `[name="password"]`, `[name="password_confirm"]`, `[name="name"]`, the `.form button[type="submit"]`, the reveal-eye button and `auth.js` behaviour, the error message block, the error text keys, and the link between login and register. Keep the `h1.hdr-title` heading the shell provides.

## Hard rules

Only those three files. No comments in code. No new files. No libraries. No git commands. Scope all new rules under a page wrapper class.

## Verification, paste the output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8018`.
2. Signed out, screenshot `/login` and `/register` at 1280x900 and 390x844 into `documents/_extract/pages/style/`.
3. Click the eye button and print the password field `type` before and after. Submit empty and print the error text that appears.
4. Log in as `demo@example.com` / `ui-test-password-1` and confirm it lands on `/chat`.
5. Screenshot `/chat` proving the shell did not change.
6. Run `tests/test_chat_chrome.py` and `tests/test_categories_user_filter.py`.
7. Stop the server.

## Answer shape

Screenshot paths, the password type pair, the error text, the login result, the test output, and one line on whether anything outside the two auth pages changed.
