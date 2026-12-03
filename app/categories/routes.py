from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from app.shared import auth, csrf, db

router = APIRouter()
JST = timezone(timedelta(hours=9))

SPEND_SQL = (
    "SELECT c.code, c.category_name, COALESCE(SUM(t.amount), 0) AS spent "
    "FROM categories c "
    "LEFT JOIN transactions t ON t.category_id = c.category_id AND t.user_id = %s "
    "AND t.kind = 'expense' AND t.deleted_at IS NULL AND t.txn_date BETWEEN %s AND %s "
    "WHERE c.kind = 'expense' "
    "GROUP BY c.category_id, c.code, c.category_name, c.sort_order "
    "ORDER BY c.sort_order, c.code"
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
def categories_page(request: Request):
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    today = datetime.now(JST).date()
    start, end = month_bounds(today)
    rows = db.fetch_all(SPEND_SQL, (user["user_id"], start, end))
    return request.app.state.templates.TemplateResponse(
        request,
        "categories.html",
        {
            "user": user,
            "rows": rows,
            "total": sum(row["spent"] for row in rows),
            "month_label": "{}年{}月".format(today.year, today.month),
            "csrf_token": csrf.issue_token(request),
        },
    )
