# Lane I: read the kadai PDF and give the deck its required structure

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Source document (read it in place, never move or overwrite it):
`pptx/ＭＩＮ ＨＴＵＴ ＫＨＡＵＮＧ K025C2068 - 卒業制作2　中間発表フォーマット.pdf`

Use the pdf-read skill: C:/Users/minht/.pi/agent/skills/pdf-read/SKILL.md. Follow it exactly — probe text length per page first; if the text layer is thin or the Japanese is garbled, render pages at scale 2.0 and read the images. Inline `python -c` is blocked here: write a script file under `.pi/tmp/pdf/` and run it.

## Deliverable

`docs/plans/kadai-deck-structure.md` containing:

1. The document's own section list, in order, with the Japanese heading text exactly as printed, plus an English gloss for each.
2. Per section: how many slides it implies, what belongs on it, and any stated rules (page count, fonts, cover fields, footer, file naming, deadline).
3. A mapping table from each required section to what we already have — screenshot, text, or nothing — so gaps are visible.
4. Cover requirements: title, student name, student number, course, date, anything else the format demands.
5. Anything forbidden or marked as a deduction.

Plain English around verbatim Japanese. Do not touch app code, templates, tests or the deck.

## Answer shape

The doc path, the section list as one line, and one line naming the biggest gap between the format and the deck we have today.
