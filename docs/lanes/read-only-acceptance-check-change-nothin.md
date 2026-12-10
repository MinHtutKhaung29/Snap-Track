Acceptance check — cleanup lane

The HEAD commit is 20c7397e1723db5d8b9b6caf3efd5aaa20561c0d, “Save our notes, plans, reports and small test scripts.” It contains 106 paths. No path starts with pptx/, no file is named nul, and no path is under .pi/.

`git status --porcelain=v1 | grep -v '^??'` printed nothing. There are 0 untracked paths.

`git check-ignore -v` confirms all three paths are ignored: pptx/, nul, and .pi/.

pptx/ still exists and is 363M. nul still exists and is 141 bytes; neither was deleted.

.pi/tmp is 2.9M. Its entries are account, cat-probe, demo-shots.py, mkreceipts.py, pdf, plan, qa, style-probe, and viewshots.py.

.pi/tmp/plan/pr10 contains 3 files: app.js, index.html, style.css. .pi/tmp/plan/pr11 contains 6 files: category.html, index.html, login.html, script.js, signup.html, style.css.

`git rev-list --left-right --count main...origin/main` returned `0 0`: main is 0 commits behind and 0 ahead.
