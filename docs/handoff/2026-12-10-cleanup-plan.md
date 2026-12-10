# Cleanup plan (dry run; no cleanup performed)

## Worktrees
- Main: `C:/Users/minht/OneDrive/Desktop/snapandtrack`, branch `fix/category-style`.
- Other: `C:/Users/minht/pi-worktrees/snapandtrack/pi-worktree-1dab4c97-144b-4979-b65a-f9737ce2d377-s0-0`, branch `pi-subagents/report-1dab4c9-1fa1-s0-t0`, clean (0 status lines), 1.2M.
- Not safe to remove yet: branch has 2 commits not in `main` (`git rev-list --left-right --count main...branch` = `61 2`); latest is `Add the phone install readiness report`.

## Loose files
`git status --porcelain=v1 | grep '^??'` reports 78 entries. Top-folder counts and on-disk sizes: `.pi` 1, 2.9M; `docs` 72, 9.7M; `pptx` 1, 363M; `tests` 2, 388K; `tools` 1, 300K; root `nul` 1, 1.0K. Sizes are `du -sh` of each folder/path.

JUNK (1): `.pi/` (temporary probes, screenshots, QA output and storage file).

KEEP-AND-SAVE (75): `docs/handoff/2026-12-10-notes-saved-and-main-synced.md`; `docs/lanes/demo-data-for-slide-screenshots.md`, `docs/lanes/friend-style-merge-plan.md`, `docs/lanes/lane-a-sidebar-collapse-and-chat.md`, `docs/lanes/lane-b-photos-and-bills-pages.md`, `docs/lanes/lane-c-login-and-register.md`, `docs/lanes/lane-d-shell-overlaps.md`, `docs/lanes/lane-e-category-screen-and-chart.md`, `docs/lanes/lane-f-make-categories-render.md`, `docs/lanes/lane-g-fix-the-chart.md`, `docs/lanes/lane-h-rebuild-the-deck.md`, `docs/lanes/lane-i-read-the-kadai-pdf.md`, `docs/lanes/lane-j-deck-to-kadai-format.md`, `docs/lanes/lane-k-slide-images.md`, `docs/lanes/lane-l-deck-craft-skill.md`, `docs/lanes/lane-m-deck-v4-text.md`, `docs/lanes/lane-n-deck-v5-old-design.md`, `docs/lanes/lane-o-de-floating-pages.md`, `docs/lanes/lane-p-app-design-skill.md`, `docs/lanes/lane-q-fix-measured-defects.md`, `docs/lanes/lane-r-eye-icon.md`, `docs/lanes/lane-s-account-page.md`, `docs/lanes/lane-t-auth-full-screen.md`, `docs/lanes/lane-u-sync-generator-auth.md`, `docs/lanes/lane-v-remove-duplicate-header.md`, `docs/lanes/re-review-round-3-binding-stamp-only-rea.md`, `docs/lanes/repair-the-new-spending-graph-on-categor.md`, `docs/lanes/repo-c-users-minht-onedrive-desktop-snap.md`, `docs/lanes/research-task-no-code-collect-reliable-p.md`, `docs/lanes/research-task-no-code-find-out-what-make.md`, `docs/lanes/two-gaps-in-the-categories-experience-of.md`, `docs/lanes/use-her-category-page-directly.md`, `docs/lanes/work-from-docs-lanes-fix-the-56px-strip.md`, `docs/lanes/work-from-docs-lanes-lane-u-sync-generat.md`, `docs/lanes/work-from-docs-lanes-lane-v-remove-dupli.md`;
`docs/plans/2026-12-03-auth-header.md`, `docs/plans/2026-12-03-auth-strip.md`, `docs/plans/2026-12-03-fix-list.md`, `docs/plans/2026-12-03-generator-sync.md`, `docs/plans/2026-12-03-human-qa-brief.md`, `docs/plans/kadai-deck-structure.md`;
`docs/reports/2026-12-03-demo-screens.html`, `docs/reports/2026-12-03-her-vs-ours-final.html`, `docs/reports/2026-12-03-her-vs-ours.html`, `docs/reports/2026-12-03-seven-screens-compare.html`, `docs/reports/deck-v5/`, `docs/reports/deck/`, `docs/reports/demo/`, `docs/reports/friend-category-manager.png`, `docs/reports/her-add-expense.png`, `docs/reports/her-category.png`, `docs/reports/her-chart-warning.png`, `docs/reports/her-chart.png`, `docs/reports/her-chat.png`, `docs/reports/her-settings.png`, `docs/reports/her-table.png`, `docs/reports/ours-cat-cards.png`, `docs/reports/ours-cat-chart-broken.png`, `docs/reports/ours-cat-chart.png`, `docs/reports/ours-category-manager.png`, `docs/reports/ours-category-phone.png`, `docs/reports/ours-chat-collapsed.png`, `docs/reports/ours-chat-view.png`, `docs/reports/ours-chat.png`, `docs/reports/ours-commitments-view.png`, `docs/reports/ours-commitments.png`, `docs/reports/ours-login.png`, `docs/reports/ours-receipts-view.png`, `docs/reports/ours-receipts.png`, `docs/reports/pages/`;
`docs/reviews/3a43052fe4aa3d4bfad4823e3c96f0c5a5b746f3.md`, `docs/reviews/a822efaef5ad971d85704a60a636fb16f09d6353.md`, `tests/ui_category_views.py`, `tests/ui_pages_view.py`, `tools/seed_demo.py`.

UNSURE (2): `nul`, `pptx/` (363M, includes source/reference/build artifacts; inspect before deciding).

## Port 8011
- No listener on 8011; no PID, process, or script. `netstat -ano` also showed no listeners on 8010, 8012, or 8013. No process termination is proposed.

## Order of operations and Risks
1. Recheck status and worktree inventory: `git status --porcelain=v1 && git worktree list`.
2. Review the worktree-only commits before deciding its fate: `git log --oneline main..pi-subagents/report-1dab4c9-1fa1-s0-t0`.
3. Inspect and save all KEEP-AND-SAVE entries before any cleanup; require owner decision before staging or committing.
4. Inspect `pptx/` and `nul`; do not remove while content is uncertain.
5. Only after preserving the branch and getting explicit approval, remove the worktree with `git worktree remove 'C:/Users/minht/pi-worktrees/snapandtrack/pi-worktree-1dab4c97-144b-4979-b65a-f9737ce2d377-s0-0'`.
6. Only after backup and explicit approval, remove verified throwaway `.pi/` with `rm -r -- .pi`.

Risks: removing the worktree can discard two unique commits; deleting `.pi/` loses probe/QA scripts and output; deleting `pptx/` may lose project source or reference/build deliverables. No cleanup, deletion, move, process kill, stash, commit, or other project-file edit was performed.