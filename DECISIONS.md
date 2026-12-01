# DECISIONS.md

> Simple log for the repo owner. Never edit or delete old entries.

---

### 2026-11-23 — Initial Rules & Safety Setup
- **What:** Added `AGENTS.md`, safety hooks, memory, and `.gitignore`
- **Why:** Keep code simple, protect `main`, remember past work, and teach GitHub step by step
- **Files:**
  - `AGENTS.md` — main rules
  - `.agents/hooks.json` — hook config
  - `.agents/guard.js` — blocks bad edits/pushes & reminds long chats
  - `MEMORY.md` — agent memory across days
  - `DECISIONS.md` — this log
  - `.gitignore` — blocks uploading secrets & junk

### 2026-11-23 — Branch Protection & Auto-Install Tools
- **What:** Protected `main` on GitHub and added auto-install rule for Git + Node.js
- **Why:** Block collaborators from pushing directly to `main`, and let the agent install missing tools for beginners
- **Files:**
  - `AGENTS.md` — added Git + Node.js check/auto-install step
  - `DECISIONS.md` — logged this update

### 2026-11-23 — Define When to Upload to GitHub
- **What:** Added **When to upload** rule to `AGENTS.md`
- **Why:** Prevent pushing broken/untested code or pushing without user confirmation
- **Files:**
  - `AGENTS.md` — added upload trigger rule
  - `DECISIONS.md` — logged this update


### 2026-11-24 — Clean Chat & Sidebar UI per User Request
- **What:** Removed Search bar, new chat button, chat history, prompt chips, and bottom disclaimer. Removed all comments in code files.
- **Why:** Simplify user interface and strictly follow AGENTS.md zero-comment rule.
- **Files:**
  - `index.html` — simplified sidebar and chat input area, stripped comments
  - `style.css` — stripped comments
  - `app.js` — stripped comments
  - `Snap-Track/MEMORY.md` — updated current progress
  - `Snap-Track/DECISIONS.md` — logged this update

### 2026-11-24 — Move Hooks and Guidelines to Workspace Root
- **What:** Copied `.agents/`, `AGENTS.md`, `MEMORY.md`, and `DECISIONS.md` to workspace root.
- **Why:** Antigravity discovers `.agents/` at the root folder so hooks and guard scripts run properly.
- **Files:**
  - `.agents/hooks.json` — hook configuration
  - `.agents/guard.js` — guard script
  - `AGENTS.md` — rules at root
  - `MEMORY.md` — updated memory
  - `DECISIONS.md` — logged this update

### 2026-11-26 — Fix Syntax Errors & Character Encoding
- **What:** Fixed JavaScript syntax errors and restored corrupted characters (mojibake) in `app.js` and `index.html`. Cleaned remaining comments.
- **Why:** Resolve broken app execution and restore proper Japanese text while strictly obeying the no-comments rule.
- **Files:**
  - `app.js` — restored clean code, fixed syntax error, removed comments
  - `index.html` — fixed character encoding, removed search bar/new chat/history/chips cleanly
  - `MEMORY.md` — updated current progress
  - `DECISIONS.md` — logged this update

### 2026-11-26 — Category Arrow Toggle + Remove Receipt Camera Screen
- **What:** Made the sidebar arrow show/hide the カテゴリ別管理 submenu (▼ shows, ▲ hides). Deleted the レシートを撮影 screen (`view-camera`) from HTML, JS, and CSS. Made the previously dead submenu buttons (支出履歴/手動登録/etc.) actually switch views.
- **Why:** User asked for arrow-based open/close of category items and wanted the receipt shooting screen gone. Submenu buttons had no click handler, so the shown items did nothing.
- **Files:**
  - `index.html` — removed `view-camera` section, updated welcome text
  - `app.js` — removed camera code and `camera` from valid views, bound click handler via `[data-view]`, added arrow toggle with `stopPropagation`
  - `style.css` — removed scan/receipt styles, bigger arrow hit area
  - `MEMORY.md` — updated current progress
  - `DECISIONS.md` — logged this update

