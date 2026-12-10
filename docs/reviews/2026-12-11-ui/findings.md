# UI screenshot review — 2026-12-11

Reviewed all 16 desktop and phone screenshots alongside `facts.json`. Findings are based on visible pixels; facts are supporting metadata only.

## Blocker
- None.

## Important
- **03-dashboard (phone)** — `03-dashboard-phone.png`: The message composer and send control are cut off by the bottom edge; only the top of the input and send button are visible, so the obvious next action is not available in this captured viewport. **Smallest fix:** reserve the phone bottom inset for the composer (including safe-area padding) and keep the full input and send target above the viewport edge.
- **05-categories (desktop and phone)** — `05-categories-desktop.png`, `05-categories-phone.png`: The page title, subtitle, action cards, and transaction heading are English (“Category Manager”, “Add Manually”, “Transactions”) while the app navigation and category data are Japanese. It reads like an unfinished or mismatched page. **Smallest fix:** localize the visible category-page copy into Japanese to match the surrounding app.

## Nice-to-have
- **02-signup (desktop and phone)** — `02-signup-desktop.png`, `02-signup-phone.png`: The signup brand lockup says only “Snap & Track”; login adds “（スナップ＆トラック）”. That is a small, visible brand inconsistency between the two entry pages. **Smallest fix:** use the same brand lockup on both forms.
- **06-commitments (desktop and phone)** — `06-commitments-desktop.png`, `06-commitments-phone.png`: The three repeated cards spend substantial vertical space repeating “支払ったら、チャットで支払い名を教えてください。” and show “支払済み 0回,” which is a slightly awkward status phrase. **Smallest fix:** shorten the repeated instruction and label the count more plainly (for example, “支払い済み回数”).
- **07-account (phone)** — `07-account-phone.png`: The “メールアドレス” row label breaks between “メールアドレ” and its final “ス,” leaving a single-character second line. **Smallest fix:** stack the label above the value on narrow screens or give the label column enough width to wrap naturally.

## Pages that read well in these shots
- **01-login:** both sizes have clear visible field labels, a prominent login action, and an obvious signup path.
- **04-upload:** the phone list stays within the viewport width; merchant, date, and amount remain easy to scan in consistent rows.
- **08-status:** the phone hero has readable copy and two clear, thumb-sized next-step buttons; the steps continue below the fold in normal reading order.

## Cross-page consistency check
- The authenticated shell is consistent across the Japanese-language pages: sidebar/navigation on desktop, compact camera/title header on phone, and matching muted teal active/action styling. **05-categories** is the named exception because its page title and most controls switch to English. **02-signup** also differs from login in the displayed brand wording (see above). The login/signup marketing split layout is visibly separate from the authenticated shell, but its form styling and primary button remain coherent.
