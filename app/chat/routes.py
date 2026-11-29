import json

from fastapi import APIRouter, Form, Request
from fastapi.responses import JSONResponse, RedirectResponse

from app.chat import service, tools
from app.shared import auth, csrf, db

router = APIRouter()

COMMITMENT_CARD_TYPES = (
    "commitment_proposal",
    "commitment_payment",
    "commitment",
    "commitment_undone",
)
PENDING_TYPES = ("commitment_proposal", "commitment_payment")


def _templates(request):
    return request.app.state.templates


def _uid(user):
    return user["user_id"]


def _owned_rows(user_id, message_ids):
    wanted = [value for value in message_ids if value]
    if not wanted:
        return []
    rows = db.fetch_all(
        "SELECT message_id, role, body, payload, created_at FROM chat_message "
        "WHERE user_id = %s AND message_id IN (" + ", ".join(["%s"] * len(wanted)) + ") ORDER BY message_id",
        tuple([user_id] + wanted),
    )
    for row in rows:
        row["payload"] = service.message_payload(row)
    return rows


def _render_rows(request, rows, csrf_token, categories):
    env = request.app.state.templates.env
    default_partial = env.get_template("_msg.html")
    commitment_partial = env.get_template("_commitment_msg.html")
    return "".join(
        (
            commitment_partial
            if (row.get("payload") or {}).get("type") in COMMITMENT_CARD_TYPES
            else default_partial
        ).render(
            m=row,
            csrf_token=csrf_token,
            categories=categories,
            show_time=index == len(rows) - 1 or rows[index + 1]["role"] != row["role"],
        )
        for index, row in enumerate(rows)
    )


def _turn_response(request, user_id, result, csrf_token, status_code=200):
    rows = _owned_rows(
        user_id,
        [result.get("refresh_message_id"), result.get("user_message_id"), result.get("reply_message_id")],
    )
    categories = db.fetch_all(
        "SELECT code, category_name FROM categories WHERE kind = 'expense' ORDER BY sort_order"
    )
    return JSONResponse(
        {
            "ok": bool(result.get("ok")),
            "type": result.get("type"),
            "error": result.get("error"),
            "retryable": bool(result.get("retryable")),
            "turn_key": result.get("key"),
            "user_message_id": result.get("user_message_id"),
            "reply_message_id": result.get("reply_message_id"),
            "refresh_message_id": result.get("refresh_message_id"),
            "html": _render_rows(request, rows, csrf_token, categories),
        },
        status_code=status_code,
    )


@router.get("/chat")
def chat_page(request: Request):
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    uid = _uid(user)
    messages = service.thread(uid)
    categories = db.fetch_all(
        "SELECT code, category_name FROM categories WHERE kind = 'expense' ORDER BY sort_order"
    )
    return _templates(request).TemplateResponse(
        request,
        "chat.html",
        {
            "user": user,
            "messages": messages,
            "categories": categories,
            "today": tools.today_jst(),
            "csrf_token": csrf.issue_token(request),
            "turn_key": service.new_turn_key(),
            "upload_key": service.new_turn_key(),
            "draft": service.recoverable_draft(uid),
        },
    )


@router.post("/chat/send")
def chat_send_json(
    request: Request,
    message: str = Form(""),
    turn_key: str = Form(""),
    csrf_token: str = Form(""),
):
    csrf.verify_token(request, csrf_token)
    user = auth.current_user(request)
    if user is None:
        return JSONResponse({"ok": False, "error": "auth"}, status_code=401)
    uid = _uid(user)
    result = service.handle_turn(uid, message, (turn_key or "").strip() or None)
    if result.get("error") == "conflict":
        return _turn_response(request, uid, result, csrf_token, status_code=409)
    if result.get("error") == "invalid_key":
        return JSONResponse({"ok": False, "error": "invalid_key", "retryable": False}, status_code=400)
    return _turn_response(request, uid, result, csrf_token)


@router.post("/chat")
def chat_send(
    request: Request,
    message: str = Form(""),
    turn_key: str = Form(""),
    csrf_token: str = Form(""),
):
    csrf.verify_token(request, csrf_token)
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    uid = _uid(user)
    draft = service.recoverable_draft(uid)
    submitted = (turn_key or "").strip()
    if draft and draft["text"] == (message or "").strip():
        key = draft["key"]
    elif service.valid_turn_key(submitted):
        key = submitted
    else:
        key = None
    service.handle_turn(uid, message, key)
    return RedirectResponse("/chat", status_code=303)


@router.post("/chat/confirm/{message_id}")
def chat_confirm(
    request: Request,
    message_id: int,
    amount: str = Form(""),
    date: str = Form(""),
    category_code: str = Form(""),
    csrf_token: str = Form(""),
):
    csrf.verify_token(request, csrf_token)
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    service.confirm(
        _uid(user),
        message_id,
        {"amount": amount, "date": date, "category_code": category_code},
    )
    return RedirectResponse("/chat", status_code=303)


@router.post("/chat/cancel/{message_id}")
def chat_cancel(request: Request, message_id: int, csrf_token: str = Form("")):
    csrf.verify_token(request, csrf_token)
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    row = db.fetch_one(
        "SELECT payload FROM chat_message WHERE message_id = %s AND user_id = %s",
        (message_id, _uid(user)),
    )
    if row and row["payload"]:
        payload = json.loads(row["payload"]) if isinstance(row["payload"], str) else row["payload"]
        if payload.get("type") in PENDING_TYPES and payload.get("status") == "pending":
            payload["status"] = "canceled"
            db.execute(
                "UPDATE chat_message SET body = %s, payload = %s WHERE message_id = %s AND user_id = %s",
                ("キャンセルしました。", json.dumps(payload, ensure_ascii=False), message_id, _uid(user)),
            )
    return RedirectResponse("/chat", status_code=303)


@router.post("/chat/commitments/undo/{message_id}")
def chat_undo_creation(request: Request, message_id: int, csrf_token: str = Form("")):
    csrf.verify_token(request, csrf_token)
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    service.undo_creation(_uid(user), message_id)
    return RedirectResponse("/chat", status_code=303)


@router.post("/undo/{txn_id}")
def undo(request: Request, txn_id: int, csrf_token: str = Form("")):
    csrf.verify_token(request, csrf_token)
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    service.undo_transaction(_uid(user), txn_id)
    return RedirectResponse("/chat", status_code=303)
