# Lane C — remove the clickable prompt chips and in-card links

Sole writer in your own worktree. Repo base: `feat/p6-chat-only-control` at `4c82d89`. No comments in code. Commit when green.

Owner rule: chat is the only control; cards are records; only 元に戻す stays. The quick example chips are buttons that fill the composer, so they go too. Examples may stay as plain text, or disappear; no clickable element.

## Changes

- `app/chat/templates/chat.html`: remove the example chip buttons and their `data-fill` click handler. Leave a short passive line if an empty chat needs guidance. Keep the composer, camera form, send button, retry button, undo forms, nav.
- `app/chat/templates/_msg.html`: rename the saved card's undo button `取り消す` → `元に戻す`. Do not change any other behavior.
- `app/static/chat.css` and `tools/make_chat_assets.py`: remove chip-only styles and regenerated rules. Keep the rest.
- No in-card navigation links exist in `_msg.html`; if any appears, remove it (the global tabs stay).

## Verify

Render `/chat` (signed-in fixture) and assert the served HTML has no `data-fill`, no chip buttons, and no `<button>` inside a record card except the undo form. Assert the composer, camera input, send button and retry button still render. Run a quick template smoke: `tests/test_gate.py` must still pass 72/72.

## Do not touch

`app/chat/service.py`, `app/chat/tools.py`, `app/chat/routes.py`, commitments, receipts, UI suites, report tools.

## Return

Three short lines: what changed, test numbers, commit sha.
