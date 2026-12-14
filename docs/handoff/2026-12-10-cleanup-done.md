# Cleanup record

The `pr10` and `pr11` folders were moved from `.pi/tmp/plan/` to `.pi/trash/`; they were not deleted. Both folders are present in `.pi/trash/` for recovery or later removal.

Before: `.pi/tmp` was 2.9M; `.pi/tmp/plan` contained `pr10` and `pr11`.
After: `.pi/tmp` is 2.7M; `.pi/tmp/plan` is empty; `.pi/trash` is 216K and contains both moved folders.

Git checks, run after moving the folders and before creating this record:
- `git status --porcelain=v1 | grep -v '^??'`: empty (0 tracked modified files).
- `git status --porcelain=v1 | grep '^??' | wc -l`: 1 pre-existing untracked path (`docs/lanes/read-only-acceptance-check-change-nothin.md`).
- `git rev-list --left-right --count main...origin/main`: `0 0`.
- `git log --oneline -1`: `20c7397 Save our notes, plans, reports and small test scripts`.

The 363M deck in `pptx/` and the odd `nul` file were kept.
