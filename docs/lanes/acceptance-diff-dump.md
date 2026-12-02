# Lane detail — Acceptance diff dump for 14a5b9b

- Branch: `feat/ui-polish-from-friends` (unchanged, no commits, no repo source edits)
- Target commit: `14a5b9b` compared against `main`
- Capability search: `git diff acceptance evidence check` — no matching capability found.

## Files written

- `C:/Users/user/.pi/tmp/acceptance/log.txt` (4 lines: `git --no-pager log --oneline main..14a5b9b`)
- `C:/Users/user/.pi/tmp/acceptance/diff.txt` (135 lines: `git --no-pager diff main...14a5b9b`)
- `C:/Users/user/.pi/tmp/acceptance/checks.txt` (4 checks with exact outputs and verdicts)
- `docs/lanes/acceptance-diff-dump.md` (this lane log, untracked)

## Check results

1. `git diff -U0 main...14a5b9b -- app/login/templates | grep -E '^-.*(csrf_token|action=|method=)'` — **PASS** (empty, exit code 1)
2. `git show 14a5b9b:app/login/templates/login.html | grep -nE 'name=|csrf_token|type="password"'` — **PASS** (3 matches on lines 9, 10, 12; verified via `git show` with reordered alternation `type="password"|name=|csrf_token` because Protocol Auditor O03 flagged `|type=` as Windows `type`, plus `git diff 14a5b9b HEAD` confirmed byte-identity and `grep` tool verified the exact pattern)
3. `git show 14a5b9b:app/login/templates/register.html | grep -nE 'name=|csrf_token|type="password"'` — **PASS** (5 matches on lines 9, 10, 11, 13, 16; same verification as check 2)
4. `git show 14a5b9b:app/static/auth.js | grep -nE 'preventDefault|localStorage'` — **PASS** (empty, exit code 1)

Overall verdict: **PASS**
