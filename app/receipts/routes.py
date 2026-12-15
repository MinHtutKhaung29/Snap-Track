import json
import mimetypes
import os
from datetime import timedelta, timezone

import anyio
import mysql.connector
from fastapi import APIRouter, Form, Request
from fastapi.responses import FileResponse, RedirectResponse, Response
from python_multipart.multipart import parse_options_header
from starlette.datastructures import FormData, UploadFile
from starlette.formparsers import FormParser, MultiPartException, MultiPartParser

from app.chat import service, tools as toolbox
from app.receipts import extract, storage
from app.shared import ai, auth, csrf, db
from app.shared.config import settings
from app.shared.format import jp_date

router = APIRouter()
JST = timezone(timedelta(hours=9))
UPLOAD_BODY_OVERHEAD = 64 * 1024
REFUSAL_BODY = "写真を自動で記録できませんでした。金額とお店を送ってください。"

ERROR_MESSAGES = {
    "missing_date": "日付を入れてください",
    "invalid": "入力内容を確認してください",
    "upload": "写真を自動で記録できませんでした。金額とお店を送ってください。",
    "empty": "写真を選んでください。",
    "too_large": "画像が大きすぎます（12 MiBまで）",
    "not_an_image": "画像ファイルではありません。",
    "too_small": "画像が小さすぎます。",
    "not_payment": "支払いの写真ではありませんでした。",
    "multi_payment": "複数の支払いが写っています。",
    "missing_amount": "金額を読み取れませんでした。",
    "invalid_amount": "金額を読み取れませんでした。",
    "invalid_date": "日付を読み取れませんでした。",
    "future_date": "日付を読み取れませんでした。",
    "quota": "本日の読み取り回数の上限に達しました",
}

SAVED_RECEIPTS_SQL = (
    "SELECT r.receipt_id, r.uploaded_at, t.txn_date, t.amount, t.source "
    "FROM receipts r "
    "JOIN transactions t ON t.receipt_id = r.receipt_id AND t.user_id = r.user_id AND t.deleted_at IS NULL "
    "WHERE r.user_id = %s AND r.discarded_at IS NULL "
    "ORDER BY r.uploaded_at DESC, r.receipt_id DESC"
)


class _BodyTooLarge(Exception):
    pass


async def _parse_form(request, max_bytes):
    content_type_header = request.headers.get("content-type")
    content_type, _ = parse_options_header(content_type_header)

    async def limited_stream():
        seen = 0
        async for chunk in request.stream():
            seen += len(chunk)
            if seen > max_bytes:
                raise _BodyTooLarge()
            yield chunk

    if content_type == b"multipart/form-data":
        parser = MultiPartParser(request.headers, limited_stream(), max_files=2, max_fields=10)
        return await parser.parse()
    if content_type == b"application/x-www-form-urlencoded":
        parser = FormParser(request.headers, limited_stream(), max_fields=10)
        return await parser.parse()
    return FormData()

QUEUE_SQL = (
    "SELECT r.receipt_id, r.image_path, r.uploaded_at, r.read_status, r.extracted "
    "FROM receipts r WHERE r.user_id = %s AND r.discarded_at IS NULL "
    "AND r.read_status = 'done' "
    "AND NOT EXISTS (SELECT 1 FROM transactions t WHERE t.receipt_id = r.receipt_id AND t.deleted_at IS NULL) "
    "ORDER BY r.uploaded_at"
)


def _templates(request):
    return request.app.state.templates


def _categories():
    return db.fetch_all("SELECT code, category_name FROM categories WHERE kind = 'expense' ORDER BY sort_order")


def _pending(user_id):
    rows = db.fetch_all(QUEUE_SQL, (user_id,))
    for row in rows:
        data = row["extracted"]
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except ValueError:
                data = {}
        data = data or {}
        row["id"] = row["receipt_id"]
        row["image_url"] = f"/receipts/{row['receipt_id']}/image"
        row["amount"] = data.get("amount")
        row["date"] = data.get("date")
        row["shop"] = data.get("shop") or data.get("source")
        row["category_code"] = data.get("category_code")
        row["data"] = data
        row["caption_proposal"] = data.get("proposal_kind") == "caption_purchase"
    return rows


def _saved_receipts(user_id):
    rows = db.fetch_all(SAVED_RECEIPTS_SQL, (user_id,))
    for row in rows:
        try:
            row["date_label"] = jp_date(row["txn_date"])
        except Exception:
            row["date_label"] = str(row.get("txn_date") or "")
    return rows


def _remove_file(relative):
    if not relative:
        return
    try:
        os.remove(storage.absolute_path(relative))
    except (OSError, storage.UploadError):
        pass


def _refuse_in_chat(user_id, body=REFUSAL_BODY):
    service.store(user_id, "assistant", body, {"type": "text"})
    return RedirectResponse("/chat", status_code=303)


