# Lane: generated assets vs the merged UI

Owner: builder (assets lane). Checkout: main checkout, branch `feat/ui-polish-from-friends`.

## Merge step

`git switch feat/ui-polish-from-friends`, then
`git merge --ff-only pi-subagents/merge-3-lanes-fix-8cc0face-19c2ab8-d3c1-s0-t0`
fast-forwarded `a8fa736..ad02f6d` ("Wire up logo, home and category pages").
git printed seven `failed to delete .git/worktrees/...: Permission denied` lines while
pruning worktree metadata; the merge itself completed, HEAD equals the lane tip and the
tree was clean afterwards, so those lines are worktree bookkeeping only.

## What the first generator run did

`python tools/make_assets.py` rewrote five files and reverted the whole UI polish:

| file | what the old constants held | what the run destroyed |
| --- | --- | --- |
| `app/static/base.css` | 5.6 kB, blue accent, no drawer, no password eye, no home styles | teal accent palette, `--accent-glow`, sidebar/drawer rules, `.pw-toggle` eye button, all `.home-*` rules |
| `app/shared/templates/base.html` | 1.5 kB header + tabs bar | sidebar drawer, scrim, hamburger, logo `<img class="hdr-logo">`, favicon, viewport keyboard handling |
| `app/shared/templates/home.html` | 0.6 kB P1 status card | the whole marketing home page (hero, receipt illustration, steps, state) |
| `app/login/templates/login.html` | plain password input | `auth.js` include, `pw-field` wrapper, eye toggle button |
| `app/login/templates/register.html` | plain password inputs | same eye toggle on both password fields |

Net: 238 deleted lines across the UI, 47 inserted, i.e. the generator was the single
biggest regression risk in this merge.

## Fix

The generator stays the source of truth; only its own `BASE`, `HOME`, `LOGIN`,
`REGISTER` and `CSS_BASE` constants were brought up to the merged state. No generated
file was hand-edited. The constants were rebuilt from the committed files by a throwaway
script (`%TEMP%/regen_assets_consts.py`, not in the repo) that emits the same
`"\n".join([...])` shape, four-space `[` indent and black-style quoting the file already
used, so the diff reads as content only.

Colours, the eye button, the logo and the home page now originate in
`tools/make_assets.py` itself.

## Verification

- generator run twice, `git diff --exit-code -- app/` exits 0 both times;
  after the second run `git status --short` lists only `tools/make_assets.py`.
- `tests/smoke_auth.py` -> SCORE 10/10.
- `python -m unittest tests/test_chat_chrome.py` -> Ran 5 tests, OK.
- `python -m unittest tests/test_categories_user_filter.py` -> Ran 1 test, OK.
- tests must run under `.venv/Scripts/python.exe`; the system interpreter has no fastapi.

Line endings: this checkout has `core.autocrlf=true`, so the generator writes LF while a
fresh checkout materialises CRLF. Git normalises on compare, so the content diff is empty,
but `git status` keeps flagging the five files by stat until the index is refreshed
(`git add` of the identical content, which stages nothing). That is a checkout property,
not a generator defect.
