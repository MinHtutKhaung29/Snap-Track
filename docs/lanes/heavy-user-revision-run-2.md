# Heavy-user revision run 2

## Result

24 passed, 2 failed, 6 skipped. S04 fails honestly: caption-driven purchase intent is unsupported by the receipt upload route. S01 remains a separate failure. Teardown succeeded without MySQL 1451.

Skill search: no matching capability found for `heavy user acceptance tests`.

## Command

`./.venv/Scripts/python.exe -m unittest tests.test_heavy_user -v`

Exact final output:

```text
Ran 32 tests in 13.090s
FAILED (failures=2, skipped=6)
```

Failure output: S01 `tests/test_heavy_user.py:196`, `AssertionError: unexpectedly None : bottle image and typed 200 should create one reviewable proposal`; S04 line 235, `AssertionError: unexpectedly None`. Remaining output identifies six skips at S06, S07, S21, S23, S28, and S31.

Standalone cleanup check: `./.venv/Scripts/python.exe -m unittest tests.test_heavy_user.HeavyUserTests.test_s04_price_tag_plus_explicit_purchase -v` returned the expected one S04 failure (`Ran 1 test in 1.108s`, `FAILED (failures=1)`) with no teardown/database error.

## Fixes with line evidence

- `tests/test_heavy_user.py:71-79`: class teardown removes stored receipt images and deletes receipts along with other user rows.
- `tests/test_heavy_user.py:223-227`: S03 now submits `price_tag_fixture()` and preserves refusal assertions.
- `tests/test_heavy_user.py:229-244`: S04 submits the same image bytes and same non-payment extraction both without and with `I bought this`; it asserts rejection without caption and encodes the expected payable review/save path plus category assertion. It fails at receipt creation because the route does not interpret the caption.
- Production code was not changed.

## Full S-ID table

| S-ID | Result | Evidence / skip reason |
|---|---|---|
| S01 | FAIL | Bottle photo plus typed 200 creates no receipt. |
| S02 | PASS | Separate photo and standalone 200 save no transaction. |
| S03 | PASS | Shared price-tag image without caption is rejected. |
| S04 | FAIL | Same image/extraction rejected both bare and with purchase caption; caption intent unavailable. |
| S05 | PASS | Receipt review/save amount, category, date, source verified. |
| S06 | SKIP | Provider-backed screenshot extraction unavailable offline. |
| S07 | SKIP | Provider-backed receipt extraction unavailable offline. |
| S08 | PASS | Corrected amount saved from review. |
| S09 | PASS | Saved record correction updates total. |
| S10 | PASS | Undo soft-deletes and removes from total. |
| S11 | PASS | Retry with same turn key does not duplicate. |
| S12 | PASS | Income excluded from spending. |
| S13 | PASS | Bill saved as expense. |
| S14 | PASS | Today total reconciles to SQL. |
| S15 | PASS | Food total excludes same-day non-food ¥5,000. |
| S16 | PASS | All-time spending excludes income. |
| S17 | PASS | Daily category total reconciles to SQL. |
| S18 | PASS | Weekly interval total verified. |
| S19 | PASS | Monthly total reconciles to SQL. |
| S20 | PASS | History lookup finds intended item. |
| S21 | SKIP | No budget storage or advice flow in offline harness. |
| S22 | PASS | Missing-amount upload rejected. |
| S23 | SKIP | Provider-backed screenshot timestamp extraction unavailable. |
| S24 | PASS | ¥1,200 receipt row confirmed. |
| S25 | PASS | Text-only expense saved. |
| S26 | PASS | Follow-up reads saved history. |
| S27 | PASS | Same-day purchases remain distinct. |
| S28 | SKIP | Refund classification/net accounting unavailable. |
| S29 | PASS | Weekly category subtotals reconcile. |
| S30 | PASS | Empty category query returns zero. |
| S31 | SKIP | Evidence linking/duplicate resolution unavailable. |
| S32 | PASS | Correction changes row and aggregate. |

## Remaining skips/blockers

S01 and S04 fail. S06/S07 require provider-backed extraction; S21 lacks budget advice/storage; S23 requires provider-backed timestamp extraction; S28 lacks refund accounting; S31 lacks duplicate evidence linking. Exact per-scenario run ledger: `docs/lanes/heavy-user-flow-tests-run.md`.

## Files written

- `tests/test_heavy_user.py`
- `docs/lanes/heavy-user-flow-tests-run.md`
- `docs/lanes/heavy-user-revision-run-2.md`
