# Lane detail — Mark the three auth fixes as done

- Branch: `feat/ui-polish-from-friends` (local only, no push)
- Commit under test: `8ed9a99d16da2a5e86dd0b16cc2adfd20e57fbaf` (`Polish eye icon, disabled button and Back state`)
- Capability search: `update project memory decisions log` — no matching skill found (only `contact_supervisor` plus unrelated skills).
- Assigned files: `MEMORY.md`, `DECISIONS.md` (committed together; `docs/lanes/notes-done.md` left untracked alongside the other lane logs).

## Sources verified

- `MEMORY.md` (open-items bullet under `Next Steps` and the `2026-12-03` entry under `Done So Far`)
- `DECISIONS.md` (header rule "Never edit or delete old entries"; no prior entry modified)
- `git show --stat 8ed9a99` — 4 files: `app/login/templates/login.html`, `app/login/templates/register.html`, `app/static/auth.js`, `app/static/base.css`
- `git show 8ed9a99 -- app/static/auth.js app/static/base.css` — `pageshow` handler clears the spinner and re-enables the button on bfcache restore; `.form > button[type="submit"]:disabled{opacity:.6;cursor:not-allowed}`; `.pw-toggle[aria-pressed="true"]` swaps the two eye glyphs
- `C:/Users/user/.pi/tmp/ui-qa3/bfcache_exact.json` — `stateBeforeLeave`: `disabled: true`, `hasSpinner: true`, `opacity: "0.6"`, `cursor: "not-allowed"`; after restore `persisted: true`, `disabledAfter: false`, `hasSpinnerAfter: false`
- `C:/Users/user/.pi/tmp/ui-qa3/report_v8.json`, `results.json`, `results5.json` — disabled/in-flight states per theme and repeated `pageshow` records all `disabled: false`, `spinner: 0`
- `C:/Users/user/.pi/tmp/ui-qa3` screenshots — eye triplets (`*-eye-1-before`, `-2-revealed`, `-3-back`) for login and register, light and dark, desktop and mobile, plus `eye-before/eye-after/eye-restore`

## Updates recorded

- `MEMORY.md`: added one short `2026-12-03` "Three auth items closed" bullet under `Done So Far`, and rewrote the open-items sentence under `Next Steps` to keep the local-branch status while recording the three items as done in `8ed9a99`.
- `DECISIONS.md`: appended one new `2026-12-03` entry in short `What / Why / Files` form covering the three fixes and the real-browser verification with the `ui-qa3` evidence path. No old entry edited or deleted; both `2026-12-03` entries above it are unchanged.

## Checks and rollback

- `git status --short` inspected before and after: no staged files, no unrelated tracked file modified, new lane log untracked as expected.
- `git show --stat HEAD` after commit to confirm only the two brain files changed.
- Rollback: `git revert <sha>` of the commit recorded in the handoff.
