# UI Polish Report

This note explains the visual polish done on branch `feat/ui-polish-from-friends`, based on ideas from your two friends' design proposals. Everything is still local on this branch and nothing has been pushed.

## What we took from your friends' proposals and what we left out

Your two friends' proposals were a helpful starting point for fresh visual ideas, especially around softer colours and small touches that make signing in feel nicer.

What we brought into Snap & Track:

- Softer teal button shades for hover, press, and focus glow, tuned for both light and dark modes.
- A show/hide eye button inside each password box so people can check what they typed before submitting.
- A small spinning loading indicator on the submit button while a sign-in or sign-up request is being sent, so people do not click twice by mistake.

What we chose not to bring in:

- We did not merge either proposal directly. Both were standalone mockup drafts built as separate pages, sample styles, scripts, and extra image files that were not wired into the live Snap & Track app, its real sign-in system, or its Japanese wording and dark/light theme setup.
- Borrowing only the colour shades and small usability ideas kept the working app clean, safe, and easy to maintain.

## What changed

All changes stayed focused on the sign-in and sign-up screens:

- Added the softer teal accent shades, the password eye button, and the submit loading spinner.
- Adjusted how the password label and eye button sit together so clicking the label moves the cursor straight into the password box instead of accidentally toggling the eye.
- Fixed a desktop layout issue where the sign-in and sign-up card was squeezed onto the left side of wide screens and input boxes poked past the right edge of the card. The card now sits cleanly in the middle of the page.
- Hid Microsoft Edge's built-in password eye icon so only one eye button appears per password box.
- Matched the spacing between every label and its input box so email, name, and password fields line up evenly.

Commits on `feat/ui-polish-from-friends` (in order from oldest to newest, before this report):

- `d7c0a99` — Add soft teal polish, password eye toggle and submit spinner
- `67caa66` — Keep the eye button outside the password label
- `33c6ae4` — Move password labels outside the field wrapper
- `14a5b9b` — Fix desktop auth layout, duplicate eye and label gap

## Proof it works

Every screen was checked in a real browser across desktop (1280px wide) and phone (390px wide) sizes, in both light and dark modes:

- Centred desktop card: the sign-in and sign-up card measures 432px wide and sits dead centre on a 1280px screen (424px of space on both the left and the right, with zero elements poking outside the card). On a 390px phone screen it sits cleanly at 358px wide with 16px on each side.
- Even 8px spacing: every label on both the sign-in and sign-up screens sits 8px above its input box.
- One eye icon per password box: only our single eye button shows in each password field (the duplicate browser eye is hidden). Clicking it reveals and hides the password, and on the sign-up screen the two password boxes work independently.
- Passing checks: all 10/10 sign-in and sign-up smoke checks and all 5/5 page layout tests passed.
- Zero console errors: zero browser console errors and zero page errors across all eight checked light and dark desktop and phone page loads. (During the deliberate bad-password and mismatched-password tests, only the expected rejection responses appeared.)
- Saved proof: screenshots, measurement data (`report.json`), and walkthrough videos are saved in `C:/Users/user/.pi/tmp/ui-qa2/`.

## Before and after pictures

Before (old desktop layout with the card stuck on the left and boxes poking out):

- Sign-in (desktop): `C:/Users/user/.pi/tmp/ui-preview/login-1280.png`
- Sign-up (desktop): `C:/Users/user/.pi/tmp/ui-preview/register-1280.png`

After (centred card, clean spacing, single eye button):

- Sign-in (desktop, dark): `C:/Users/user/.pi/tmp/ui-qa2/login-1280-dark.png`
- Sign-in (desktop, light): `C:/Users/user/.pi/tmp/ui-qa2/login-1280-light.png`
- Sign-up (desktop, dark): `C:/Users/user/.pi/tmp/ui-qa2/register-1280-dark.png`
- Sign-up (desktop, light): `C:/Users/user/.pi/tmp/ui-qa2/register-1280-light.png`
- Sign-in (phone, light and dark): `C:/Users/user/.pi/tmp/ui-qa2/login-390-light.png`, `C:/Users/user/.pi/tmp/ui-qa2/login-390-dark.png`
- Sign-up (phone, light and dark): `C:/Users/user/.pi/tmp/ui-qa2/register-390-light.png`, `C:/Users/user/.pi/tmp/ui-qa2/register-390-dark.png`
- Walkthrough videos: `C:/Users/user/.pi/tmp/ui-qa2/videos/login-desktop-1280-dark.webm`, `C:/Users/user/.pi/tmp/ui-qa2/videos/mobile-390-light-flow.webm`

## Still open

Two small optional polish ideas are left open if you want them later:

- Eye icon swap: change the eye picture to a crossed-out eye when the password is shown (right now the password reveals and hides properly, but the picture stays the same open eye).
- Greyed-out disabled button: dim or grey out the submit button while it is disabled and showing the spinner, so it looks clearly busy.

Nothing has been pushed online or merged into `main`. All work stays local on `feat/ui-polish-from-friends` until you decide what to do next.
