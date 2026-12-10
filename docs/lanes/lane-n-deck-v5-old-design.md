# Lane N: build v5 on the old deck's design

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Owner verdict: the OLD deck (`pptx/New folder/SnapAndTrack-midterm.pptx`) reads much better than our rebuild. It leads with a claim, not a section label. Match that stance and keep the eight required sections.

Read first:
- `C:/Users/minht/.pi/agent/skills/deck-craft/SKILL.md` — hard rules and banned patterns. Every rule in it is binding.
- The old deck: `mkdir -p /tmp/deck_old && unzip -q -o "pptx/New folder/SnapAndTrack-midterm.pptx" -d /tmp/deck_old`, then read `ppt/slides/slideN.xml`, `ppt/slideLayouts/`, `ppt/theme/theme1.xml`, and list `ppt/media`.

## What the old deck does that ours did not

- Headlines are claims: 「記録は、チャット1通に縮めました。」 not 「主な機能」.
- Big numbers carry the argument: 85,000円, 12回払い, 1通で合計.
- One thought per slide, eight slides, almost no bullet walls.
- Section numbers sit quietly as `02 ／ システムの目的`, not as a banner.
- A repeated footer wordmark anchors each slide.

Copy its palette, its section-number treatment, its footer, its slide rhythm.

## New material

- Real captures only: `documents/_extract/deck/src/chat.png`, `receipts.png`, `categories.png`, plus `documents/_extract/pages-view/account_desk.png` and `documents/_extract/pages-view/login_1280x900.png` when present.
- Cover: 卒業制作2 中間発表, Snap & Track, ＭＩＮ ＨＴＵＴ ＫＨＡＵＮＧ, K025C2068, date.
- All eight sections in order, each on at least one slide: 1 制作テーマ・システム名, 2 システムの目的, 3 主な利用者, 4 主な機能, 5 現在の進捗, 6 デモ, 7 現在の問題・課題, 8 今後の予定.
- Every progress claim carries one tag: 動作確認済み / 実装済み・未検証 / 未実装.
- 現在の問題・課題 names the biggest unresolved issue, its next test, and the pass condition.

## Build

- New script `pptx/build/rebuild-deck-v5.js`, copied from v4's script and edited.
- Output `pptx/New folder/SnapAndTrack-midterm-v5.pptx`.
- Previews: copy `pptx/build/render_slides.py` to `render_slides_v5.py`, point it at v5 and at `documents/_extract/deck-v5/`.

## Verify, paste the output

1. `node pptx/build/rebuild-deck-v5.js`
2. `./.venv/Scripts/python.exe pptx/build/render_slides_v5.py` — paste the printed list.
3. Per slide: heading, body lines, section covered — as a table.
4. Slide count, file size, and the number of body lines over 34 Japanese characters.
5. Name three things the old deck does that v5 now copies, and one thing you deliberately changed.

## Hard rules

No app code, templates, tests, or earlier decks. No new libraries. No git commands. No comments in code.
