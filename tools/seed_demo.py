import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.shared import auth, db

EMAIL = "demo@example.com"
PASSWORD = "ui-test-password-1"
NAME = "デモ 花子"
JST = timezone(timedelta(hours=9))

EXPENSES = [
    (-1, "food", 850, "ランチ", "食堂 まる"),
    (-2, "food", 1280, "夕食", "スーパー青葉"),
    (-3, "transport", 420, "電車", "東京メトロ"),
    (-4, "food", 560, "朝食", "コンビニ"),
    (-5, "daily", 798, "洗剤", "ドラッグストアひまわり"),
    (-6, "food", 2380, "食材", "スーパー青葉"),
    (-8, "food", 780, "ランチ", "定食屋"),
    (-9, "transport", 680, "バスと電車", "交通系IC"),
    (-10, "food", 1680, "夕食", "スーパー青葉"),
    (-12, "food", 480, "飲み物とおやつ", "コンビニ"),
    (-14, "other", 1490, "文房具", "文具店"),
    (-15, "food", 2980, "食材", "スーパー青葉"),
    (-17, "transport", 520, "電車", "東京メトロ"),
    (-18, "food", 920, "ランチ", "お弁当屋"),
    (-21, "daily", 1280, "日用品", "ドラッグストアひまわり"),
    (-23, "food", 1980, "夕食", "スーパー青葉"),
    (-25, "transport", 440, "電車", "東京メトロ"),
    (-27, "food", 680, "ランチ", "カフェ日和"),
    (-29, "food", 3480, "食材", "スーパー青葉"),
    (-36, "food", 1180, "夕食", "スーパー青葉"),
    (-40, "other", 4900, "季節用品", "ホームセンター"),
    (-44, "food", 1580, "食材", "スーパー青葉"),
]

RECEIPTS = [
    (-1, "スーパー青葉", 1280, "food"),
    (-4, "コンビニ", 560, "food"),
    (-5, "ドラッグストアひまわり", 798, "daily"),
    (-6, "スーパー青葉", 2380, "food"),
    (-7, "カフェ日和", 2400, "social"),
    (-10, "スーパー青葉", 1680, "food"),
    (-12, "コンビニ", 480, "food"),
    (-15, "スーパー青葉", 2980, "food"),
]

CHAT = [
    ("user", "今日 ランチ 850円"),
    ("assistant", "今日のランチ代850円を食費として記録しました。"),
    ("user", "先週の金曜 コンビニ 480円"),
    ("assistant", "先週金曜のコンビニ代480円を食費に記録しました。"),
    ("user", "今月の食費いくつ?"),
    ("assistant", "今月の食費は、記録分で約18,000円です。引き続き記録していきましょう。"),
]


def main():
    today = datetime.now(JST).date()
    current_month = today.replace(day=1)
    with db.cursor(commit=True) as cur:
        cur.execute("SELECT user_id FROM users WHERE email = %s", (EMAIL,))
        row = cur.fetchone()
        password_hash = auth.hash_password(PASSWORD)
        if row:
            user_id = row["user_id"]
            cur.execute(
                "UPDATE users SET name = %s, password_hash = %s WHERE user_id = %s",
                (NAME, password_hash, user_id),
            )
        else:
            cur.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                (NAME, EMAIL, password_hash),
            )
            user_id = cur.lastrowid

        for table in ("transactions", "receipts", "commitments", "chat_message"):
            cur.execute("DELETE FROM " + table + " WHERE user_id = %s", (user_id,))

        cur.execute("SELECT code, category_id FROM categories WHERE kind = 'expense'")
        category_ids = {row["code"]: row["category_id"] for row in cur.fetchall()}
        receipt_ids = {}
        for index, (offset, shop, amount, code) in enumerate(RECEIPTS):
            receipt_date = today + timedelta(days=offset)
            cur.execute(
                "INSERT INTO receipts (user_id, image_path, read_status, extracted, uploaded_at) "
                "VALUES (%s, %s, 'done', %s, %s)",
                (
                    user_id,
                    "demo/receipt-{}.jpg".format(index + 1),
                    json.dumps({"amount": amount, "date": receipt_date.isoformat(), "source": shop,
                                "category_code": code, "is_payment": True}, ensure_ascii=False),
                    datetime.combine(receipt_date, datetime.min.time(), tzinfo=JST),
                ),
            )
            receipt_ids[offset] = cur.lastrowid

        for offset, code, amount, memo, source in EXPENSES:
            expense_date = today - timedelta(days=abs(offset) % max(today.day, 1))
            receipt_id = receipt_ids.get(offset)
            cur.execute(
                "INSERT INTO transactions "
                "(user_id, kind, amount, txn_date, category_id, source, memo, receipt_id, source_kind) "
                "VALUES (%s, 'expense', %s, %s, %s, %s, %s, %s, %s)",
                (user_id, amount, expense_date, category_ids[code], source, memo, receipt_id,
                 "photo" if receipt_id else "manual"),
            )

        commitment_rows = (
            ("utility", "家賃", 68000, 25),
            ("utility", "携帯代", 4500, 27),
            ("other", "サブスク", 1200, 5),
        )
        for code, title, amount, due_day in commitment_rows:
            due_date = today.replace(day=min(due_day, 28))
            if due_date < today:
                month_index = today.month % 12 + 1
                year = today.year + (today.month == 12)
                due_date = date(year, month_index, min(due_day, 28))
            cur.execute(
                "INSERT INTO commitments "
                "(user_id, category_id, kind, title, amount, due_day, start_date, next_due_date) "
                "VALUES (%s, %s, 'bill', %s, %s, %s, %s, %s)",
                (user_id, category_ids[code], title, amount, due_day, today, due_date),
            )

        for role, body in CHAT:
            cur.execute(
                "INSERT INTO chat_message (user_id, role, body) VALUES (%s, %s, %s)",
                (user_id, role, body),
            )

        cur.execute(
            "SELECT 'transactions' AS table_name, COUNT(*) AS row_count FROM transactions WHERE user_id = %s "
            "UNION ALL SELECT 'receipts', COUNT(*) FROM receipts WHERE user_id = %s "
            "UNION ALL SELECT 'commitments', COUNT(*) FROM commitments WHERE user_id = %s "
            "UNION ALL SELECT 'chat_message', COUNT(*) FROM chat_message WHERE user_id = %s",
            (user_id, user_id, user_id, user_id),
        )
        counts = {row["table_name"]: row["row_count"] for row in cur.fetchall()}
        cur.execute(
            "SELECT c.category_name, COALESCE(SUM(t.amount), 0) AS total_amount "
            "FROM categories c LEFT JOIN transactions t ON t.category_id = c.category_id "
            "AND t.user_id = %s AND t.kind = 'expense' AND t.deleted_at IS NULL "
            "AND t.txn_date >= %s AND t.txn_date <= %s "
            "WHERE c.kind = 'expense' GROUP BY c.category_id, c.category_name, c.sort_order "
            "ORDER BY c.sort_order",
            (user_id, current_month, today),
        )
        totals = [(row["category_name"], row["total_amount"]) for row in cur.fetchall()]

    print("Login: {} / {}".format(EMAIL, PASSWORD))
    print("Rows: " + ", ".join("{}={}".format(table, count) for table, count in counts.items()))
    print("This month's expenses: " + ", ".join("{}={}円".format(name, amount) for name, amount in totals))


if __name__ == "__main__":
    main()
