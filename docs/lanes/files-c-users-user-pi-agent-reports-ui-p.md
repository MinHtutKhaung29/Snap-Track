# Lane detail — Add "Leftovers fixed" section to the UI polish report

- Scope: `C:/Users/user/.pi/agent/reports/ui-polish/` only (HTML + `img/` + `videos/`). No product/repo code touched.
- Capability search: `html report page image gallery` → `html-report` skill found and read (`C:\Users\user\.agents\skills\html-report\SKILL.md`). Its owner-override section (light theme, large type, one column, jump links) already matches this page's plain style, so only its naming/embedding guidance was applied; the page keeps its own existing CSS.
- Date updated: 3 December 2026 (hero `p.meta` line and footer).

## What was added

New last section `6. Leftovers fixed` (`#leftovers`), plus jump link `6. Leftovers fixed`, plus a `p.meta` "Last updated 3 December 2026" line in the hero.

Three sub-parts, each with honest captions:

1. `Leftover 1 — the eye shows a slash while the password is visible`: `eye-before.png`, `eye-after.png`, `eye-restore.png` (398×49 password-box crops) and the state evidence from `results.json` (`aria-pressed` false/true/false, `type` password/text/password, crossed icon visibility hidden/visible/hidden).
2. `Leftover 2 — the submit button dims and locks while sending`: measured numbers only (disabled, opacity 0.6, cursor not-allowed, 1 spinner) plus the reset after Back, including `persisted: true` from `bfcache_exact.json` (label `ログイン ` → `ログイン`, 3 child nodes → 1, resubmit works, same for `登録する`).
3. `The eye button, checked page by page`: six 3-crop groups (`login-light-eye-*`, `login-dark-eye-*`, `register-dark-pw1-eye-*`, `register-dark-pw2-eye-*`, `mobile-login-light-eye-*`, `mobile-reg-light-pw1-eye-*`), captured the same way in `qa_leftovers_v2.py::test_eye_toggle` (crop before click, after one click, after clicking back, mouse parked at 10,10 first).

## Assets copied (21 images, 16 videos)

- Images → `img/`: 21 files, original names kept, 46 images total in the folder, all 46 referenced exactly once by the page.
- Videos → `videos/`: 16 `.webm` from `video/`, `video3/`, `video4/` and `videos/`, original names kept, 18 videos total in the folder, all 18 embedded with `<video controls playsinline preload="metadata">`.
- Durations and sizes read with `ffprobe` and used in the captions: curated clips 3.5–13.3 s at 1280×900, phone clip 5.2 s at 390×844.

## Said plainly on the page

- Sign-up's eye button was only checked in dark mode; **sign-up in light mode was never captured**.
- Every phone-width check was light mode only; **no phone in dark mode was captured**.
- No tablet width was captured.
- Several small eye crops are byte-identical (confirmed with `md5sum`): the phone sign-in light triplet equals the desktop sign-in light triplet, `login-dark-eye-1`/`-3` equal `register-dark-pw1-eye-1`/`-3`, and the two sign-up boxes match each other in dark mode. Stated in the coverage note instead of being passed off as separate evidence.
- `page@adb885b40cc0a5721b815dd4aeb273fa.webm` is 0 bytes and `page@517fccb822a3dc673db96f34cffab948.webm` was never finalised (3.0 MB, no readable duration). Both are embedded as found and labelled unusable.

## Validation

- Rendered `file:///C:/Users/user/.pi/agent/reports/ui-polish/index.html` in headless Chromium at 1280×1000: 6 sections, 46 `<img>`, 18 `<video>`, 0 broken images, no external requests.
- Tag balance: `section 6/6`, `figure 46/46`, `figcaption 46/46`, `div 123/123`, `video 18/18`, `a 52/52`.
- Every `src=` (64) and every `href=img/...` resolves to a file on disk; no duplicate `src`.
- Screenshots of the new section reviewed at 1:1 (`C:/Users/user/.pi/tmp/ui-qa3/shot-leftovers-top.png`, `shot-leftovers-mid.png`, `shot-dark-grid.png`, `shot-field-grid.png`); the 44×45 eye crops are shown at 132px inside the new `.frame.icon-frame` rule so the icon swap is legible.
- One console note remains: `ERR_REQUEST_RANGE_NOT_SATISFIABLE` from the 0-byte recording under `file://`. Expected, and the card says the file is empty.
- No external fonts or CDNs added; `@import`, `http(s)://`, `fonts.googleapis` and `cdn.` all absent from the file.

## Git

- Nothing in the repo was edited except this lane log, left untracked with the other lane logs. No commit made.
