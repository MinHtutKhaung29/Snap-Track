from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from app.shared import auth, csrf, db

router = APIRouter()

ERRORS = {
    "name_required": "名前を入力してください。",
    "current_password": "現在のパスワードが違います。",
    "password_mismatch": "新しいパスワードが一致しません。",
    "password_short": "パスワードは8文字以上にしてください。",
}


def _render(request, user, error=None, saved=False, password_saved=False, status_code=200):
    has_created_at = db.fetch_one(
        "SELECT 1 AS present FROM information_schema.columns "
        "WHERE table_schema = DATABASE() AND table_name = %s AND column_name = %s",
        ("users", "created_at"),
    )
    columns = "name, email, created_at" if has_created_at else "name, email"
    profile = db.fetch_one(
        "SELECT " + columns + " FROM users WHERE user_id = %s",
        (user["user_id"],),
    )
    return request.app.state.templates.TemplateResponse(
        request,
        "account.html",
        {
            "user": profile or user,
            "joined_at": profile.get("created_at") if profile and has_created_at else None,
            "csrf_token": csrf.issue_token(request),
            "error": error,
            "saved": saved,
            "password_saved": password_saved,
        },
        status_code=status_code,
    )


@router.get("/account")
def account_page(request: Request, saved: str = "", password_saved: str = ""):
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    return _render(request, user, saved=saved == "1", password_saved=password_saved == "1")


@router.post("/account")
def account_submit(
    request: Request,
    action: str = Form(""),
    name: str = Form(""),
    current_password: str = Form(""),
    new_password: str = Form(""),
    password_confirm: str = Form(""),
    csrf_token: str = Form(""),
):
    csrf.verify_token(request, csrf_token)
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)

    if action == "update_name":
        name = name.strip()
        if not name:
            return _render(request, user, error=ERRORS["name_required"], status_code=400)
        db.execute("UPDATE users SET name = %s WHERE user_id = %s", (name, user["user_id"]))
        return RedirectResponse("/account?saved=1", status_code=303)

    if action == "update_password":
        row = db.fetch_one("SELECT password_hash FROM users WHERE user_id = %s", (user["user_id"],))
        if not row or not auth.verify_password(current_password, row["password_hash"]):
            return _render(request, user, error=ERRORS["current_password"], status_code=400)
        if new_password != password_confirm:
            return _render(request, user, error=ERRORS["password_mismatch"], status_code=400)
        if len(new_password) < 8:
            return _render(request, user, error=ERRORS["password_short"], status_code=400)
        db.execute(
            "UPDATE users SET password_hash = %s WHERE user_id = %s",
            (auth.hash_password(new_password), user["user_id"]),
        )
        return RedirectResponse("/account?password_saved=1", status_code=303)

    return RedirectResponse("/account", status_code=303)
