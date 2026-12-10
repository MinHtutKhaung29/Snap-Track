# P5 Hardening Plan

## 1. Where we are
The base plan places P5 Hardening on 2027-01-13–01-20, after P4 Ask & remember (01-05–01-12) and before P6 Demo finish (01-21–01-29); its stated gate is proving user B cannot read user A's rows with a test. MEMORY.md records P0–P6 work as done, but says real-receipt checks and several failure states remain unproven.

## 2. What P5 hardening actually means here
- Cross-user isolation: session-scoped queries, server-side ownership checks, and an isolation test; the gate is B cannot read A's rows. [docs/base-plan.md §6, §9]
- Reject bad input and ensure AI/provider failures do not make an invalid or unsupported write. [docs/base-plan.md §2, §5, §9; docs/implementation-plan.md P1-02]
- Enforce CSRF on mutating POSTs and reject abusive uploads using the upload security rules. [docs/base-plan.md §6, §9]
- P5 is defined in the base plan as isolation, bad input, AI down, CSRF, and upload abuse. [docs/base-plan.md §9]

## 3. Phases

### P5.1 — Cross-user isolation
- Goal: prove every private data path is scoped to the signed-in user.
- Steps: inspect session-derived user IDs and ownership checks; cover private rows and receipt-image access for another user. [docs/base-plan.md §5–6; docs/implementation-plan.md P1-01 tests, P2-01 routes]
- Done check: an automated isolation test proves user B cannot read user A's rows. [docs/base-plan.md §9]
- Owner decision first: No.

### P5.2 — Bad-input and AI-failure safety
- Goal: ensure malformed input or an unavailable AI cannot create unsupported financial writes.
- Steps: test server validation of tool arguments and amount evidence; test provider failure leaves no financial row; retain the stated no-guessing rules. [docs/base-plan.md §2, §5; docs/implementation-plan.md P1-02 tests]
- Done check: focused tests show invalid input and provider failure produce no unauthorized ledger write. [docs/implementation-plan.md P1-02 tests]
- Owner decision first: No.

### P5.3 — CSRF protection
- Goal: reject state-changing requests without the session token.
- Steps: verify all mutating POSTs check the per-session CSRF token and reject missing or mismatched tokens. [docs/base-plan.md §6; docs/implementation-plan.md P1-01 auth contracts and tests]
- Done check: a missing-token mutation is rejected with 403 and makes no write. [docs/implementation-plan.md P1-01 tests]
- Owner decision first: No.

### P5.5 - Login and register rate limiting
- Goal: stop password guessing.
- Steps: apply a per-IP limit to login and register. [“login/register rate-limited per IP; `ai_usage` caps AI calls per user per day” — docs/base-plan.md §6]
- Done check: an automated test proves the N+1st attempt in the window is refused. [docs/base-plan.md §6]
- Owner decision first: No.

### P5.6 - Daily AI call cap per user
- Goal: stop runaway AI spend per user per day.
- Steps: enforce the `ai_usage` daily cap. [“login/register rate-limited per IP; `ai_usage` caps AI calls per user per day” — docs/base-plan.md §6]
- Done check: an automated test proves the cap blocks call N+1. [docs/base-plan.md §6]
- Owner decision first: No.

### P5.4 — Upload abuse protection
- Goal: prevent unsafe or oversized receipt uploads from reaching storage or processing.
- Steps: enforce upload size limits; validate, decode, re-encode and strip EXIF/GPS; store outside static paths under random names; test rejected uploads leave no receipt, file, or transaction. [docs/base-plan.md §6; docs/implementation-plan.md P2-01 upload contract and tests]
- Done check: upload abuse tests prove invalid/oversized inputs are rejected and create no retained file or ledger row. [docs/implementation-plan.md P2-01 tests]
- Owner decision (10 Dec 2026): Uploads keep the original file, with a 12 MiB cap; the implementation plan wins over the base plan, and there is no re-encoding to 5 MB.

## 4. Order and why
The two phases below were added after review found them missing.
1. P5.1 first: the base plan makes cross-user isolation the P5 acceptance gate. [docs/base-plan.md §9]
2. P5.2 next: validate write safety before checking request-boundary protections. [docs/base-plan.md §2, §5, §9]
3. P5.3 next: establish the shared mutation guard before remaining request protections. [docs/base-plan.md §6, §9]
4. P5.5 next: stop password guessing with per-IP limits on authentication attempts. [docs/base-plan.md §6]
5. P5.6 next: constrain daily AI usage per user to prevent runaway spend. [docs/base-plan.md §6]
6. P5.4 last: resolve the conflicting upload contract first, then verify the specific upload boundary. [docs/base-plan.md §6; docs/implementation-plan.md P2-01]

## 5. Out of scope
- Monthly-summary answer/card surface; MEMORY.md says this needs owner approval on presentation.
- Real-photo OCR acceptance; real receipt images are not yet available, and this is a known P2 evidence gap, not a P5 expansion.
- New features, UI redesign, and unrelated P6 demo or document work. [docs/base-plan.md §3, §9; MEMORY.md Next Steps]
- Do not change or remove worktrees as part of this plan. [MEMORY.md Next Steps]

## 6. Blockers already known
- Real receipt photos are absent from `documents/_extract/p005/real/`; MEMORY.md says real-photo checks are not run. [MEMORY.md Verification, Next Steps]
- Monthly summary presentation needs owner go-ahead on chat answer versus card. [MEMORY.md Next Steps]
- An owner decision is needed about the extra/stale worktree before branch switching or management; MEMORY.md says not to remove or change it without that decision. [MEMORY.md Next Steps]
- The upload size/storage conflict is resolved: keep the original file with a 12 MiB cap; no re-encoding to 5 MB. [docs/implementation-plan.md P2-01]

## 7. Todo list format
- [ ] P5.1 — prove cross-user isolation with the P5 gate test.
- [ ] P5.2 — prove bad input and AI failure cannot create unsupported ledger writes.
- [ ] P5.3 — prove missing or mismatched CSRF tokens reject mutations.
- [ ] P5.5 — prove login and register per-IP rate limiting.
- [ ] P5.6 — prove the per-user daily AI call cap.
- [ ] P5.4 — enforce the original-file upload contract with a 12 MiB cap; prove upload abuse rejection.
