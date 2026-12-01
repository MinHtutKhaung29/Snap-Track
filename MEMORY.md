# MEMORY.md

## What This App Does
Snap & Track: an AI expense tracking assistant with chat and category budget management.

## Done So Far
- 2026-11-23: Added `AGENTS.md`, `.agents/` guard hooks, `MEMORY.md`, `DECISIONS.md`, and `.gitignore`.
- 2026-11-24: Redesigned layout with glassmorphism, removed search bar, new chat button, chat history, prompt chips, disclaimer, and code comments.
- 2026-11-24: Copied `.agents/` and guard files to workspace root to activate lifecycle hooks.
- 2026-11-26: Fixed character encoding corruption (mojibake) and syntax errors in `app.js` and `index.html`. Removed remaining comments and validated clean execution.
- 2026-11-30: Built vertical grouped bar chart in `支出グラフ` comparing income (budget) vs expenses, linked to `金額設定`, with an error prompt when no amount is set.
- 2026-11-30: Audited the Category page via headless Chrome screenshots (desktop + mobile) and upgraded its layout, SVG category icons, singular/plural labels, share progress bars, interactive filtering, and transaction list.
- 2026-11-30: Removed the bottom button rows from Expense Chart (Categories / Amount Settings / Ask AI for Saving Tips) and Amount Settings (Category breakdown / View Chart). 52/52 browser checks passed.
- 2026-11-30: Removed the last remaining footer button (Ask AI for details) from Categories. 53/53 browser checks passed.
- 2026-11-30: Mobile polish in `style.css`: Expense Chart now fits a 390px phone screen without horizontal scrolling; y-axis, bars, labels, and table shrink on small screens. 54/54 browser checks passed.
- 2026-12-01: Removed the four bottom quick-prompt chips (Check expenses, Budget left, Category breakdown, Saving Tips) from the Main Chat screen and their unused CSS. 55/55 browser checks passed.
- 2026-12-01: Uploaded the app files to GitHub repo `MinHtutKhaung29/Snap-Track` on feature branch `feat/upload-html-app`; `main` was not touched. PR link given for owner review.

## Next Steps
- Inspect and polish the remaining pages (Manual Entry, Expense Chart, Amount Settings, Chat) in browser screenshots as needed.
