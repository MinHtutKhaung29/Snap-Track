import os
import secrets
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env", override=True)

import mysql.connector

from app.categories.routes import JST, SPEND_SQL, month_bounds
from db import schema


NETWORK_ERROR_CODES = {2002, 2003, 2005, 2006, 2013, 2055}


def connect(database=None):
    options = {
        "host": os.environ.get("DB_HOST", "127.0.0.1"),
        "port": int(os.environ.get("DB_PORT", "3306")),
        "user": "root",
        "password": os.environ["DB_ROOT_PASSWORD"],
        "charset": "utf8mb4",
        "connection_timeout": 5,
        "autocommit": True,
    }
    if database is not None:
        options["database"] = database
    return mysql.connector.connect(**options)


class CategoryDatabaseIsolationTests(unittest.TestCase):
    def test_category_spending_isolated_to_user_and_current_month(self):
        try:
            admin_connection = connect()
        except mysql.connector.Error as error:
            label = (
                "MySQL unreachable"
                if getattr(error, "errno", None) in NETWORK_ERROR_CODES
                else "MySQL root connection failed"
            )
            self.fail(f"{label}; real database test did not run: {error}")

        database_name = "st_category_test_" + secrets.token_hex(8)
        database_created = False
        test_connection = None
        try:
            with admin_connection.cursor() as cursor:
                cursor.execute(
                    f"CREATE DATABASE `{database_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
                database_created = True
            test_connection = connect(database_name)
            with test_connection.cursor() as cursor:
                schema.apply_schema(cursor)
                test_connection.commit()

                cursor.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                    ("User A", "a@example.com", "unused"),
                )
                user_a_id = cursor.lastrowid
                cursor.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                    ("User B", "b@example.com", "unused"),
                )
                user_b_id = cursor.lastrowid

                suffix = secrets.token_hex(4)
                category_a = "a_" + suffix
                category_a_empty = "a_empty_" + suffix
                category_b = "b_" + suffix
                cursor.executemany(
                    "INSERT INTO categories (code, category_name, kind, sort_order) VALUES (%s, %s, 'expense', %s)",
                    [
                        (category_a, "User A spending", 10),
                        (category_a_empty, "User A empty", 20),
                        (category_b, "User B spending", 30),
                    ],
                )
                cursor.execute(
                    "SELECT code, category_id FROM categories WHERE code IN (%s, %s, %s)",
                    (category_a, category_a_empty, category_b),
                )
                category_ids = {row[0]: row[1] for row in cursor.fetchall()}

                today = datetime.now(JST).date()
                month_start, month_end = month_bounds(today)
                previous_month_date = month_start - timedelta(days=1)
                deleted_at = datetime.now(JST).replace(tzinfo=None)

                def add_transaction(user_id, category_code, amount, transaction_date, deleted=None):
                    cursor.execute(
                        "INSERT INTO transactions "
                        "(user_id, kind, amount, txn_date, category_id, source_kind, deleted_at) "
                        "VALUES (%s, 'expense', %s, %s, %s, 'manual', %s)",
                        (user_id, amount, transaction_date, category_ids[category_code], deleted),
                    )

                add_transaction(user_a_id, category_a, 1700, today)
                add_transaction(user_a_id, category_a, 5000, today, deleted_at)
                add_transaction(user_a_id, category_a, 7000, previous_month_date)
                add_transaction(user_b_id, category_b, 9000, today)
                test_connection.commit()

            with test_connection.cursor(dictionary=True) as cursor:
                cursor.execute(SPEND_SQL, (user_a_id, month_start, month_end))
                rows = cursor.fetchall()

            spending = {row["code"]: int(row["spent"]) for row in rows}
            self.assertEqual(
                spending,
                {category_a: 1700, category_a_empty: 0, category_b: 0},
            )
            self.assertEqual(sum(spending.values()), 1700)

            with test_connection.cursor(dictionary=True) as cursor:
                cursor.execute(SPEND_SQL, (user_b_id, month_start, month_end))
                rows = cursor.fetchall()

            spending = {row["code"]: int(row["spent"]) for row in rows}
            self.assertEqual(
                spending,
                {category_a: 0, category_a_empty: 0, category_b: 9000},
            )
            self.assertEqual(sum(spending.values()), 9000)
        finally:
            try:
                if test_connection is not None:
                    test_connection.close()
            finally:
                try:
                    if database_created:
                        with admin_connection.cursor() as cursor:
                            cursor.execute(f"DROP DATABASE IF EXISTS `{database_name}`")
                finally:
                    admin_connection.close()


if __name__ == "__main__":
    unittest.main()
