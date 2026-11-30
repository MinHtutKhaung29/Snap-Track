# Reviewer stamp

Written-By: review-hook call_33b83fd09f094785a41737b2
Verdict: fail
Reviewed-SHA: e897da5bb152e3ace78e168cf037ef9ead31abfe
Reviewer: reviewer-sol
Tier: 2

## Reviewer output

# Summary
Outcome: completed  
Conclusion: The merge restores clickable and swipeable answers, contrary to P6’s chat-only requirement.  
Key evidence: All seven requested suites passed (221 checks). No conflict markers or added code comments were found. The model call paths keep `user_id` server-side.  
Risk or blocker: Users can answer an `ask_user` card without typing.  
Next action: Keep both tools validated, but render `ask_user` questions as plain text and require a typed reply.

# Details
## Findings
**Important — Question cards restore non-undo controls.** `app/chat/service.py:798–808` produces question cards, `app/chat/templates/_msg.html:43–44` renders them, and `app/chat/templates/_ask.html:4–12` exposes swipe and button choices. This breaks the P6 rule that every choice other than undo is typed. Render the question without the swipe or button controls, including for existing unanswered cards.

## Proof-carrying findings
I ran `if git grep -n 'data-choice=' HEAD -- app/chat/templates/_ask.html; then echo 'FAIL: P6 question cards expose clickable choices'; exit 1; fi`. It exited `1`, showing `data-choice="no"` and `data-choice="yes"` on lines 11–12 of the included template.

## Intent drift
Compared `docs/plans/2026-11-29-p6-chat-only-control.md:13` against main baseline `20a595785e34bc8bfe7f82eef655895d45d10d6b`. The question-card controls came from main and conflict with the P6 plan.

## Top-3 risk regions
1. `app/chat/templates/_ask.html:4–12` — restores the non-undo controls.

## Requirement and test coverage
The saved transaction card has one in-card undo and no links. The phone intro layout and P6 copy are retained without chips. Both tools are declared and validated. Receipt auto-save, the read-only gallery, and the single-payment gate are intact.

## Scope and compatibility
Reviewed the exact merge without editing files. Browser suites were not rerun.

## Residual risks and unverified items
The two real-photo checks remain unrun.

Verdict: fail
Reviewed-SHA: e897da5bb152e3ace78e168cf037ef9ead31abfe
Reviewer: reviewer-sol
Tier: 2
