# Fix the 56px strip under the auth pages

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

The signed-out header is gone, but both auth pages still reserve space for it: `.auth-page{min-height:calc(100dvh - 56px)}`. The result is a 56px white strip along the bottom of the viewport, visible in `documents/_extract/pages-view/login-1280x900.png`.

## Do

1. In `app/login/templates/login.html` and `app/login/templates/register.html`, change that min-height to `100dvh`.
2. Re-sync the `LOGIN` and `REGISTER` string blocks in `tools/make_assets.py` to the new file contents. Never run the generator.

Three files, nothing else. No comments.

## Verify

- On `/login` and `/register` at 1280x900 and 390x844: print `window.innerHeight`, the computed height of `.auth-page`, and `document.documentElement.scrollHeight`. The page height must equal the viewport with no vertical scrollbar.
- Screenshot both pages at 1280x900 into `documents/_extract/pages-view/`.
- Run `tests/smoke_auth.py`.
- Confirm each `LOGIN`/`REGISTER` string still matches its template file line for line, paste the line counts.

## Answer shape

Two lines: what changed, and where the numbers live. Put the measurements in `docs/plans/2026-12-03-auth-strip.md`.
