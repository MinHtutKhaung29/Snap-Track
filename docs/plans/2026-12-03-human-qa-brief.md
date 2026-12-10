# Human click-through QA brief (2026-12-03)

Target: the app already running at http://127.0.0.1:8012. Do not start or stop any server, and do not touch port 8013.

Read-only lane. Never edit app code, templates, CSS, `MEMORY.md` or `DECISIONS.md`. Never run git commands.

Tools: Python Playwright from `.venv` (installed). Keep scripts and screenshots under `.pi/tmp/qa/`.

## Setup

1. Register a fresh account `qa-<timestamp>@example.com` with password `ui-test-password-1`.
2. Walk the app at phone 390x844 and desktop 1280x900.
3. Pages: `/`, `/login`, `/register`, `/chat`, `/receipts`, `/commitments`, `/categories`, plus the signed-out redirect for `/chat`.

## Click checklist

Click every interactive thing a person would click, one at a time:

- every sidebar/nav link, and on mobile open the drawer with the menu button, close it, then click each item
- chat: send button, camera/photo button, and Enter-to-send
- login and register: reveal-eye button, submit with empty fields, submit with a wrong password
- receipts, commitments and categories: every button, filter, tab, cancel and confirm that is visible
- any dark-mode or theme toggle, if one exists
- browser Back after one submit

For every click record: page, element text or aria-label, expected result, actual result, pass or fail, and the screenshot path. Screenshot before and after each state-changing click, full page.

## Must confirm

1. The header shows the camera logo image `/static/logo-small.png`, and the sidebar brand shows the same image. One screenshot each.
2. No console errors while walking: capture `page.on("console")` and `page.on("pageerror")`.
3. At 390px wide: nothing overlaps, nothing is cut off, no horizontal scrollbar.

## Answer shape

A pass/fail count, a numbered list of every real defect with a screenshot path, and the absolute path of the folder holding all screenshots. Never claim a pass without pasted evidence.
