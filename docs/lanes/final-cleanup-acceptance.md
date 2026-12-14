# Final cleanup acceptance

## Command evidence

Working directory: `C:/Users/minht/OneDrive/Desktop/snapandtrack`

`ls .pi/trash`:

```text
pr10
pr11
```

Files inside each trash copy (`find <dir> -type f | wc -l`):

```text
.pi/trash/pr10 3
.pi/trash/pr11 6
```

`ls .pi/tmp/plan 2>&1` printed no entries. The directory is present and empty.

`du -sh .pi/trash` and `du -sh .pi/tmp`:

```text
216K	.pi/trash
2.7M	.pi/tmp
```

`ls -d pptx && du -sh pptx` and `ls -l nul | head -2`:

```text
pptx
363M	pptx
-rw-r--r-- 1 minht 197609 141 Dec  3 12:52 nul
```

Both ignored items remain present: `pptx/` (363M) and `nul` (141 bytes).

Git status checks after writing this acceptance document:

```text
git status --porcelain=v1 | grep -v '^??': no output
git status --porcelain=v1 | grep '^??' | wc -l: 3
untracked paths:
?? docs/handoff/2026-12-10-cleanup-done.md
?? docs/lanes/final-cleanup-acceptance.md
?? docs/lanes/read-only-acceptance-check-change-nothin.md
git diff --cached --name-only: no output
```

`git log --oneline -3`:

```text
20c7397 Save our notes, plans, reports and small test scripts
680d3d1 Save the notes about what we did and why
3a43052 Put back the header logo and the page title on the login screens
```

`git rev-list --left-right --count main...origin/main`:

```text
0	0
```

## Verdict

The cleanup is honestly complete for its stated cleanup scope: the ignored deck and `nul` were kept, the two old plan copies are present under `.pi/trash` (3 and 6 files respectively, recoverable rather than deleted), `.pi/tmp/plan` is empty, and the notes commit is `20c7397`. The repository has no tracked modifications; it has three untracked documentation files as listed above, including this acceptance record, so it is not wholly clean with respect to untracked files.