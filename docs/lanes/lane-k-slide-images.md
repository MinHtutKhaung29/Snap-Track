# Lane K: slide images from the Japanese deck

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

The deck exists: `pptx/New folder/SnapAndTrack-midterm-v3.pptx` — 11 slides, Japanese, the eight 中間発表 sections, cover with the name and K025C2068. It was built by `pptx/build/rebuild-deck-v3.js`.

The owner needs to see the slides as pictures. PowerPoint rendering tools fail here, so make the pictures yourself.

## Goal

One PNG per slide at 1600x900, plus a contact sheet page, generated from the same slide data as the deck. No hand-copied text — if the preview can drift from the deck, the job is not done. Either
(a) refactor the build script so each slide is a plain data object, and both the pptx and the preview render from that object, or
(b) read the finished pptx and render its own text boxes and pictures.

Say which you chose and why.

## Files

You may create `pptx/build/preview.js`, `pptx/preview/` (HTML and PNGs) and `documents/_extract/deck/` (final PNGs). Do not edit app code, templates, tests, the existing decks, or the v2/v3 build scripts beyond copying.

## Output

- `documents/_extract/deck/slide-01.png` to `slide-11.png`, each 1600x900, whole slide in frame.
- `documents/_extract/deck/contact-sheet.html` — all slides in order, numbered, on one page.
- `documents/_extract/deck/README.md` — one line per slide: number, heading, screenshot it embeds.

## Verify, paste the output

1. The command that produced the PNGs.
2. `ls -l documents/_extract/deck/slide-*.png` — count and sizes.
3. Per slide, its heading read from the deck XML: `unzip -p "pptx/New folder/SnapAndTrack-midterm-v3.pptx" ppt/slides/slideN.xml | grep -o '<a:t>[^<]*</a:t>'`.
4. Prove each PNG is 1600x900 by reading the PNG header bytes, not by trusting the renderer.

## Hard rules

No comments in code. No git commands. No new libraries unless the preview truly cannot be made without one — say so if you add one.

## Answer shape

Method chosen, file count and sizes, per-slide heading list, and one line naming any slide you could not render.
