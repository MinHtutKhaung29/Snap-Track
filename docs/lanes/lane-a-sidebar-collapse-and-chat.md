# Lane A: collapsible sidebar + chat page in her style

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

The category page already shows the target look. Copy that approach: her values, scoped inside one page wrapper, inline `<style>` in the template. Read `app/categories/templates/categories.html` first — it is the working reference. Also read the house rules at C:/Users/minht/.agents/skills/snap-track-shell/SKILL.md.

## Part 1 — sidebar can collapse

In `app/shared/templates/base.html`:

- Add a collapse control at the top of the sidebar (small button, chevron or bars icon, `aria-expanded`, `aria-controls`).
- Collapsed hides the labels, keeps the icons, and narrows the sidebar from its current width to about 76px; page content grows to fill the space.
- Remember the choice in `localStorage` under one key, applied before first paint so the sidebar does not flash open.
- Under 720px the sidebar stays hidden and the existing drawer button keeps working; the collapse button does nothing there.
- `tools/make_assets.py` generates `base.html`, so make the identical change inside that script's BASE string or a regenerate drops it.

## Part 2 — chat page in her style

Her chat screen, from `.pi/tmp/plan/pr10/index.html` and `.pi/tmp/plan/pr10/style.css` (read them):

- round avatar bubbles with a small role label under each (`S&T AI`, `YOU`)
- AI bubble: white, 18px radius, soft shadow, left aligned
- user bubble: deep teal `#4F7075`, white text, right aligned
- inside the AI bubble a row of small pill chips (for example `View category details`, `Check budget`, `View Chart`) as links
- composer: one big rounded pill holding the camera button, the input and the round teal send button
- a small muted footer line under the composer

Keep every working part exactly as is: form action, `#chat-form`, `[name="message"]`, `#send-btn`, `#thread`, `.msg`, `.thinking`, `data-busy`, the camera input `[name="photo"]`, the undo button. Only add classes and a scoped `<style>` block.

## Hard rules

Files you may touch: `app/shared/templates/base.html`, `tools/make_assets.py`, `app/chat/templates/chat.html`. No comments in code. No new files. No libraries. No git commands. Scope every new rule under a page wrapper class so nothing leaks.

## Verification, paste the output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8016`.
2. Log in as `demo@example.com` / `ui-test-password-1`.
3. Screenshot `/chat` at 1280x900 and 390x844 into `documents/_extract/pages/style/`, plus one with the sidebar collapsed and one open.
4. Report the sidebar width open and collapsed, in px, read from the browser.
5. Send one message and confirm the thread updates and the send button returns to idle.
6. Screenshot `/categories` and `/receipts` proving their look did not change.
7. Run `tests/test_chat_chrome.py` and `tests/test_categories_user_filter.py`.
8. Stop the server.

## Answer shape

Screenshot paths, the two px widths, the message test result, the test output, and one line on whether any other page changed.
