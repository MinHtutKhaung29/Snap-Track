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

### 2026-11-23 — Add Walking Muse Character Mascot
- **What:** Added animated muse mascot walking from left to logo with waddle, arrival hop, and click interaction
- **Why:** User requested using the fluffy muse mascot character alongside the logo
- **Files:**
  - `muse.png` — transparent character image asset
  - `login.html` — added mascot to brand header
  - `index.html` — added mascot to dashboard header
  - `style.css` — added walk, waddle, idle, and jump animations
  - `script.js` — added click jump reaction
  - `DECISIONS.md` — logged this update

### 2026-11-23 — Increase Muse Character Size
- **What:** Increased Muse mascot size from 46x52px to 60x68px and adjusted start translation
- **Why:** Make character details (face, smile, fluff) clearer and more prominent
- **Files:**
  - `style.css` — updated `.muse-character`, `.muse-img`, and `museWalkIn` start offset
  - `DECISIONS.md` — logged this update

### 2026-11-23 — Use S&T Camera Character Logo & Enlarge Muse
- **What:** Extracted transparent `logo.png` from uploaded S&T camera character, replaced SVG camera icon with it, and scaled Muse mascot to 68x78px
- **Why:** User requested new S&T camera mascot for the logo and making Muse a bit bigger
- **Files:**
  - `logo.png` — extracted transparent S&T camera mascot asset
  - `login.html` — updated brand logo to use `logo.png`
  - `index.html` — updated brand logo to use `logo.png`
  - `style.css` — styled `.brand-logo`, `.logo-img`, hover/active states, and enlarged Muse
  - `script.js` — added click bounce interaction to brand logo
  - `DECISIONS.md` — logged this update

### 2026-11-23 — Remove Muse Character
- **What:** Removed Muse mascot completely, keeping solely the S&T camera character as the brand logo
- **Why:** User stated Muse is not needed
- **Files:**
  - `login.html` — removed `.muse-character`
  - `index.html` — removed `.muse-character`
  - `style.css` — removed `.muse-character`, `.muse-img`, and unused Muse animations
  - `script.js` — removed Muse click listener
  - `DECISIONS.md` — logged this update

### 2026-11-23 — Make Snap & Track Brand Name Bold
- **What:** Increased brand name font weight to 800 (ExtraBold) and imported font weight 800
- **Why:** User requested bold Snap and Track text
- **Files:**
  - `login.html` — imported Plus Jakarta Sans weight 800
  - `index.html` — imported Plus Jakarta Sans weight 800
  - `style.css` — updated `.brand-name` to font-weight 800
  - `DECISIONS.md` — logged this update

### 2026-11-23 — Add Category Hub Page with 5 Core Features
- **What:** Created `category.html` featuring interactive cards for レシート撮影, 支出履歴, 手動登録, 支出グラフ, and 金額設定
- **Why:** User requested category page containing the 5 main features
- **Files:**
  - `category.html` — new category dashboard hub with cards and modal
  - `index.html` — linked to category hub
  - `style.css` — styled responsive category grid, icons, and preview modal
  - `script.js` — added interactive preview modal and login redirect to category page
  - `DECISIONS.md` — logged this update

### 2026-11-24 — Convert Category Page to Fullscreen Dashboard
- **What:** Converted `category.html` from a centered small card into a full-width dashboard layout with top navbar, quick stats, and large category cards
- **Why:** User requested a whole full-screen page for the category menu
- **Files:**
  - `category.html` — updated structure with navbar, stats overview, and wide category cards
  - `style.css` — added `.fullscreen-body`, `.app-navbar`, `.dashboard-main`, `.quick-stats-grid`, `.category-grid-fullscreen`
  - `DECISIONS.md` — logged this update

### 2026-11-24 — Apply Soft Neumorphic Design to Home and Login Pages
- **What:** Re-designed `index.html` (home page) and `login.html` (sign in page) using the uploaded sage green soft neumorphic UI with circular mascot avatar, embossed widgets, and live clock
- **Why:** User requested using the uploaded reference image design for the home page before signing in and the login page
- **Files:**
  - `index.html` — neumorphic mobile/app home layout with mascot avatar, header card, widget grid, and pill nav bar
  - `login.html` — neumorphic sign in layout with inset form fields, pill buttons, and mascot avatar
  - `style.css` — added `.neu-body`, `.neu-phone-frame`, `.neu-avatar-circle`, inset/embossed shadows, widget styles
  - `script.js` — added live date and time clock updater
  - `DECISIONS.md` — logged this update

### 2026-11-24 — Build Money Tracking Landing Page Website
- **What:** Transformed `index.html` into a full money tracking explanation landing page website using the sage green soft neumorphic aesthetic with hero value propositions, interactive phone preview, 3-step guide, and feature showcases
- **Why:** User requested building a full homepage website explaining how the money tracking app works with the same reference design
- **Files:**
  - `index.html` — full landing page with sticky pill navbar, hero section, benefits, 3 steps, and feature preview
  - `style.css` — added `.neu-website-body`, `.neu-site-header`, `.neu-hero-section`, `.neu-features-grid`, `.neu-steps-grid`
  - `DECISIONS.md` — logged this update

### 2026-11-30 — Fix Landing Page and Phone Mockup Layout and Positioning
- **What:** Refined layout and positioning across `index.html`, `login.html`, and `style.css`. Corrected phone mockup avatar badge overlap (nested on top edge of header card), balanced 2-column widget grid symmetry (album card + text card with pill button on left, OCR text + controls + weather dark card on right), anchored feature checklist points to card bottom, improved 3-step card headers, converted 5-category preview into a unified 5-column grid on desktop, and polished responsive breakpoints (1080px, 992px, 768px, 480px).
- **Why:** User reported that the index CSS positioning was misaligned and awkward ("yabai position")
- **Files:**
  - `index.html` — updated phone frame structure, avatar nesting, step card top row, and categories preview
  - `login.html` — nested avatar circle over header card top border matching reference picture
  - `style.css` — refined `.neu-phone-frame`, `.neu-header-card`, `.neu-avatar-wrapper`, `.neu-widget-grid`, `.neu-hero-section`, `.neu-features-grid`, `.neu-steps-grid`, `.neu-categories-preview-grid`, and media queries
  - `DECISIONS.md` — logged this update

### 2026-11-30 — Upgrade Sign-In Page to Full Desktop Webpage Layout
- **What:** Upgraded `login.html` from a mobile-only frame to a full desktop webpage using the same sticky pill navbar, 2-column layout (welcome info cards on left, neumorphic sign-in phone frame on right), and footer as `index.html`, plus fixed `.neu-input-wrapper` error state handling in `script.js`.
- **Why:** User requested making the sign-in page a full webpage matching the same CSS and design, not only mobile
- **Files:**
  - `login.html` — wrapped in `.neu-website-body` with `.neu-site-header`, `.neu-login-section`, `.neu-login-info-cards`, and `.neu-site-footer`
  - `style.css` — added `.neu-login-section`, `.neu-login-info-cards`, `.neu-login-info-item`, `.neu-input-wrapper.has-error`
  - `script.js` — updated `setFieldError`, `clearFieldError`, `showStatus`, and `clearStatus` for `.neu-input-wrapper`
  - `DECISIONS.md` — logged this update
