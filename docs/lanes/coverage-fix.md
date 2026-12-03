# Lane — correct the screenshot coverage note

Branch `feat/ui-polish-from-friends`. Scope: one sentence in the `2026-12-03 — Three open auth items fixed and proven with real browser clicks` entry of `DECISIONS.md`. No new entry, nothing deleted.

## What was claimed

`login and register in light and dark at desktop and phone widths` — implies eight view/theme combinations.

## What the evidence folder actually holds

Real eye-icon before/revealed/back triplets in `C:/Users/user/.pi/tmp/ui-qa3/`:

| View | Theme | Files |
| --- | --- | --- |
| desktop login | light | `login-light-eye-{1-before,2-revealed,3-back}.png` |
| desktop login | dark | `login-dark-eye-{1-before,2-revealed,3-back}.png` |
| desktop register | dark | `register-dark-pw1-eye-*`, `register-dark-pw2-eye-*` (both password fields) |
| mobile login | light | `mobile-login-light-eye-{1-before,2-revealed,3-back}.png` |
| mobile register | light | `mobile-reg-light-pw1-eye-{1-before,2-revealed,3-back}.png` |

Extra: `eye-before.png`, `eye-after.png`, `eye-restore.png`.

Missing, so the old sentence was wrong: desktop register in light, and every phone-width dark combination.

## Change

The coverage clause now reads `desktop login in light and dark, desktop register in dark for both password fields, and mobile login and register in light`. Every other line, the `What`/`Files` bullets, and the neighbouring entries are untouched.
