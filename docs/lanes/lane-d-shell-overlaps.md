# Lane D: fix the shell overlaps on the chat screen

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Look at the current screenshot `docs/reports/ours-chat.png`. Three things are wrong and they are all in the shell:

1. The page title bar (`header.hdr`, 56px tall, `position:sticky`) sits on top of the chat thread — the newest bubble is clipped underneath it. The scrolling content needs the header's height kept clear, and the composer must not slide under it either.
2. The sidebar starts about 240px down the page instead of at the top, so a grey band appears above it.
3. The collapse button (`‹`, `aria-controls="side"`) floats above the sidebar, outside its rounded box. It belongs inside the sidebar header row, aligned right of the brand, and centred when the sidebar is collapsed.

Files: `app/shared/templates/base.html` and `app/chat/templates/chat.html` only. Do not touch `tools/make_assets.py`, do not touch any `.css` file (plain CSS writes are blocked here) — put the fixes in the inline `<style>` blocks already present in those templates.

Keep working: the drawer on phone, `aria-expanded` on the menu and collapse buttons, the persisted collapsed state, `#chat-form`, `#thread`, `.msg`, `#send-btn`, `[name="message"]`, `data-busy`.

Read the house rules first: C:/Users/minht/.agents/skills/snap-track-shell/SKILL.md. The desktop sidebar is 248px and collapses to 76px; the phone drawer is `min(84vw,288px)`.

## Verification, paste the output

1. Start `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8019`.
2. Log in as `demo@example.com` / `ui-test-password-1`.
3. At 1280x900 and at 390x844 measure and print: the header bottom, the first bubble top, the sidebar top, and `document.documentElement.scrollWidth`.
4. Screenshot `/chat` at both sizes into `documents/_extract/pages/style/`, one open and one with the sidebar collapsed.
5. Scroll the thread to the bottom and screenshot again, so the composer and the last bubble are both visible.
6. Run `tests/test_chat_chrome.py`.
7. Stop the server.

## Answer shape

The four numbers per size, the screenshot paths, the test output, and one line listing every other page you touched (it should be none).
