# browser-qa leftovers - 2026-12-03 - reviewer-mimo lane

Target: feat/ui-polish-from-friends @ 8ed9a99 (range 5f4f5ad..8ed9a99); live server http://127.0.0.1:8010/login (served auth.js/base.css sha256-identical to the 8ed9a99 blobs).
Verdict: PASS - all 3 fixes proven with real clicks, DOM/getComputedStyle assertions, and before/after crops.
Detail: C:/Users/user/.pi/tmp/acceptance2/checks.txt (PASS/FAIL list) and diff.txt; raw evidence C:/Users/user/.pi/tmp/ui-qa3/results.json results2.json results3.json results4.json results5.json, eye-before.png eye-after.png eye-restore.png, videos (video/, video3/, video4/).

Leftovers / caveats:
- Check 3 note: a real POST /login attempt (401 wrong-password) followed by Back restores via reload (pageshow persisted=false), where the outcome still holds. The fix event.persisted branch is proven by a real-click submit attempt with a GET-leave + real Back bfcache restore (results4.json: persisted=true, timeOrigin unchanged, spinner removed, re-submit fires) plus an A/B mutation control (results5.json: auth.js@5f4f5ad leaves disabled+spinner, auth.js@8ed9a99 clears).
- Tooling gotcha: Playwright passes --disable-back-forward-cache by default; bfcache QA must launch with ignoreDefaultArgs of that flag (and --enable-features=BackForwardCache).
- Console: 0 page errors; only expected 401 Unauthorized entries from wrong-password test submits.
