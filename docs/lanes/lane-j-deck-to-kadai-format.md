# Lane J: rebuild the deck to the kadai format, in Japanese

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Follow the format document exactly: `docs/plans/kadai-deck-structure.md` (read it first, it was extracted from the PDF page by page). It wins over any earlier deck decision.

Start from the working build script `pptx/build/rebuild-deck.js` (12 slides, validator passed). Copy it to `pptx/build/rebuild-deck-v3.js` and edit that copy.

## Output

`pptx/New folder/SnapAndTrack-midterm-v3.pptx`. Do not overwrite v1 or v2.

## Required shape

- Cover slide with the fields the format demands: 卒業制作2 中間発表, the system name Snap & Track, student name ＭＩＮ ＨＴＵＴ ＫＨＡＵＮＧ, student number K025C2068, and the date.
- Then the eight sections in the format's own order and wording:
  1．制作テーマ・システム名
  2．システムの目的
  3．主な利用者
  4．主な機能
  5．現在の進捗
  6．デモ
  7．現在の問題・課題
  8．今後の予定
- Japanese body text, short lines, one idea per slide. Section numbers as the PDF prints them. English is allowed only inside screenshots.
- The demo section shows input to output: the chat message 「今日 ランチ 850円」, then the saved record, then the category totals.
- 現在の問題・課題 must stay honest: photo recognition errors, no dedicated correction screen, AI availability and accuracy unconfirmed.
- Keep every slide inside 13.333 x 7.5 inches, body text 14pt or larger, captions 12pt or larger, margin at least 0.5 inch.

## Screenshots, all 2x

- `documents/_extract/pages/demo/demo_chat_desktop.png`
- `documents/_extract/pages/demo/demo_receipts_desktop.png`
- `documents/_extract/pages/demo/demo_commitments_desktop.png`
- `documents/_extract/category-views/D1_cards_desk.png`
- `documents/_extract/category-views/D2_chart_desk.png`
- `documents/_extract/pages/style/login_1280x900.png`

## Fix from v2

Slide 5 printed its caption twice and left a stray "5". Remove both. Check every slide for repeated text before finishing.

## Verify, paste the output

1. `node pptx/build/rebuild-deck-v3.js`
2. `PYTHONUTF8=1 python C:/Users/minht/.pi/agent/skills/pptx/scripts/office/validate.py "pptx/New folder/SnapAndTrack-midterm-v3.pptx"` — paste the result.
3. Unzip the deck to `/tmp/deckchk_v3` and paste, per slide, the first three `<a:t>` text runs, so the 8 sections and the cover fields are visible proof.
4. Paste the slide count and file size.
5. State which screenshots each slide uses.

## Hard rules

Do not touch app code, templates, tests, v1 or v2. No git commands. New scripts only under `pptx/build/`.

## Answer shape

Validator result, the per-slide text runs, slide count, file size, screenshot mapping, and one line naming anything in the format you could not satisfy.
