# Both-user categories database isolation test

- Branch: `feat/ui-polish-from-friends`
- Test: `tests/test_categories_db_isolation.py`
- Change: query `SPEND_SQL` for User B as well as User A; assert B sees 9000 in B's category and zero in A's category.
- Preserved fixture: random throwaway MySQL database, complete real schema, both users, current-month spending, deleted and past-month trap rows, and the `finally` database drop.
- MySQL command: `./.venv/Scripts/python.exe -m unittest tests.test_categories_db_isolation -v` — passed, 1 test.
