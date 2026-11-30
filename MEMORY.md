# MEMORY.md

## What This App Does
Snap-Track: an app that tracks your expenses by taking a photo.

## Done So Far
- 2026-11-23: Added `AGENTS.md`, `.agents/` guard hooks, `MEMORY.md`, `DECISIONS.md`, and `.gitignore`.
- 2026-11-23: Extracted and integrated the S&T Camera character as the official brand logo. Removed the Muse mascot as requested.
- 2026-11-23: Created Category Hub page (`category.html`) with 5 core feature cards (レシート撮影、支出履歴、手動登録、支出グラフ、金額設定) and preview modal.
- 2026-11-24: Transformed `category.html` into a full-screen application dashboard with sticky navigation bar, monthly budget stats, and wide responsive category cards.
- 2026-11-24: Implemented soft neumorphic UI (sage green, embossed cards, circular S&T mascot badge, live clock, widgets) across `index.html` (pre-login landing) and `login.html` (sign-in) matching user's reference image.
- 2026-11-24: Built full Money Tracking explanation homepage website (`index.html`) featuring interactive app preview mockup, core value propositions (OCR, budget, charts), 3-step guide, and category showcases in the soft neumorphic aesthetic.
- 2026-11-30: Refactored and aligned `index.html` and `style.css` positioning: corrected avatar badge overlap on phone mockup, balanced widget grid symmetry, equalized card heights, created clean 5-column category preview on desktop, and improved responsive behavior across all device widths.
- 2026-11-30: Upgraded `login.html` into a full desktop webpage matching `index.html` (sticky pill navbar, 2-column layout with info cards + neumorphic sign-in frame, footer) and fixed form validation wrapper selectors in `script.js`.

## Next Steps
- Build dedicated feature folders (e.g. `receipt-scan/`, `expense-history/`, `manual-entry/`, `expense-charts/`, `budget-settings/`) starting with the feature the user chooses.
