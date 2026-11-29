import os
import sys
from datetime import date

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))

from app.chat import tools

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

TURN = date(2026, 11, 24)

CASES = [
    ("今日 ランチ 850円", 850, "2026-11-24", None),
    ("ランチ 850", 850, "2026-11-24", "date_inferred"),
    ("1,200円 のランチ", 1200, "2026-11-24", "date_inferred"),
    ("¥850 コーヒー", 850, "2026-11-24", "date_inferred"),
    ("今日 3個買って 300円", 300, "2026-11-24", None),
    ("2025-11-20 ランチ", 2025, "2025-11-20", "amount_not_in_message"),
    ("今日 10%引きで 999円", 10, "2026-11-24", "amount_not_in_message"),
    ("今日 3個買って 300円", 3, "2026-11-24", "amount_not_in_message"),
    ("11/20 ランチ 900円", 900, "2026-11-20", None),
    ("先週 ランチ 1200円", 1200, "2026-11-17", "date_inferred"),
    ("今月 ランチ 1200円", 1200, "2026-11-10", "date_inferred"),
    ("11月20日 ランチ 900円", 900, "2026-11-20", None),
    ("１２月１日 ランチ ８５０円", 850, "2026-12-01", None),
    ("2026-11-20 ランチ 900円", 900, "2026-11-20", None),
]

AMOUNT_CASES = [
    ("今日 ランチ 850円", 850, None),
    ("ランチ 850", 850, None),
    ("１，２００円 のランチ", 1200, None),
    ("¥850 コーヒー", 850, None),
    ("850 円 コーヒー", 850, None),
    ("今日 3個買って 300円", 300, None),
    ("今日 10%引きで 999円", 10, "amount_not_in_message"),
    ("今日 3個買って 300円", 3, "amount_not_in_message"),
    ("1850円 のランチ", 850, "amount_not_in_message"),
    ("2025-11-20 ランチ", 2025, "amount_missing"),
    ("2025-11-20 ランチ 900円", 2025, "amount_not_in_message"),
    ("11月20日 ランチ 900円", 11, "amount_not_in_message"),
    ("11月20日 ランチ 900円", 20, "amount_not_in_message"),
    ("10月のランチ 850円", 10, "amount_not_in_message"),
    ("返金 -850円", 850, "amount_missing"),
    ("ランチ 850.5円", 850, "amount_missing"),
    ("ランチ 12.5", 12, "amount_missing"),
    ("ランチ 1,23円", 123, "amount_missing"),
    ("ランチ 1,2345円", 1234, "amount_missing"),
    ("¥850 と 3個", 3, "amount_not_in_message"),
    ("ランチ 850, コーヒー 300円", 300, None),
    ("ランチ 850, コーヒー 300円", 850, "amount_not_in_message"),
    ("ランチ 850, コーヒー 300", 850, None),
    ("ランチ 850, コーヒー 300", 300, None),
    ("ランチ 850, コーヒー 300", 500, "amount_not_in_message"),
    ("ランチ食べた", 850, "amount_missing"),
    ("今日は使ってない", 850, "amount_missing"),
    ("ランチ 850", True, "amount_not_in_message"),
    ("ランチ 850", 850.0, "amount_not_in_message"),
    ("ランチ 850", "850", None),
    ("ランチ 850", 0, "amount_not_in_message"),
    ("ランチ 850", 10000001, "amount_not_in_message"),
]

