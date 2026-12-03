from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from app.shared import auth, csrf, db

router = APIRouter()
JST = timezone(timedelta(hours=9))

MONTHS_SQL = (
    "SELECT MONTH(t.txn_date) AS month, SUM(t.amount) AS total "
    "FROM transactions t WHERE t.user_id = %s AND t.kind = 'expense' "
    "AND t.deleted_at IS NULL AND t.txn_date >= %s AND t.txn_date < %s "
    "GROUP BY MONTH(t.txn_date) ORDER BY month"
)

SPEND_SQL = (
    "SELECT c.code, c.category_name, COALESCE(SUM(t.amount), 0) AS spent, COUNT(t.txn_id) AS count "
    "FROM categories c "
    "LEFT JOIN transactions t ON t.category_id = c.category_id AND t.user_id = %s "
    "AND t.kind = 'expense' AND t.deleted_at IS NULL AND t.txn_date BETWEEN %s AND %s "
    "WHERE c.kind = 'expense' "
    "GROUP BY c.category_id, c.code, c.category_name, c.sort_order "
    "ORDER BY c.sort_order, c.code"
)

TRANSACTIONS_SQL = (
    "SELECT t.txn_date, t.source AS label, t.amount, c.category_name "
    "FROM transactions t JOIN categories c ON c.category_id = t.category_id "
    "WHERE t.user_id = %s AND t.kind = 'expense' "
    "AND t.deleted_at IS NULL AND t.txn_date BETWEEN %s AND %s "
    "ORDER BY t.txn_date DESC, t.txn_id DESC LIMIT 20"
)


def month_bounds(today):
    first = today.replace(day=1)
    following = (
        date(first.year + 1, 1, 1)
        if first.month == 12
        else date(first.year, first.month + 1, 1)
    )
    return first, following - timedelta(days=1)


@router.get("/categories")
def categories_page(request: Request, category: str | None = None):
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    today = datetime.now(JST).date()
    start, end = month_bounds(today)
    rows = db.fetch_all(SPEND_SQL, (user["user_id"], start, end))
    expenses = db.fetch_all(TRANSACTIONS_SQL, (user["user_id"], start, end))
    year_start = date(today.year, 1, 1)
    next_year = date(today.year + 1, 1, 1)
    months = db.fetch_all(MONTHS_SQL, (user["user_id"], year_start, next_year))
    months = [{"month": int(row["month"]), "total": float(row["total"] or 0)} for row in months]
    visible_rows = [row for row in rows if not category or row["code"] == category]
    return request.app.state.templates.TemplateResponse(
        request,
        "categories.html",
        {
            "user": user,
            "rows": visible_rows,
            "months": months,
            "all_rows": rows,
            "expenses": expenses,
            "selected_category": category,
            "total": sum(row["spent"] for row in visible_rows),
            "month_label": "{}年{}月".format(today.year, today.month),
            "csrf_token": csrf.issue_token(request),
        },
    )
