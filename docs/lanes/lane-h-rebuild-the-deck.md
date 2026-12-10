# Lane H: rebuild the PowerPoint deck with current screens

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Owner's verdict on the current deck: old pictures, pages missing, style and text not good. Rebuild it.

## Read first, in this order

1. `pptx/New folder/requirements.md` — what the deck must contain
2. `pptx/New folder/design-rules.md` — the house look for slides
3. `pptx/New folder/audit-all8.md` and `qa.txt` — what was already found wrong
4. The pptx skill: C:/Users/minht/.pi/agent/skills/pptx/SKILL.md

Follow those documents over your own taste. Where they disagree with this brief, the documents win.

## Build

- Use `pptxgenjs` with `pptx.layout = 'LAYOUT_WIDE'` (13.3 x 7.5). Hex colours without `#`. One `new pptxgen()` for the output file.
- Output: `pptx/New folder/SnapAndTrack-midterm-v2.pptx`. Do not overwrite the existing `SnapAndTrack-midterm.pptx`.
- Every app screen gets its own slide with a screenshot plus a short caption in plain English. Cover every page: login, register, chat, 写真, 支払い予定, カテゴリ cards, カテゴリ chart.
- Use these fresh screenshots, all 2x:
  - `documents/_extract/pages/demo/demo_chat_desktop.png`
  - `documents/_extract/pages/demo/demo_receipts_desktop.png`
  - `documents/_extract/pages/demo/demo_commitments_desktop.png`
  - `documents/_extract/category-views/D1_cards_desk.png`
  - `documents/_extract/category-views/D2_chart_desk.png`
  - `documents/_extract/pages/style/login_1280x900.png`
  - `documents/_extract/pages/style/register_1280x900.png`
- Phone screens may be added beside desktop ones on the same slide (`documents/_extract/pages/demo/demo_*_phone.png`).
- Text rules from design-rules.md: short lines, no walls of text, one idea per slide, readable sizes (body 14pt or more, captions 12pt or more).
- Do not include a screenshot that still shows a broken layout. If one is broken, say so in your report instead of shipping it.

## Verify, paste the output

1. `node -e "require('pptxgenjs')"` — if it fails, `npm install pptxgenjs` once in the repo root and say so.
2. After writing the deck, run the skill's validator: `python C:/Users/minht/.pi/agent/skills/pptx/scripts/office/validate.py "pptx/New folder/SnapAndTrack-midterm-v2.pptx"`. Paste the result.
3. Render thumbnails with `python C:/Users/minht/.pi/agent/skills/pptx/scripts/thumbnail.py "pptx/New folder/SnapAndTrack-midterm-v2.pptx" v2` and paste the grid path.
4. List every slide number with its title and the image file it uses, so a missing page is obvious.
5. Report the final file size and slide count.

## Hard rules

Do not edit app code, templates, CSS or tests. Do not run git commands. Do not delete the old deck. Keep every new script under `pptx/build/` inside the repo.

## Answer shape

Validator output, thumbnail path, the slide-by-slide list, slide count, file size, and one line naming any screen you could not include and why.
