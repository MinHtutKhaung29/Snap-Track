# Heavy-user flow tests run — revision 2

Skill search: no matching capability found for `heavy user acceptance tests`.

Result: 24 passed, 2 failed, 6 skipped. S01 remains an honest failure. S04 now honestly fails because upload ignores caption and the same price-tag extraction is non-payment. No teardown failure occurred.

Command: `./.venv/Scripts/python.exe -m unittest tests.test_heavy_user -v`

| S-ID | Result | Behavioral evidence or reason |
|---|---|---|
| S01 | FAIL | Real multipart upload with bottle/no-amount fixture and `message=200` creates no reviewable receipt; fails at proposal existence. |
| S02 | PASS | Photo upload followed by separate `/chat/send` `200` saves no transaction and does not join the entries. |
| S03 | PASS | Shared price-tag image with no caption is rejected; no receipt/transaction. |
| S04 | FAIL | Same price-tag bytes/extraction are rejected without caption, then still rejected with `I bought this`; intended caption-driven review/save cannot proceed because route does not consume caption. |
| S05 | PASS | Receipt-review/save route verifies amount, category, date, source, and saved row. |
| S06 | SKIP | Provider-backed screenshot extraction unavailable offline; no fabricated extraction. |
| S07 | SKIP | Provider-backed receipt extraction unavailable offline; no fabricated extraction. |
| S08 | PASS | Receipt review initially shows extracted ¥24,000; confirmation saves corrected ¥2,400 to the linked row. |
| S09 | PASS | Correction updates existing saved row and total. |
| S10 | PASS | Undo soft-deletes row and removes it from total. |
| S11 | PASS | Same turn-key retry does not save twice. |
| S12 | PASS | Spending query excludes seeded income. |
| S13 | PASS | Bill expense row saved. |
| S14 | PASS | Today total reconciles with SQL. |
| S15 | PASS | Food query distinguishes food rows from a same-day ¥5,000 non-food row. |
| S16 | PASS | All-time expense total excludes income. |
| S17 | PASS | Daily category result reconciles with SQL. |
| S18 | PASS | Weekly total includes intended interval boundaries. |
| S19 | PASS | Monthly total reconciles with SQL. |
| S20 | PASS | History lookup returns matching item. |
| S21 | SKIP | No budget storage or budget-backed advice flow exists in offline harness. |
| S22 | PASS | Real receipt upload rejects missing amount and saves no row. |
| S23 | SKIP | Provider-backed screenshot timestamp extraction unavailable. |
| S24 | PASS | Receipt-review/save route confirms ¥1,200 as the saved linked row. |
| S25 | PASS | Text-only expense row saved. |
| S26 | PASS | Follow-up total reads saved history. |
| S27 | PASS | Distinct same-day purchases remain separate. |
| S28 | SKIP | Refund/net accounting not exposed by this flow. |
| S29 | PASS | Weekly category subtotals reconcile with total. |
| S30 | PASS | Empty category query returns zero. |
| S31 | SKIP | Duplicate evidence linking requires unavailable flow. |
| S32 | PASS | Correction changes saved row and aggregate. |


Exact unittest summary: `Ran 32 tests in 13.090s`; `FAILED (failures=2, skipped=6)`. Failures: S01 at `tests/test_heavy_user.py:196` (`unexpectedly None`) and S04 at line 235 (`unexpectedly None`). Class teardown completed without MySQL 1451 and removes receipt images/rows.
