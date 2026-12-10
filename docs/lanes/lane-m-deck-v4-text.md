# Lane M: rewrite the deck text so it does not read as AI slop

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Problem in the current deck (v3): several slides glue sentence fragments into run-on lines, and one slide's whole sentence became a heading. Evidence: `documents/_extract/deck/slide-02.png` and `slide-05.png`.

Rebuild as v4 with the same eight 中間発表 sections, same screenshots, better words.

## Rules that must hold on every slide

- One idea per bullet. Each bullet is a complete, short statement, 18-34 Japanese characters, and never a fragment such as 「私たちのグループは、」.
- At most three bullets per slide. If a slide needs more, split it.
- Heading is a short noun phrase, 6-16 characters, no sentence ending in 、 or 。
- Every claim carries one status tag: 動作確認済み / 実装済み・未検証 / 未実装. No promises phrased as done.
- No decoration: no emoji, no sparkle pills, no gradient backgrounds, no equal card grids. One accent colour, `#4F7075`, used only for the thing to notice.
- Left-aligned text, shared left edge with the heading; never centred body text.
- Body 24-28pt, heading 32-40pt, caption 18pt minimum. Japanese font stack: Yu Gothic, Meiryo, Noto Sans JP.
- Screenshots: one real capture per demo slide, cropped to the relevant area, no device frames, at most two annotations.
- Slide 7-9 demo sequence must read input → saved record → totals, with the expected result named in the heading.
- 現在の問題・課題 stays honest: photo recognition errors, no correction screen, AI availability and accuracy unconfirmed; each with the next test and its pass condition.

## Files and build

- Copy `pptx/build/rebuild-deck-v3.js` to `pptx/build/rebuild-deck-v4.js` and edit the copy.
- Output `pptx/New folder/SnapAndTrack-midterm-v4.pptx`. Do not overwrite v1, v2, v3.
- Then render slide images with the existing renderer pointed at v4: copy `pptx/build/render_slides.py` to `render_slides_v4.py`, change the deck path and the output folder to `documents/_extract/deck-v4/`. The renderer already handles images, escaping and section headings.
- Screenshot sources for the demo slides: `documents/_extract/deck/src/chat.png`, `receipts.png`, `categories.png`.

## Verify, paste the output

1. `node pptx/build/rebuild-deck-v4.js`
2. `./.venv/Scripts/python.exe pptx/build/render_slides_v4.py` — paste the list it prints.
3. Per slide, its heading and its bullets, read back from the deck XML, proving no fragment and no run-on line.
4. Paste the count of slides and any bullet longer than 34 characters.
5. Name the three slides that changed most and why.

## Hard rules

No app code, templates, tests, or the existing decks. No new libraries. No git commands. No comments in code.

## Answer shape

Per-slide heading and bullets, the over-long bullet count, the file paths, and one line on what still feels weak.