@router.get("/receipts")
def queue(request: Request):
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    return _render_queue(request, user)


def _card_state(data, override, force_ask=False):
    payment = data.get("is_payment")
    if payment is None:
        payment = data.get("is_receipt", True)
    typed = str(override.get("amount") or "")
    display = int(typed) if typed.isdigit() else (data.get("amount") if payment else None)
    dated = data.get("date") or override.get("date")
    return {
        "mode": "ready" if (payment and display and dated and not force_ask) else "ask",
        "display_amount": display,
        "want_amount": not display,
        "want_date": not dated,
    }


def _render_queue(request, user, error_message=None, override=None, status_code=200, force_ask=False):

    return _templates(request).TemplateResponse(
        request,
        "receipts.html",
        {
            "user": user,
            "receipts": _saved_receipts(user["user_id"]),
            "pending": _pending(user["user_id"]),
            "categories": _categories(),
            "error_message": error_message,
            "csrf_token": csrf.issue_token(request),
        },
        status_code=status_code,
    )


@router.post("/receipts/upload")
def upload(request: Request):
    upload_max_bytes = settings.upload_max_bytes
    max_body_bytes = upload_max_bytes + UPLOAD_BODY_OVERHEAD
    raw_length = request.headers.get("content-length")
    if raw_length is not None:
        try:
            content_length = int(raw_length)
        except ValueError:
            return Response(status_code=400)
        if content_length < 0:
            return Response(status_code=400)
        if content_length > max_body_bytes:
            return Response(ERROR_MESSAGES["too_large"], status_code=413, media_type="text/plain")
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    form = None
    try:
        try:
            form = anyio.from_thread.run(_parse_form, request, max_body_bytes)
        except _BodyTooLarge:
            return Response(ERROR_MESSAGES["too_large"], status_code=413, media_type="text/plain")
        except MultiPartException:
            csrf.verify_token(request, "")
            return _refuse_in_chat(user["user_id"])
        csrf_token = form.get("csrf_token") or ""
        csrf.verify_token(request, csrf_token)
        upload_key = (form.get("upload_key") or "").strip()
        if not service.valid_turn_key(upload_key):
            return Response(status_code=400)
        messages = form.getlist("message")
        caption = messages[0] if len(messages) == 1 and isinstance(messages[0], str) else None
        caption_kind, caption_amount = extract.parse_purchase_caption(caption)
        photo = form.get("photo")
        if photo is None or not isinstance(photo, UploadFile):
            return RedirectResponse("/chat", status_code=303)
        data = storage.read_bounded(photo.file, upload_max_bytes)
        if len(data) > upload_max_bytes:
            return _refuse_in_chat(user["user_id"], ERROR_MESSAGES["too_large"])
    finally:
        if form is not None:
            anyio.from_thread.run(form.close)
    existing = db.fetch_one(
        "SELECT receipt_id FROM receipts WHERE user_id = %s AND upload_key = %s",
        (user["user_id"], upload_key),
    )
    if existing is not None:
        return RedirectResponse("/receipts", status_code=303)
    try:
        relative, size, dimensions = storage.save_receipt_image(data)
    except storage.UploadError as exc:
        return _refuse_in_chat(user["user_id"], ERROR_MESSAGES.get(str(exc), ERROR_MESSAGES["upload"]))
    if not ai.reserve_quota(user["user_id"]):
        _remove_file(relative)
        return _refuse_in_chat(user["user_id"], ERROR_MESSAGES["quota"])
    try:
        result = (
            extract.read_receipt(relative, caption_eligible=True)
            if caption_kind is not None
            else extract.read_receipt(relative)
        )
    except Exception:
        _remove_file(relative)
        return _refuse_in_chat(user["user_id"])
    ok, reason = extract.photo_gate(result)
    if not ok:
        if reason == "multi_payment" or not caption_kind or not extract.valid_caption_proposal(result):
            _remove_file(relative)
            return _refuse_in_chat(user["user_id"], ERROR_MESSAGES.get(reason, ERROR_MESSAGES["upload"]))
        resolved_amount = caption_amount if caption_amount is not None else result.get("visible_price")
        if not extract.valid_yen_amount(resolved_amount):
            _remove_file(relative)
            return _refuse_in_chat(user["user_id"], ERROR_MESSAGES.get(reason, ERROR_MESSAGES["upload"]))
        category = result.get("category_code")
        if category not in extract.CATEGORY_CODES:
            category = "other"
        if category == "other" and result.get("purchase_photo_kind") == "beverage_item":
            category = "food"
        result.update({
            "proposal_kind": "caption_purchase",
            "amount": resolved_amount,
            "date": toolbox.today_jst().isoformat(),
            "source": None,
            "category_code": category,
            "is_payment": False,
            "single_payment": False,
            "evidence_type": "other",
        })
    try:
        with db.cursor(commit=True) as cur:
            cur.execute(
                "INSERT INTO receipts (user_id, upload_key, image_path, read_status, extracted) "
                "VALUES (%s, %s, %s, 'done', %s)",
                (user["user_id"], upload_key, relative, json.dumps(result, ensure_ascii=False)),
            )
            service.insert_reply(
                cur,
                user["user_id"],
                "写真を確認待ちにしました。内容を確認して保存してください。",
                {"type": "text"},
            )
    except mysql.connector.IntegrityError as exc:
        _remove_file(relative)
        if exc.errno == 1062:
            return RedirectResponse("/receipts", status_code=303)
        raise
    except Exception:
        _remove_file(relative)
        raise
    return RedirectResponse("/receipts", status_code=303)