### 2026-11-26 — Rebuild Manual Entry Screen (photo layout, light theme)
- **What:** Rebuilt 手動登録 to follow the reference photo's order: big ¥ amount field, then カテゴリ → 日付 → 内容 rows. Dropped the "なし" row. Kept the light white/teal theme and normal inputs instead of the photo's dark theme, income tab, and calculator pad. Added a real date field (defaults to today) that is saved with the expense and shown in the history list.
- **Why:** User wanted the manual screen laid out like the photo but in the app's existing light design, and explicitly did not want the bottom "なし" row.
- **Files:**
  - `index.html` — new manual form markup (amount row + row list)
  - `style.css` — added `.amount-entry-row`, `.input-row-list`, `.input-row` styles, `.expense-date`
  - `app.js` — `todayString()`/`setDefaultDate()`, save `date` on submit and quick-add, show date in history, seed expenses got dates
  - `MEMORY.md` — updated current progress
  - `DECISIONS.md` — logged this update

### 2026-11-26 — Remove Sidebar ✕ Button
- **What:** Deleted the ✕ button beside "Snap & Track" in the sidebar top.
- **Why:** User asked to remove it. Mobile users can still close the sidebar by tapping the dimmed area or the hamburger button.
- **Files:**
  - `index.html` — removed the button
  - `app.js` — removed `sidebarCloseBtn` listener
  - `style.css` — removed `.sidebar-close-btn` styles
  - `MEMORY.md` — updated current progress
  - `DECISIONS.md` — logged this update

