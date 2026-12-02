# Tier-2 provenance review — origin/main tip used to update P6

Read-only. Repo `C:/Users/user/desktop/snapandtrack`.

- Candidate: `20a595785e34bc8bfe7f82eef655895d45d10d6b`
- Purpose: the owner directed that P6 (`feat/p6-chat-only-control`) be updated on top of `main` and merged back. The merge gate requires a Tier-2 stamp for the incoming base tip before the merge may run.
- Verify:
  1. `git rev-parse origin/main` equals the candidate SHA.
  2. `git log --oneline -6 20a5957` shows it is the merge of PR #7 (`feat/phone-rework`) and that PR #6 (`feat/m5-chat-only`) is in its ancestry.
  3. `gh pr view 6 --json state,mergeCommit` and `gh pr view 7 --json state,mergeCommit` show both merged.
  4. No working-tree file is involved; this is a provenance check of an already-merged main tip.
- Do not re-review PR #6/#7 line by line; GitHub review already covered them. Run one deterministic suite if you want spot evidence (`tests/test_chat_chrome.py` is fast and covers the merged chat UI).

## Final message

Return exactly these four lines first, each on its own line:

Verdict: pass
Reviewed-SHA: 20a595785e34bc8bfe7f82eef655895d45d10d6b
Reviewer: reviewer-sol
Tier: 2

If the SHA is not origin/main's tip, use `Verdict: fail` and one line above the stamp.
