# Lane detail — small header logo

- Branch: `pi-subagents/slim-logo-42509dfe-afed8cc-d829-s0-t0` (local only, no push)
- Base: `a8fa736` on `feat/ui-polish-from-friends`
- Capability search: `logo image resize header` and `static image asset template header screenshot` — no matching skill for asset resizing or header-insertion work (results were report/design-review skills); proceeded without one.
- Assigned files: `app/static/logo-small.png`, `app/shared/templates/base.html`. The lane log is this file.
- `node scripts/worktree-link-deps.cjs` does not exist in this repository (no `scripts/` directory); no dependency linking was needed because only the shared `.venv` at `C:/Users/user/Desktop/snapandtrack/.venv/Scripts/python.exe` was used read-only, with no install.

## 1. The two friend logos

Fetched without checking out either branch:

```
git show origin/feat/landing-and-dashboard:logo.png > C:/Users/user/.pi/tmp/logo-a.png
git show origin/feat/upload-html-app:logo.png        > C:/Users/user/.pi/tmp/logo-b.png
```

- A (`landing-and-dashboard`): 590x578, 556,033 bytes
- B (`upload-html-app`): 589x578, 585,054 bytes

Both are the same mascot illustration — a sticker-style camera character with an `S&T` cap, arms, legs and shoes on a flat gray backdrop. Viewed side by side they are visually identical; B is a one-pixel-narrower duplicate of A. **A was used**: identical artwork, marginally wider framing and the smaller file.

## 2. Shrink to 128px wide, under 12KB

Plain `ffmpeg -y -i logo-a.png -vf scale=128:-1 out.png` produced **34,742 bytes** — over the 12KB limit, because a 128px photographic PNG keeps too many colours. The same scale with palette quantisation, which is what keeps the byte budget:

```
ffmpeg -y -i logo-a.png -vf "scale=128:-1,palettegen=max_colors=128:stats_mode=full" pal.png
ffmpeg -y -i logo-a.png -i pal.png -lavfi "scale=128:-1[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=4" \
  -compression_level 9 app/static/logo-small.png
```

- Result: **9,890 bytes** (9.66 KiB), 128x125 (aspect preserved), `pal8`
- Artefacts at 128px are invisible: the `S&T` cap, lens highlights, hands and shoes all read correctly (checked by eye)
- The artwork keeps its flat gray backdrop, since only scaling and quantisation were applied

## 3. Header markup

`app/shared/templates/base.html`, using the file's own static URL style (absolute `/static/...`, as on the four stylesheet links), placed after the drawer button and before the title:

```html
<img class="hdr-logo" src="/static/logo-small.png" alt="Snap &amp; Track" width="28" height="28" style="flex:0 0 auto;width:28px;height:28px;border-radius:8px">
```

`width`/`height` plus `flex:0 0 auto` make it a fixed 28px flex item, so `.hdr` keeps its `height:56px` and the title keeps `flex:1 1 auto` with its ellipsis instead of being pushed. `base.css` was not touched (not an assigned file), so the styling is inline on the element.

## 4. Checks

- File size: 9,890 bytes < 12,288 bytes (12KB); 128x125
- Jinja: compiled all 10 templates through the app's own loader (`ChoiceLoader` over the five template dirs, same env as `app/main.py:build_templates`) — `templates_compiled 10`, `compile_failures []`
- 390px headless Edge (`157.0.4341.60`), signed-in header is the tight case; measured inside a 390px iframe so the viewport really is 390:

```
hdr 390x56 | logo 28x28 loaded (natural 128x125) | title 280x18 not clipped
docScrollW 390 = innerW 390 | hOverflow false | hdrBottom 56
```

- Screenshots: `C:/Users/user/.pi/tmp/logo-check/shot-user-390.png` (dark, the OS default in headless) and `shot-user-390-light.png` (light), both 390x844; guest header also captured at `shot-guest-390.png`. Header reads `☰ · logo · Snap & Track` in both themes with no shift.

## 5. Rebuild / rollback

Rerun the two ffmpeg commands above from `logo-a.png` to regenerate the PNG. Rollback: `git revert <sha>` of the commit recorded in the handoff; the change is additive (one new static file, one new `<img>` line).