### 2026-11-26 — Remove Expense History Screen
- **What:** Deleted the 支出履歴一覧 screen: the view, the sidebar submenu item, the カテゴリ quick-nav tile, every button that linked to it, the list rendering in `updateSummaryViews`, and its CSS. Registering an expense now stays on the 手動登録 screen instead of jumping to history (user's choice).
- **Why:** User asked to remove the history screen and chose "stay on the manual screen after registering".
- **Files:**
  - `index.html` — removed `view-history`, submenu item, quick-nav tile; manual header button now goes to カテゴリ
  - `app.js` — dropped `history` from valid views, removed history rendering, submit no longer switches view, chat buttons re-pointed to カテゴリ
  - `style.css` — removed `.expense-list-container` and `.expense-date`
  - `MEMORY.md` — updated current progress
  - `DECISIONS.md` — logged this update

### 2026-11-30 — Vertical Bar Chart & Budget Link
- **What:** Added a vertical grouped bar chart in `支出グラフ` comparing income (`金額設定`) and expenses, and added an error box (`金額設定をしてください`) when no budget is set.
- **Why:** Let users compare income and expenses visually like the reference bar charts and ensure `金額設定` is filled in first.
- **Files:**
  - `index.html` — added graph error box, summary cards, and updated budget form defaults
  - `style.css` — added vertical grouped bar chart and error box styles
  - `app.js` — linked `monthlyBudget` state (`0` by default) to the graph and budget views
  - `MEMORY.md` — updated progress
  - `DECISIONS.md` — logged this update

### 2026-11-30 — Fix Bar Chart Scale + Blank View Switch
- **What:** Made bars, y-axis labels, and grid lines use the same 204px scale (income bar now lands exactly on its tick), positioned y-axis labels by percentage instead of `space-between`, clipped grid lines to the plot area, and removed `history`/`camera` from valid views so dead buttons can no longer blank the screen. Manual expense registration now stays on 手動登録 as already decided.
- **Why:** Measured in headless Chrome: the income bar topped out at 300px while the 50,000 tick sat at 286px, so bars never lined up with the scale. `switchView("history")` targeted a deleted view and hid every screen.
- **Files:**
  - `app.js` — bar height `190` → `204`, y-axis label positions, `validViews` list, removed `switchView("history")` after manual submit
  - `style.css` — `.vchart-yaxis` absolute tick labels, `.vchart-plot` background clipped to content box
  - `MEMORY.md` — updated progress
  - `DECISIONS.md` — logged this update

### 2026-11-30 — Bugs Found by Real Browser Testing
- **What:** Real click-and-type testing in headless Chrome found two bugs: saving ¥50,000 was impossible because `min="1" step="100"` only accepts 1, 101, 201...; and `.inner-view-scroll { display: flex }` overrode `.app-view { display: none }`, so the manual, category, chart, budget, and account screens were all rendered at once in one long scroll. Both fixed. Added checks that only one view is actually visible.
- **Why:** Class-based checks alone looked fine; only computed styles and real form submission exposed the problems.
- **Files:**
  - `index.html` — budget input now `step="1"`
  - `style.css` — removed `display: flex` from `.inner-view-scroll`
  - browser test script kept outside the repo in the session temp folder (42 checks)

### 2026-11-30 — Full English UI Translation
- **What:** Translated every visible Japanese string in `index.html` and `app.js` to English: navigation, chat prompts and AI replies, category names and data keys, chart labels, error box ("Please set your amount"), alerts, and account settings. Set `lang="en"`. Left `AGENTS.md` and old log entries untouched as required by the rules.
- **Why:** User asked to change all Japanese to English.
- **Files:**
  - `index.html` — English UI text and quick prompts
  - `app.js` — English replies, category keys, chart labels, and alerts
  - `MEMORY.md` — updated progress
  - `DECISIONS.md` — logged this update

### 2026-11-30 — Per-Month Budgets and Month Prompt
- **What:** Budgets are stored per month (`budgets` keyed `YYYY-MM`) and Amount Settings has an all-English month dropdown. Expenses now store a date (the manual date field is finally used). The chart renders all 12 calendar months from real data, stays visible when the current month has no budget, and shows "Please set your amount for [Month]" with a Set Amount button that preselects that month. Past months keep their bars even after a new month starts.
- **Why:** User asked that a March setting stay visible in the chart, and that when April arrives without a setting the chart still shows but asks for April's amount.
- **Files:**
  - `index.html` — month select with English names, dynamic chart message
  - `app.js` — per-month budgets, dated expenses, always-rendered chart, month-aware budget view
  - `MEMORY.md` — updated progress
  - `DECISIONS.md` — logged this update
  - 49/49 real-browser click-and-type checks passed

### 2026-11-30 — Remove Sidebar Dropdown Under Categories
- **What:** Deleted the `category-submenu` block (Add Manually / Expense Chart / Amount Settings) and the accordion arrow from the sidebar, plus their CSS and the `.subnav-item` selectors in JS. The Categories screen already contains Add Manually, Expense Chart, and Set Monthly Budget buttons. Browser test navigation now goes through that screen.
- **Why:** User said the dropdown is unnecessary because clicking Categories already shows every item.
- **Files:**
  - `index.html` — Categories is now a plain nav button
  - `style.css` — removed accordion/submenu/subnav styles
  - `app.js` — nav binding now targets `.nav-item` only
  - `MEMORY.md` — updated progress
  - `DECISIONS.md` — logged this update
  - 50/50 real-browser click-and-type checks passed

### 2026-11-30 — Category Page Browser Audit & Pro Polish
- **What:** Inspected desktop and mobile screenshots of the Category page and updated the header AI icon, 3-card quick actions (`Add Manually`, `Expense Chart`, `Amount Settings`), SVG category icons, singular/plural `expense`/`expenses` labels, share progress bars, interactive category filter pills, and transaction list with delete support.
- **Why:** Fix visual inconsistencies (raw OS emojis, share icon on AI Chat button, `"1 expenses"` grammar, missing transaction list, stacked mobile cards, mobile scrollbar edge) and bring the Category page to a clean, pro-level state.
- **Files:**
  - `index.html` — updated header AI button icon and Category Manager markup
  - `style.css` — added responsive 3-button quick nav, 4-col/2-col category grid, progress bars, transaction list, and clean scrollbar/mobile rules
  - `app.js` — added SVG icons, category filtering (`toggleCategoryFilter`), item deletion (`deleteExpense`), and fixed `scanConfirmForm` route
  - `MEMORY.md` — updated progress
  - `DECISIONS.md` — logged this update

### 2026-11-30 — Remove Bottom Footer Buttons
- **What:** Deleted the bottom `.view-action-footer` rows from Expense Chart (Categories / Amount Settings / Ask AI for Saving Tips) and Amount Settings (Category breakdown / View Chart). Footers on Categories and Account were kept. Browser test navigation now uses the three quick-action buttons on the Categories screen.
- **Why:** User asked to remove those two bottom button rows.
- **Files:**
  - `index.html` — removed the two footer blocks
  - browser test script in the session temp folder — navigation updated
  - `MEMORY.md` — updated progress
  - `DECISIONS.md` — logged this update
  - 52/52 real-browser click-and-type checks passed

### 2026-11-30 — Remove Last Categories Footer Button
- **What:** Deleted the only remaining `.view-action-footer` on the Categories screen (`Ask AI for details`). All inner screens now end with their own content; only Account keeps a footer button.
- **Why:** User asked to remove that button too.
- **Files:**
  - `index.html` — removed the Categories footer block
  - browser test script in the session temp folder — added a check that the footer is gone
  - `MEMORY.md` — updated progress
  - `DECISIONS.md` — logged this update
  - 53/53 real-browser click-and-type checks passed

### 2026-11-30 — Mobile Fit for Expense Chart
- **What:** Added `@media (max-width: 768px)` chart rules: removed the 580px minimum width, narrowed bars and the y-axis, hid per-bar value labels, and shrank month labels and the data table. The chart and its table now fit a 390px phone screen with no horizontal scrolling.
- **Why:** User asked to adapt the finished website for mobile using the existing page, without creating new files or folders. The desktop layout was already responsive; only the chart overflowed.
- **Files:**
  - `style.css` — mobile chart rules only
  - browser test script in the session temp folder — added a no-horizontal-scroll check
  - `MEMORY.md` — updated progress
  - `DECISIONS.md` — logged this update
  - 54/54 real-browser click-and-type checks passed

### 2026-12-01 — Remove Main Chat Bottom Chips
- **What:** Deleted the `.chat-chips-row` block from the chat input area (Check expenses / Budget left / Category breakdown / Saving Tips) and its now-unused `.chat-chips-row`, `.chat-chip`, `.chat-chip:hover` CSS. Kept `.chip-icon` because the welcome-area cards in `app.js` still use it.
- **Why:** User asked to remove those four buttons at the bottom of the Main Chat screen.
- **Files:**
  - `index.html` — removed the chip row markup
  - `style.css` — removed the three unused CSS rules
  - browser test script in the session temp folder — replaced the chip click with typing a message into `#chat-input` and added a check that the chips are gone
  - `MEMORY.md` — updated progress
  - `DECISIONS.md` — logged this update
  - 55/55 real-browser click-and-type checks passed

### 2026-12-01 — Upload App Files to GitHub (Feature Branch)
- **What:** Copied the HTML app files from the workspace root into the `Snap-Track` repo folder and committed them on new branch `feat/upload-html-app`, then pushed to `origin`. Branching from the old local `main` keeps the different Python app on GitHub `main` untouched; the PR diff shows only the added app files.
- **Why:** User asked to upload all files to GitHub and chose the existing repo (where they are a collaborator) over creating a new one.
- **Files:**
  - `index.html`, `app.js`, `style.css`, `favicon.png`, `logo.png`, `logo-raw.jpg`, `images/` — added to the repo
  - `MEMORY.md`, `DECISIONS.md` — copied from the workspace root so the repo log matches the uploaded app
  - `AGENTS.md`, `.agents/guard.js`, `.agents/hooks.json`, `README.md`, `.gitignore` — left as the repo already has them; protected files were not edited
  - `MEMORY.md` (workspace root) — updated progress
  - `DECISIONS.md` (workspace root) — logged this update
  - `gh` CLI was not installed; PR link given to owner instead of `gh pr create`. No force-push, no push to `main`, no auto-merge.
