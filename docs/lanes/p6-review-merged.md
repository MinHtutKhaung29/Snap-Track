# Tier-2 review — P6 merged on top of main

Read-only. Repo `C:/Users/user/desktop/snapandtrack`, review checkout `C:/Users/user/pi-worktrees/snapandtrack/integration-p6-main`.

- Tip: `e291cc9b6f8d341a1240f214e96170ebeea2d321` (merge of `origin/main` 20a5957 into P6, plus the question-card fix).
- Base: `main` after PR #6 and PR #7 (phone layout).
- Your prior review of `e897da5` failed on the tappable question cards. Fixed: `_ask.html` now renders the question plus 「チャットで答えてください。」 and no `<button>`, no `data-choice`, no swipe; the `ask.js` include is gone; `test_chat_chrome` gained a no-controls test (now 5/5).
  - `_msg.html`: one undo form per saved card, inside the card (`foot`), labelled 元に戻す; no second `.under` form; no in-card links.
  - `chat.html` and `chat.css`: P6 intro text (no chips, no “confirm before save”); phone intro layout kept; no `.chip` or `data-fill`.
  - `tools.py`: both `correct_expense` and `ask_user` are validated; the tool list test covers both.
  - `receipts/routes.py` and `receipts.html`: auto-save path kept; the old queue renderer and its template are gone.
  - `extract.py`: P6's single-payment rule kept (never pick one out of several).
- Run in that checkout with `C:/user/user/desktop/snapandtrack/.venv/Scripts/python.exe` (correct path: `C:/users/user/desktop/snapandtrack/.venv/Scripts/python.exe`):
  `test_gate`, `test_confirm`, `test_commitments`, `test_correction`, `test_receipts`, `test_receipt_gate`, `test_chat_chrome`.
- Already run on this tree: smoke_chat 14/14, ui_instant 8/8, ui_image_forms 11/11, ui_receipts 10/10 (2 real-photo checks not run), test_extract 6/6. Do not re-run the browser suites.
- Check for conflict markers, comments in code, and that the model never receives `user_id`.

## Final message

Return exactly these four lines first, each on its own line:

Verdict: pass
Reviewed-SHA: e291cc9b6f8d341a1240f214e96170ebeea2d321
Reviewer: reviewer-sol
Tier: 2

If a real defect appears, use `Verdict: fail` and one line above the stamp.
