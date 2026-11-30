# Make it feel like an app, no app store — recommendation

Date: 2026-11-30. Branch: main at 20a5957.
Base plan §7 + §8 say: mobile-first web app, add to home screen over HTTPS tunnel.

## What the scouts found

Your page is already phone-ready:
- `app/shared/templates/base.html:5` viewport has `viewport-fit=cover`
- `app/shared/templates/base.html:6-7` theme-color for light and dark
- `app/static/base.css:4-5` no bounce scroll, fast tap
- `app/static/chat.css:56`, `base.css:32` bottom padding respects the home bar
- No code assumes a browser back button or popup window

What is missing for install:
- No `manifest.webmanifest` file
- No big icons (192 and 512)
- No `apple-touch-icon` for iPhone
- No service worker file

## Big finding from research

Chrome changed the rule. Since Chrome 108 on phones, install needs only:
HTTPS plus manifest with name, 192 icon, 512 icon, start_url, display standalone.

No service worker needed just to get the icon.
This matters because a service worker is risky for a money app:
it can serve an old page with an old safety token and break saving or undo.

iPhone today:
- iOS 16.4 and later reads `display: standalone` from the manifest, full screen works
- Do not use the old `apple-mobile-web-app-capable` tag, it ignores start_url
- Keep one `apple-touch-icon` 180x180, iPhone prefers it
- No auto install popup, user does Share then Add to Home Screen by hand
- Log in again inside the installed icon, storage is separate from Safari
- No splash image auto-made, it shows white unless we add many splash files (skip for now)

Tunnel warning:
- A quick `trycloudflare.com` link changes every restart
- The installed icon points to the old link and dies
- Cookies and login are tied to that exact link
- So quick tunnel is fine to try, but a keeper phone needs a stable link (named tunnel or your own domain)

## Suggested path

Step 1, installable with no risky code:
1. `app/static/manifest.webmanifest` with name, short_name, start_url `/`, scope `/`, display standalone, colors
2. Three icons: 192, 512, apple-touch 180
3. Add to `base.html` head: manifest link, description, apple-touch-icon, status-bar-style
4. Serve over HTTPS on a stable name, then Add to Home Screen

Step 2, freshness:
- Add `?v=` to css and js links so an installed icon never sticks on old style
- Send `Cache-Control: no-store` on logged-in pages
- Send `Clear-Site-Data` on logout

Step 3, later, honest offline:
- One tiny worker that only shows a self-made `offline.html` that says you are offline and balances are hidden
- Never cache chat, receipts, undo, or confirm posts

## Risks if we add a worker too early

- Stale safety token leads to form fail with 403 and no reload button in full-screen mode
- Double money save if a POST is replayed
- Receipt upload is big and redirects, worker can break it
- Old css and js stuck after a deploy

## Ask

Do Step 1 only first, test install from a stable link, then decide on Step 2 and 3.