DATE_CASES = [
    ("今日 ランチ 850円", "2026-11-01", TURN, date(2026, 11, 24)),
    ("きょう ランチ 850円", None, TURN, date(2026, 11, 24)),
    ("昨日 ランチ 850円", "2026-11-24", TURN, date(2026, 11, 23)),
    ("きのう ランチ 850円", None, TURN, date(2026, 11, 23)),
    ("おととい ランチ 850円", None, TURN, date(2026, 11, 22)),
    ("2026-11-20 ランチ 900円", "2026-11-24", TURN, date(2026, 11, 20)),
    ("2026-11-20 ランチ 900円", None, TURN, date(2026, 11, 20)),
    ("2026/11/20 ランチ 900円", None, TURN, date(2026, 11, 20)),
    ("2026-12-01 ランチ 900円", None, TURN, None),
    ("2026-02-30 ランチ 900円", None, TURN, None),
    ("1999-11-20 ランチ 900円", None, TURN, None),
    ("11月20日 ランチ 900円", "2026-11-24", TURN, date(2026, 11, 20)),
    ("11/20 ランチ 900円", None, TURN, date(2026, 11, 20)),
    ("１２月１日 ランチ ８５０円", None, TURN, date(2025, 12, 1)),
    ("12月29日 ランチ 850円", None, date(2027, 1, 3), date(2026, 12, 29)),
    ("2月29日 ランチ 850円", None, TURN, date(2024, 2, 29)),
    ("2月30日 ランチ 850円", None, TURN, None),
    ("2026年12月1日 ランチ 900円", None, TURN, None),
    ("今日と昨日 ランチ 850円", None, TURN, None),
    ("11月20日 と 11/21 ランチ 850円", None, TURN, None),
    ("先週 ランチ 1200円", None, TURN, date(2026, 11, 17)),
    ("先週 ランチ 1200円", "2026-11-18", TURN, date(2026, 11, 18)),
    ("先週 ランチ 1200円", "2026-11-20", TURN, date(2026, 11, 20)),
    ("先週 ランチ 1200円", "2026-11-24", TURN, date(2026, 11, 17)),
    ("先週 ランチ 1200円", "2026-11-15", TURN, date(2026, 11, 17)),
    ("ランチ 850", "2026-11-20", TURN, date(2026, 11, 20)),
    ("今月 ランチ 1200円", "2026-11-10", TURN, date(2026, 11, 10)),
    ("ランチ 850", None, TURN, date(2026, 11, 24)),
    ("ランチ 850", "2026-12-25", TURN, date(2026, 11, 24)),
    ("ランチ 850", "2026-02-30", TURN, date(2026, 11, 24)),
    ("ランチ 850", "", TURN, date(2026, 11, 24)),
    ("来月 ランチ 850", None, TURN, None),
    ("来月 ランチ 850", "2026-11-24", TURN, None),
    ("来週 ランチ 850", "2026-11-24", TURN, None),
    ("先月 ランチ 850", None, TURN, None),
    ("先月 ランチ 850", "2026-11-24", TURN, None),
    ("先月 ランチ 850", "2026-10-15", TURN, date(2026, 10, 15)),
    ("先月 ランチ 850", "2026-09-15", TURN, None),
    ("先々月 ランチ 850", "2026-09-10", TURN, date(2026, 9, 10)),
    ("先々月 ランチ 850", "2026-10-10", TURN, None),
]

passed = 0
failed = []
total = len(CASES) + 1 + len(AMOUNT_CASES) + len(DATE_CASES)


def check(label, got, want):
    global passed
    ok = got == want
    passed += 1 if ok else 0
    print(("PASS " if ok else "FAIL ") + label + "  got=" + repr(got) + "  want=" + repr(want))
    if not ok:
        failed.append((label, got, want))


for text, amount, model_date, expected in CASES:
    args = {"amount": amount, "date": model_date, "category_code": "food"}
    check(repr(text) + " needs_confirmation amount=" + str(amount), tools.needs_confirmation("record_expense", args, text), expected)

query = tools.needs_confirmation("query_money", {"from": "2026-11-01", "to": "2026-11-24", "kind": "expense"}, "今月の食費いくら?")
check("query never needs confirmation", query, None)

for text, amount, expected in AMOUNT_CASES:
    check(repr(text) + " record_amount_error amount=" + str(amount), tools.record_amount_error(amount, text), expected)

for text, model_date, turn_day, expected in DATE_CASES:
    check(
        repr(text) + " resolve_record_date model=" + str(model_date) + " turn=" + turn_day.isoformat(),
        tools.resolve_record_date(text, model_date, turn_day),
        expected,
    )

print()
print("SCORE " + str(passed) + "/" + str(total))
sys.exit(0 if passed == total else 1)