@router.get("/receipts/{receipt_id}/image")
def image(request: Request, receipt_id: int):
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    row = db.fetch_one(
        "SELECT image_path FROM receipts WHERE receipt_id = %s AND user_id = %s",
        (receipt_id, user["user_id"]),
    )
    if not row:
        return RedirectResponse("/receipts", status_code=303)
    try:
        path = storage.absolute_path(row["image_path"])
    except storage.UploadError:
        return RedirectResponse("/receipts", status_code=303)
    return FileResponse(path, media_type=mimetypes.guess_type(path)[0] or "application/octet-stream")


@router.post("/receipts/{receipt_id}/save")
def save(
    request: Request,
    receipt_id: int,
    amount: str = Form(""),
    date: str = Form(""),
    shop: str = Form(""),
    category_code: str = Form(""),
    csrf_token: str = Form(""),
):
    csrf.verify_token(request, csrf_token)
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    row = db.fetch_one(
        "SELECT receipt_id, extracted FROM receipts WHERE receipt_id = %s AND user_id = %s "
        "AND discarded_at IS NULL AND read_status = 'done'",
        (receipt_id, user["user_id"]),
    )
    if not row:
        return RedirectResponse("/receipts", status_code=303)
    stored = row["extracted"]
    if isinstance(stored, str):
        try:
            stored = json.loads(stored)
        except ValueError:
            stored = {}
    stored = stored or {}
    kept = {"amount": amount, "date": date, "shop": shop, "category_code": category_code}
    resolved_date = (date or "").strip() or str(stored.get("date") or "").strip()
    if not resolved_date:
        return _render_queue(
            request, user, error_message=ERROR_MESSAGES["missing_date"], override=kept, status_code=400
        )
    payment = stored.get("is_payment")
    if payment is None:
        payment = stored.get("is_receipt", True)
    args = {
        "amount": amount or (stored.get("amount") if payment else None),
        "date": resolved_date,
        "source": shop or stored.get("shop") or stored.get("source"),
        "category_code": category_code or stored.get("category_code") or "other",
    }
    try:
        normalized = toolbox.validate("record_expense", args)
    except toolbox.ToolError:
        return _render_queue(
            request, user, error_message=ERROR_MESSAGES["invalid"], override=kept, status_code=400
        )
    with db.cursor(commit=True) as cur:
        cur.execute(
            "SELECT receipt_id FROM receipts WHERE receipt_id = %s AND user_id = %s "
            "AND discarded_at IS NULL AND read_status = 'done' FOR UPDATE",
            (receipt_id, user["user_id"]),
        )
        locked = cur.fetchone()
        if not locked:
            return RedirectResponse("/receipts", status_code=303)
        cur.execute(
            "SELECT txn_id FROM transactions WHERE receipt_id = %s AND user_id = %s AND deleted_at IS NULL",
            (receipt_id, user["user_id"]),
        )
        if cur.fetchone():
            return RedirectResponse("/receipts", status_code=303)
        saved = service.save_in_cursor(
            cur, normalized, user["user_id"], source_kind="photo", receipt_id=receipt_id
        )
        cur.execute(
            "UPDATE receipts SET read_status = 'done' WHERE receipt_id = %s AND user_id = %s",
            (receipt_id, user["user_id"]),
        )
    return RedirectResponse("/receipts", status_code=303)


@router.post("/receipts/{receipt_id}/discard")
def discard(request: Request, receipt_id: int, csrf_token: str = Form("")):
    csrf.verify_token(request, csrf_token)
    user = auth.current_user(request)
    if user is None:
        return RedirectResponse("/login", status_code=303)
    db.execute(
        "UPDATE receipts SET discarded_at = NOW() WHERE receipt_id = %s AND user_id = %s AND discarded_at IS NULL",
        (receipt_id, user["user_id"]),
    )
    return RedirectResponse("/receipts?discarded=1", status_code=303)
