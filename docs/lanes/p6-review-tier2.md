# Tier-2 review — P6 chat-only control, full delta

Read-only review in `C:/Users/user/desktop/snapandtrack`.

- Tip: `d3cebffe5f021f6c8b45e120b9f740eaa34954cd` on `feat/p6-chat-only-control`; base for the delta: `645be18` (the M5 branch tip). `git log --oneline 645be18..d3cebff` and `git diff 645be18..d3cebff`.
- P6-01 is fixed: every re-ask keeps the focus; your two-row proof now prints `Follow-up type=text; row count=1; original amount=920` and exits 0.
- P6-02 is fixed: both saved commitment card variants lost the `支払い予定を見る` link; the legacy test now asserts no `<a ` in the card.
- Owner rule: chat is the only control. A typed amount or photo saves at once; the card has only undo; a wrong card is fixed by typing the field and the new value; 支払った pays at once; no confirm/save/pay button, form, chip, or in-card link remains.
- Check the four risk areas:
  1. Correction: literal amount only, old amount and model-only digits refused, same row and card, one ack, 24 h window, undone/commitment/foreign refused, follow-up answer bound even when the model calls record_expense.
  2. Payment: `mark_paid` writes inside the turn cursor, one row, schedule advances, undo restores; no proposal for new payments.
  3. Atomicity and replay: one transaction per turn, turn key returns the first result, no double write.
  4. No comments in code; no new libraries; `user_id` never reaches the model.
- Run the deterministic grid on this tip: `test_gate`, `test_confirm`, `test_commitments`, `test_correction`, `test_receipts`, `test_receipt_gate`, `test_chat_chrome` with `C:/Users/user/desktop/snapandtrack/.venv/Scripts/python.exe`. Live/browser suites were run today: smoke_auth 10/10, smoke_chat 14/14, test_extract 6/6, ui_image_forms 11/11, ui_receipts 10/10 + 2 not run, ui_instant 8/8 and 35/35 forced, journey chat 12/12.
- Report the stamp as the final four lines, each on its own line.

## Final message

Verdict: pass
Reviewed-SHA: <full sha of d3cebff>
Reviewer: reviewer-sol
Tier: 2

If a real defect appears, use `Verdict: fail` and one line above the stamp.
