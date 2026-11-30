# Review brief — 0ebb21d (correction lane)

Read-only review. Repo `C:/Users/user/desktop/snapandtrack`.

- Commit: `0ebb21dd13f04a78a6256862119dd5dfa25ab05b`
- Spec: `docs/lanes/p6-a-correction.md` plus the two parent addenda (no-tool prose guard, correction_request binding).
- Check: `git show 0ebb21d` plus the ancestry `bd8db31..0ebb21d`. Confirm:
  - only named fields patch; amount must be a literal in the user's text, not the old amount, not a model guess;
  - target is the latest saved card, non-deleted expense, no commitment, within 24 h, not undone;
  - one transaction: patch + updated original card + ack, txn id and count unchanged, card id stable, refresh returned;
  - a follow-up answer to a correction question is bound even when the model calls record_expense/record_income; a bare amount with no request still inserts normally;
  - no-tool correction text never claims success.
- Run `tests/test_correction.py` and confirm 12/12; do not re-run the full grid.

## Final message

Return exactly these four lines first, each on its own line:

Verdict: pass
Reviewed-SHA: 0ebb21dd13f04a78a6256862119dd5dfa25ab05b
Reviewer: reviewer-gemini
Tier: 1.5

If a real defect appears, use `Verdict: fail` and one line describing it above the stamp.
