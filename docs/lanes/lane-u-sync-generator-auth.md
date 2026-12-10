# Lane U: sync the auth templates into the generator

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

`tools/make_assets.py` still holds the old `LOGIN` and `REGISTER` template strings, while `app/login/templates/login.html` and `register.html` were just rebuilt as full-screen two-panel pages. A regenerate today would revert both pages.

## Do

1. Read `tools/make_assets.py` and locate its `LOGIN` and `REGISTER` string blocks.
2. Replace each block's content with the current file contents of `app/login/templates/login.html` and `register.html`, keeping the same Python string style and quoting the file already uses.
3. Change nothing else, and never run the generator.

## Verify, paste the output

1. For each block, print the first line, last line, and line count of the Python string, beside the same three values for the template file.
2. `./.venv/Scripts/python.exe -m compileall -q tools/make_assets.py`, paste the result.
3. Report the file's byte size before and after.

## Answer shape

Two short lines: what changed, and where the detail sits. Put the numbers in `docs/plans/2026-12-03-generator-sync.md`.
