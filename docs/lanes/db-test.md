# Real categories database isolation test

- Branch: `feat/ui-polish-from-friends`
- Test: `tests/test_categories_db_isolation.py`
- Database: Connected to the MySQL instance configured in `.env`, created a random throwaway database, and applied the complete schema from `db/schema.py`.
- Fixture: Two users; distinct expense categories; current-month transactions for each user; a deleted transaction and a prior-month transaction for user A.
- Assertions: User A receives only their current-month non-deleted spending; user A's empty category and user B's category return zero for user A.
- Real database command: `./.venv/Scripts/python.exe tests/test_categories_db_isolation.py` — passed, 1 test.
- Existing category filter regression: `./.venv/Scripts/python.exe tests/test_categories_user_filter.py` — passed, 1 test.
- Cleanup verification: no `st_category_test_%` databases remained after the run.
