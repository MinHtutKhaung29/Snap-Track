# Sync the auth templates into the generator

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

`tools/make_assets.py` still holds the old `LOGIN` and `REGISTER` template strings, while `app/login/templates/login.html` and `register.html` were just rebuilt as full-screen two-panel pages. A regenerate today would revert both.

## Do

1. Read `tools/make_assets.py`, find its `LOGIN` and `REGISTER` string blocks.
2. Replace each block with the current contents of `app/login/templates/login.html` and `app/login/templates/register.html`, matching the Python string style already used.
3. Change nothing else. Never run the generator.

## Verify

- For each block print first line, last line, and line count, beside the same three values for the template file.
- `./.venv/Scripts/python.exe -m compileall -q tools/make_assets.py`
- File byte size before and after.

## Answer shape

Two lines: what changed, and where the detail lives. Write the numbers to `docs/plans/2026-12-03-generator-sync.md`.
