import json
import re
import secrets
from datetime import date

LAST_TIMINGS = {}

from app.commitments import store as commitment_store
from app.shared import ai, db
from app.shared.format import jp_date
from app.chat import tools as toolbox

HISTORY_LIMIT = 20
FACT_LIMIT = 20
UNDO_EXPIRED_BODY = "24時間を過ぎた記録は取り消せません。"
COMMITMENT_CONTEXT_LIMIT = 10
TURN_KEY = re.compile(r"[0-9a-f]{32}\Z")
PROVIDER_ERROR = "provider"
AMOUNT_ASK_BODY = "金額を教えてください。"
AMOUNT_WRONG_BODY = "その金額はメッセージにありません。金額を数字でもう一度教えてください。"
DATE_WRONG_BODY = "その日付では記録できません。いつの記録かもう一度教えてください。"
INVALID_BODY = "うまく理解できませんでした。金額と日付をもう一度教えてください。"
COMMITMENT_INVALID_BODY = "支払い予定を作成できませんでした。内容をもう一度教えてください。"
STALE_DATE_BODY = "初回の日付が変わりました。支払い予定をもう一度送ってください。"
STALE_CATEGORY_BODY = "カテゴリが変わりました。支払い予定をもう一度送ってください。"
CORRECTION_ACK_BODY = "記録を直しました。"
CORRECTION_NOT_FOUND_BODY = "直せる記録が見つかりませんでした。"
CORRECTION_SAME_AMOUNT_BODY = "現在の金額と同じです。新しい金額を教えてください。"
CORRECTION_INVALID_BODY = "修正内容を確認できませんでした。もう一度教えてください。"
CORRECTION_ASK_BODY = "直す項目（金額・店名・カテゴリ）と新しい値を教えてください。"

CORRECTION_MISSING_QUESTION = {
    "amount": "新しい金額を教えてください。",
    "source": "正しい店名を教えてください。",
    "category_code": "正しいカテゴリを教えてください。",
}

CORRECTION_JP_FIELD = re.compile(r"金額|店名|お店|分類|カテゴリ")
CORRECTION_JP_VERB = re.compile(r"違う|間違い|直して|変更")
CORRECTION_EN_FIELD = re.compile(r"\b(?:amount|shop|category)\b", re.IGNORECASE)
CORRECTION_EN_VERB = re.compile(r"\b(?:wrong|correct|change)\b", re.IGNORECASE)

CREATION_MISSING_QUESTION = (
    ("title", "何の支払いか教えてください。"),
    ("months", "何回払いか教えてください。"),
    ("due_day", "毎月何日に支払うか教えてください。"),
    ("start_date", "いつから始めるか教えてください。"),
    ("category_code", "カテゴリを教えてください。"),
)

SYSTEM = (
    "あなたは個人のお金管理アプリ「Snap & Track」の中のアシスタントです。"
    "今日は {today} です。ユーザーは日本語・英語・混在で話します。"
    "使った金額やもらった金額を伝えられたら、その金額で record_expense か record_income を呼んでください。"
    "金額はその発言に書かれた数字だけを使い、推測してはいけません。"
    "直前の記録の金額・店名・カテゴリを直すときは、新しい記録を作らず correct_expense を呼んでください。"
    "correct_expense には直す項目名（fields）と新しい値だけを渡し、IDや古い金額は渡してはいけません。"
    "新しい値が書かれていないときはツールを呼ばず、その項目だけを1文で短く聞き返してください。"
    "日付とカテゴリは文脈から決めてよく、日付を聞き返してはいけません。"
    "毎月の支払いや分割払いの登録には create_bill か create_installment を使い、金額（分割は総額）は発言に書かれた数字だけを使ってください。"
    "支払日や回数など必要な情報が足りなければ1文だけ短く質問してください。"
    "開始日の指定がなければ今日を開始日にしてください。開始日を聞き返してはいけません。"
    "ツールを呼ばずに「登録しました」と書いてはいけません。"
    "合計や履歴の質問には query_money か search_history を使ってください。"
    "お金を記録する話か、質問か、覚えておく話かを見分けてください。"
    "カテゴリが2つ以上あり得る場合だけ、記録する前に ask_user で1回だけ確認してください。"
    "カテゴリは次のコードだけを使います: expense=food,transport,daily,social,utility,other / income=salary,support,other_income。"
    "家賃の支払い予定ではタイトルに「家賃」または「賃料」を残し、カテゴリは other を使ってください。"
    "雑談やお金と関係ない質問には、お金の記録を手伝うことだけできると短く答えてください。"
    "返答は日本語で、1〜2文の短い文にしてください。"
)

COMMITMENT_CONTEXT = (
    "ユーザーの支払い予定（有効）:\n{lines}\n"
    "支払ったと報告されたら mark_paid を commitment_id 付きで呼んでください。"
    "この一覧に無い id を作ってはいけません。支払い予定の登録は create_bill か create_installment です。"
)

FACT_CONTEXT = (
    "ユーザーについて覚えていること:\n{lines}\n"
    "これは参考にしてよいですが、金額と日付の根拠にしてはいけません。"
)

PAYMENT_ERROR_BODY = {
    "commitment not found": "対象の支払い予定が見つかりません。支払い予定から選んでください。",
    "commitment is not active": "この支払い予定は完了しています。",
    "payment is stale": "予定が更新されました。もう一度確認してください。",
    "payment is not due yet": "支払期日はまだ来ていません。",
}


def schedule_label(kind, due_day, months):
    if kind == "installment":
        return "毎月{}日・{}回払い".format(due_day, months)
    return "毎月{}日".format(due_day)


def commitment_lines(rows):
    lines = []
    for row in rows:
        if row["months"] is not None:
            count = "{}/{}回".format(row["paid_count"], row["months"])
        else:
            count = "{}回".format(row["paid_count"])
        lines.append(
            "#{} {} ¥{:,} 期日{} {}".format(
                row["id"], row["title"], row["next_amount"], row["next_due_date"].isoformat(), count
            )
        )
    return lines


def system_prompt(user_id):
    prompt = SYSTEM.format(today=toolbox.today_jst().isoformat())
    facts = load_facts(user_id)
    if facts:
        prompt += FACT_CONTEXT.format(lines="\n".join(fact_lines(facts)))
    rows = commitment_store.list_commitments(user_id, "active", limit=COMMITMENT_CONTEXT_LIMIT)
    if not rows:
        return prompt
    return prompt + COMMITMENT_CONTEXT.format(lines="\n".join(commitment_lines(rows)))


def load_facts(user_id):
    return db.fetch_all(
        "SELECT topic, value FROM memory_fact WHERE user_id = %s ORDER BY topic LIMIT %s",
        (user_id, FACT_LIMIT),
    )


def fact_lines(rows):
    return ["- " + toolbox.FACT_LABEL.get(row["topic"], row["topic"]) + ": " + row["value"] for row in rows]


def new_turn_key():
    return secrets.token_hex(16)


def valid_turn_key(value):
    return isinstance(value, str) and TURN_KEY.fullmatch(value) is not None


def message_payload(row):
    value = row.get("payload") if row is not None else None
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {}
    return value if isinstance(value, dict) else {}


def turn_contents(user_id, anchor):
    rows = db.fetch_all(
        "SELECT role, body, payload FROM chat_message WHERE user_id = %s AND message_id < %s "
        "ORDER BY message_id DESC LIMIT %s",
        (user_id, anchor["message_id"], HISTORY_LIMIT),
    )
    rows.reverse()
    contents = []
    for row in rows:
        payload = message_payload(row)
        if row["role"] == "user" and payload.get("type") == "turn" and payload.get("state") != "done":
            continue
        role = "user" if row["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": row["body"]}]})
    contents.append({"role": "user", "parts": [{"text": anchor["body"]}]})
    return contents


def store(user_id, role, body, payload=None):
    message_id = db.execute(
        "INSERT INTO chat_message (user_id, role, body, payload) VALUES (%s, %s, %s, %s)",
        (user_id, role, body, json.dumps(payload, ensure_ascii=False) if payload else None),
    )
    return message_id


def insert_reply(cur, user_id, body, payload):
    cur.execute(
        "INSERT INTO chat_message (user_id, role, body, payload) VALUES (%s, 'assistant', %s, %s)",
        (user_id, body, json.dumps(payload, ensure_ascii=False)),
    )
    return cur.lastrowid


def thread(user_id):
    rows = db.fetch_all(
        "SELECT message_id, role, body, payload, created_at FROM chat_message WHERE user_id = %s ORDER BY message_id",
        (user_id,),
    )
    for row in rows:
        row["payload"] = message_payload(row) or None
    return rows


def claim_turn(user_id, key, text):
    with db.cursor(commit=True) as cur:
        cur.execute("SELECT user_id FROM users WHERE user_id = %s FOR UPDATE", (user_id,))
        if cur.fetchone() is None:
            return {"error": "missing_user"}
        cur.execute(
            "SELECT message_id, body, created_at, payload FROM chat_message WHERE user_id = %s "
            "AND role = 'user' AND JSON_UNQUOTE(JSON_EXTRACT(payload, '$.type')) = 'turn' "
            "AND JSON_UNQUOTE(JSON_EXTRACT(payload, '$.key')) = %s FOR UPDATE",
            (user_id, key),
        )
        row = cur.fetchone()
        if row is not None:
            payload = message_payload(row)
            return {
                "conflict": row["body"] != text,
                "message_id": row["message_id"],
                "body": row["body"],
                "created_at": row["created_at"],
                "payload": payload,
                "state": payload.get("state") or "open",
                "key": key,
            }
        cur.execute(
            "INSERT INTO chat_message (user_id, role, body, payload) VALUES (%s, 'user', %s, %s)",
            (user_id, text, json.dumps({"type": "turn", "key": key, "state": "open"}, ensure_ascii=False)),
        )
        message_id = cur.lastrowid
        cur.execute(
            "SELECT created_at FROM chat_message WHERE message_id = %s AND user_id = %s",
            (message_id, user_id),
        )
        created_at = cur.fetchone()["created_at"]
    return {
        "conflict": False,
        "message_id": message_id,
        "body": text,
        "created_at": created_at,
        "payload": {"type": "turn", "key": key, "state": "open"},
        "state": "open",
        "key": key,
    }


def fail_turn(user_id, message_id):
    with db.cursor(commit=True) as cur:
        cur.execute(
            "SELECT payload FROM chat_message WHERE message_id = %s AND user_id = %s AND role = 'user' FOR UPDATE",
            (message_id, user_id),
        )
        row = cur.fetchone()
        if row is None:
            return False
        payload = message_payload(row)
        if payload.get("state") == "done":
            return False
        payload["state"] = "failed"
        cur.execute(
            "UPDATE chat_message SET payload = %s WHERE message_id = %s AND user_id = %s",
            (json.dumps(payload, ensure_ascii=False), message_id, user_id),
        )
    return True


def recoverable_draft(user_id):
    row = db.fetch_one(
        "SELECT message_id, body, payload FROM chat_message WHERE user_id = %s AND role = 'user' "
        "AND JSON_UNQUOTE(JSON_EXTRACT(payload, '$.type')) = 'turn' ORDER BY message_id DESC LIMIT 1",
        (user_id,),
    )
    if row is None:
        return None
    payload = message_payload(row)
    if payload.get("state") != "failed":
        return None
    return {"message_id": row["message_id"], "text": row["body"], "key": payload.get("key")}


def turn_result(
    anchor,
    reply_payload,
    reply_id,
    txn_id=None,
    replayed=False,
    commitment_id=None,
    refresh_message_id=None,
):
    result = {
        "ok": True,
        "type": reply_payload.get("type") or "text",
        "retryable": False,
        "replayed": replayed,
        "key": anchor["key"],
        "user_message_id": anchor["message_id"],
        "reply_message_id": reply_id,
        "txn_id": txn_id,
    }
    if commitment_id is not None:
        result["commitment_id"] = commitment_id
    if refresh_message_id is not None:
        result["refresh_message_id"] = refresh_message_id
    return result


def replay_turn(user_id, anchor):
    reply_id = anchor["payload"].get("reply_id")
    refresh_message_id = anchor["payload"].get("refresh_message_id")
    reply = None
    if reply_id:
        reply = db.fetch_one(
            "SELECT payload FROM chat_message WHERE message_id = %s AND user_id = %s",
            (reply_id, user_id),
        )
    reply_payload = message_payload(reply)
    txn_id = (reply_payload.get("txn") or {}).get("txn_id")
    if txn_id is None and refresh_message_id:
        refreshed = db.fetch_one(
            "SELECT payload FROM chat_message WHERE message_id = %s AND user_id = %s",
            (refresh_message_id, user_id),
        )
        txn_id = (message_payload(refreshed).get("txn") or {}).get("txn_id")
    commitment_id = (reply_payload.get("commitment") or {}).get("id")
    return turn_result(
        anchor,
        reply_payload,
        reply_id,
        txn_id,
        replayed=True,
        commitment_id=commitment_id,
        refresh_message_id=refresh_message_id,
    )


def handle_turn(user_id, text, turn_key=None):
    text = (text or "").strip()
    if not text:
        return {"ok": False, "error": "empty", "retryable": False}
    if turn_key is None:
        turn_key = new_turn_key()
    elif not valid_turn_key(turn_key):
        return {"ok": False, "error": "invalid_key", "retryable": False}

    anchor = claim_turn(user_id, turn_key, text)
    if anchor.get("error"):
        return {"ok": False, "error": anchor["error"], "retryable": False}
    if anchor["conflict"]:
        return {
            "ok": False,
            "error": "conflict",
            "retryable": False,
            "key": turn_key,
            "user_message_id": anchor["message_id"],
            "reply_message_id": None,
        }
    if anchor["state"] == "done":
        return replay_turn(user_id, anchor)

    if not ai.reserve_quota(user_id):
        fail_turn(user_id, anchor["message_id"])
        return {
            "ok": False,
            "error": "quota",
            "message": "本日のAI利用上限に達しました。上限は明日リセットされます。",
            "retryable": False,
            "key": turn_key,
            "user_message_id": anchor["message_id"],
            "reply_message_id": None,
        }

    contents = turn_contents(user_id, anchor)
    try:
        result = ai.generate(system_prompt(user_id), contents, tool_defs())
    except ai.AIError:
        fail_turn(user_id, anchor["message_id"])
        return {
            "ok": False,
            "error": PROVIDER_ERROR,
            "retryable": True,
            "key": turn_key,
            "user_message_id": anchor["message_id"],
            "reply_message_id": None,
        }

    outcome = prepare_turn(user_id, text, anchor["created_at"].date(), result)
    return finish_turn(user_id, anchor, outcome)


def finish_turn(user_id, anchor, outcome):
    message_id = anchor["message_id"]
    with db.cursor(commit=True) as cur:
        cur.execute(
            "SELECT payload FROM chat_message WHERE message_id = %s AND user_id = %s AND role = 'user' FOR UPDATE",
            (message_id, user_id),
        )
        row = cur.fetchone()
        if row is None:
            return {"ok": False, "error": "missing", "retryable": False, "key": anchor["key"]}
        payload = message_payload(row)
        if payload.get("state") == "done":
            return replay_turn(user_id, dict(anchor, payload=payload))
        txn_id = None
        commitment_id = None
        refresh_message_id = None
        if outcome["kind"] == "save":
            saved = save_in_cursor(cur, outcome["args"], user_id)
            txn_id = saved["txn_id"]
            body = "記録しました: " + describe(saved)
            reply = {"type": "saved", "txn": saved}
        elif outcome["kind"] == "correct":
            patch = outcome["patch"]
            target = find_correction_target_in_cursor(cur, user_id, for_update=True)
            pinned_msg = outcome.get("target_message_id")
            pinned_txn = outcome.get("target_txn_id")
            if target is None or (
                pinned_msg is not None
                and (target["message_id"] != pinned_msg or target["txn"]["txn_id"] != pinned_txn)
            ):
                body = CORRECTION_NOT_FOUND_BODY
                reply = {"type": "text"}
            elif "amount" in patch["fields"] and patch["amount"] == int(target["txn"]["amount"]):
                body = CORRECTION_SAME_AMOUNT_BODY
                reply = correction_request_payload(target, ["amount"])
                reply["type"] = "error"
                reply["code"] = "amount_unchanged"
            elif not toolbox.apply_correction_in_cursor(cur, user_id, target["txn"]["txn_id"], patch):
                body = CORRECTION_NOT_FOUND_BODY
                reply = {"type": "text"}
            else:
                updated_payload = dict(target["payload"])
                updated_txn = dict(updated_payload.get("txn") or {})
                if "amount" in patch["fields"]:
                    updated_txn["amount"] = patch["amount"]
                if "source" in patch["fields"]:
                    updated_txn["source"] = patch["source"]
                if "category_code" in patch["fields"]:
                    updated_txn["category"] = patch["category"]["category_name"]
                updated_payload["txn"] = updated_txn
                updated_body = "記録しました: " + describe(updated_txn)
                cur.execute(
                    "UPDATE chat_message SET body = %s, payload = %s WHERE message_id = %s AND user_id = %s",
                    (updated_body, json.dumps(updated_payload, ensure_ascii=False), target["message_id"], user_id),
                )
                refresh_message_id = target["message_id"]
                txn_id = target["txn"]["txn_id"]
                body = CORRECTION_ACK_BODY
                reply = {"type": "text"}
        elif outcome["kind"] == "payment":
            try:
                saved = commitment_store.mark_paid(
                    cur,
                    user_id,
                    outcome["commitment_id"],
                    date.fromisoformat(outcome["expected_due_date"]),
                    outcome["expected_last_txn_id"],
                    "chat",
                )
            except commitment_store.CommitmentError as exc:
                code = str(exc)
                body = PAYMENT_ERROR_BODY.get(code, "支払いを記録できませんでした。")
                reply = {"type": "error", "code": code}
            else:
                txn_id = saved["txn_id"]
                body = "支払いを記録しました: " + describe(saved)
                reply = {"type": "saved", "txn": saved}
        elif outcome["kind"] == "commitment":
            created = commitment_store.create_commitment(cur, user_id, outcome["spec"])
            commitment = commitment_card(created)
            commitment_id = commitment["id"]
            body = "支払い予定を作成しました: " + commitment["title"] + " ¥" + contract_amount(commitment["amount"])
            reply = {"type": "commitment", "commitment": commitment, "can_undo": True}
        elif outcome["kind"] == "fact":
            fact = outcome["fact"]
            cur.execute(
                "INSERT INTO memory_fact (user_id, topic, value) VALUES (%s, %s, %s) "
                "ON DUPLICATE KEY UPDATE value = VALUES(value)",
                (user_id, fact["topic"], fact["value"]),
            )
            body = "覚えました: " + fact["label"] + " = " + fact["value"]
            reply = {"type": "text"}
        else:
            body = outcome["body"]
            reply = outcome["payload"]
        reply_id = insert_reply(cur, user_id, body, reply)
        payload["state"] = "done"
        payload["reply_id"] = reply_id
        if refresh_message_id is not None:
            payload["refresh_message_id"] = refresh_message_id
        cur.execute(
            "UPDATE chat_message SET payload = %s WHERE message_id = %s AND user_id = %s",
            (json.dumps(payload, ensure_ascii=False), message_id, user_id),
        )
    return turn_result(
        anchor,
        reply,
        reply_id,
        txn_id,
        commitment_id=commitment_id,
        refresh_message_id=refresh_message_id,
    )


def is_correction_text(text):
    cleaned = toolbox.normalize(text)
    has_field = bool(CORRECTION_JP_FIELD.search(cleaned) or CORRECTION_EN_FIELD.search(cleaned))
    has_verb = bool(CORRECTION_JP_VERB.search(cleaned) or CORRECTION_EN_VERB.search(cleaned))
    return has_field and has_verb


def correction_fields_hint(text):
    cleaned = toolbox.normalize(text)
    fields = []
    if "金額" in cleaned or re.search(r"\bamount\b", cleaned, re.IGNORECASE):
        fields.append("amount")
    if "店名" in cleaned or "お店" in cleaned or re.search(r"\bshop\b", cleaned, re.IGNORECASE):
        fields.append("source")
    if "分類" in cleaned or "カテゴリ" in cleaned or re.search(r"\bcategory\b", cleaned, re.IGNORECASE):
        fields.append("category_code")
    return fields


def correction_question_reply(target, fields):
    wanted = [field for field in fields if field in toolbox.CORRECTION_FIELDS]
    if len(wanted) == 1:
        body = CORRECTION_MISSING_QUESTION[wanted[0]]
    else:
        body = CORRECTION_ASK_BODY
    payload = {
        "type": "text",
        "correction_request": {
            "message_id": target["message_id"],
            "txn_id": target["txn"]["txn_id"],
            "fields": wanted or list(toolbox.CORRECTION_FIELDS),
        },
    }
    return {"kind": "reply", "body": body, "payload": payload}


def correction_request_payload(target, fields):
    return {
        "type": "text",
        "correction_request": {
            "message_id": target["message_id"],
            "txn_id": target["txn"]["txn_id"],
            "fields": list(fields),
        },
    }


def correction_reask_reply(target, body, code):
    payload = correction_request_payload(target, ["amount"])
    payload["type"] = "error"
    payload["code"] = code
    return {"kind": "reply", "body": body, "payload": payload}


def last_correction_request(user_id):
    row = db.fetch_one(
        "SELECT message_id, payload FROM chat_message "
        "WHERE user_id = %s AND role = 'assistant' ORDER BY message_id DESC LIMIT 1",
        (user_id,),
    )
    if row is None:
        return None
    req = message_payload(row).get("correction_request")
    if not isinstance(req, dict):
        return None
    if not toolbox.is_int(req.get("message_id")) or not toolbox.is_int(req.get("txn_id")):
        return None
    fields = req.get("fields")
    if not isinstance(fields, list) or not fields:
        return None
    if any(not isinstance(field, str) or field not in toolbox.CORRECTION_FIELDS for field in fields):
        return None
    return req


def match_expense_category_code(text):
    cleaned = toolbox.normalize(text).strip()
    if not cleaned:
        return None
    rows = db.fetch_all("SELECT code, category_name FROM categories WHERE kind = 'expense'")
    lowered = cleaned.casefold()
    exact = []
    contained = []
    for row in rows:
        code = row["code"]
        name = toolbox.normalize(row["category_name"])
        if lowered == code.casefold() or cleaned == name:
            exact.append(code)
        elif name in cleaned or re.search(r"\b" + re.escape(code) + r"\b", cleaned, re.IGNORECASE):
            contained.append(code)
    if len(exact) == 1:
        return exact[0]
    if len(contained) == 1:
        return contained[0]
    return None


def prepare_correction_answer(user_id, text, req):
    target = find_correction_target(user_id)
    if (
        target is None
        or target["message_id"] != req["message_id"]
        or target["txn"]["txn_id"] != req["txn_id"]
    ):
        return {"kind": "reply", "body": CORRECTION_NOT_FOUND_BODY, "payload": {"type": "text"}}
    fields = req["fields"]
    args = {}
    chosen = []
    if len(fields) == 1:
        field = fields[0]
        if field == "amount":
            explicit, loose = toolbox.money_tokens(text)
            allowed = explicit if explicit else loose
            if len(allowed) != 1:
                return correction_question_reply(target, fields)
            chosen.append("amount")
            args["amount"] = next(iter(allowed))
        elif field == "category_code":
            code = match_expense_category_code(text)
            if code is None:
                return correction_question_reply(target, fields)
            chosen.append("category_code")
            args["category_code"] = code
        elif field == "source":
            chosen.append("source")
            args["source"] = text
    else:
        if "amount" in fields:
            explicit, loose = toolbox.money_tokens(text)
            allowed = explicit if explicit else loose
            if len(allowed) == 1:
                chosen.append("amount")
                args["amount"] = next(iter(allowed))
        if "category_code" in fields:
            code = match_expense_category_code(text)
            if code is not None:
                chosen.append("category_code")
                args["category_code"] = code
        if not chosen and "source" in fields:
            chosen.append("source")
            args["source"] = text
    if not chosen:
        return correction_question_reply(target, fields)
    args["fields"] = chosen
    try:
        normalized = toolbox.validate("correct_expense", args)
    except toolbox.ToolError:
        return correction_question_reply(target, fields)
    if "amount" in normalized["fields"] and normalized["amount"] == int(target["txn"]["amount"]):
        return correction_reask_reply(target, CORRECTION_SAME_AMOUNT_BODY, "amount_unchanged")
    return {
        "kind": "correct",
        "patch": normalized,
        "target_message_id": target["message_id"],
        "target_txn_id": target["txn"]["txn_id"],
    }


def find_correction_target_in_cursor(cur, user_id, for_update=False):
    lock = " FOR UPDATE" if for_update else ""
    cur.execute(
        "SELECT message_id, body, payload, created_at FROM chat_message "
        "WHERE user_id = %s AND role = 'assistant' "
        "AND JSON_UNQUOTE(JSON_EXTRACT(payload, '$.type')) IN ('saved', 'undone') "
        "ORDER BY message_id DESC LIMIT 1" + lock,
        (user_id,),
    )
    msg = cur.fetchone()
    if msg is None:
        return None
    payload = message_payload(msg)
    if payload.get("type") != "saved":
        return None
    txn_id = (payload.get("txn") or {}).get("txn_id")
    if not toolbox.is_int(txn_id):
        return None
    cur.execute(
        "SELECT txn_id, kind, amount, txn_date, category_id, source, memo, receipt_id, "
        "commitment_id, deleted_at, created_at, "
        "(created_at >= NOW() - INTERVAL 24 HOUR) AS within_24h "
        "FROM transactions WHERE txn_id = %s AND user_id = %s" + lock,
        (txn_id, user_id),
    )
    txn = cur.fetchone()
    if txn is None:
        return None
    if txn["deleted_at"] is not None:
        return None
    if txn["kind"] != "expense":
        return None
    if txn["commitment_id"] is not None:
        return None
    if not txn["within_24h"]:
        return None
    return {"message_id": msg["message_id"], "payload": payload, "txn": txn}


def find_correction_target(user_id):
    with db.cursor() as cur:
        return find_correction_target_in_cursor(cur, user_id, for_update=False)


def missing_correction_fields(fields, args):
    missing = []
    for field in fields:
        value = args.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(field)
    return missing


def prepare_correction(user_id, text, args):
    target = find_correction_target(user_id)
    if target is None:
        return {"kind": "reply", "body": CORRECTION_NOT_FOUND_BODY, "payload": {"type": "text"}}
    if not isinstance(args, dict):
        return {"kind": "reply", "body": CORRECTION_INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}
    fields = args.get("fields")
    if (
        not isinstance(fields, list)
        or not fields
        or any(not isinstance(f, str) or f not in toolbox.CORRECTION_FIELDS for f in fields)
        or len(set(fields)) != len(fields)
    ):
        return {"kind": "reply", "body": CORRECTION_INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}
    allowed = set(fields) | {"fields"}
    if any(key not in allowed for key in args):
        return {"kind": "reply", "body": CORRECTION_INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}
    missing = missing_correction_fields(fields, args)
    if missing:
        return correction_question_reply(target, missing)
    if "amount" in fields:
        error = toolbox.record_amount_error(args.get("amount"), text)
        if error:
            return correction_reask_reply(target, AMOUNT_WRONG_BODY, error)
    try:
        normalized = toolbox.validate("correct_expense", args)
    except toolbox.ToolError:
        return {"kind": "reply", "body": CORRECTION_INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}
    if "amount" in normalized["fields"] and normalized["amount"] == int(target["txn"]["amount"]):
        return correction_reask_reply(target, CORRECTION_SAME_AMOUNT_BODY, "amount_unchanged")
    return {
        "kind": "correct",
        "patch": normalized,
        "target_message_id": target["message_id"],
        "target_txn_id": target["txn"]["txn_id"],
    }


def prepare_correction_fallback(user_id, text):
    target = find_correction_target(user_id)
    if target is None:
        return {"kind": "reply", "body": CORRECTION_NOT_FOUND_BODY, "payload": {"type": "text"}}
    return correction_question_reply(target, correction_fields_hint(text))


def prepare_turn(user_id, text, turn_day, result):
    req = last_correction_request(user_id)
    if not result["calls"]:
        if req is not None:
            return prepare_correction_answer(user_id, text, req)
        if is_correction_text(text):
            return prepare_correction_fallback(user_id, text)
        return {"kind": "reply", "body": result["text"] or INVALID_BODY, "payload": {"type": "text"}}
    call = result["calls"][0]
    name = call.get("name")
    args = call.get("args") or {}
    if name == "correct_expense":
        return prepare_correction(user_id, text, args)
    if name in ("record_expense", "record_income") and req is not None:
        return prepare_correction_answer(user_id, text, req)
    if name == "record_expense" and is_correction_text(text):
        return prepare_correction_fallback(user_id, text)
    if name in ("record_expense", "record_income"):
        return prepare_record(text, turn_day, name, args)
    if name in toolbox.CREATION_TOOLS:
        return prepare_creation(text, name, args)
    try:
        normalized = toolbox.validate(name, args)
    except toolbox.ToolError:
        return {"kind": "reply", "body": INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}
    if name == "list_commitments":
        return {"kind": "reply", "body": commitments_body(user_id, normalized["status"]), "payload": {"type": "text"}}
    if name == "mark_paid":
        payload, body, error = payment_message(user_id, normalized)
        if error:
            return {"kind": "reply", "body": body, "payload": {"type": "error", "code": error}}
        return {
            "kind": "payment",
            "commitment_id": payload["commitment_id"],
            "expected_due_date": payload["expected_due_date"],
            "expected_last_txn_id": payload["expected_last_txn_id"],
        }
    if name == "query_money":
        data = toolbox.execute("query_money", normalized, user_id)
        return {"kind": "reply", "body": format_answer(data), "payload": {"type": "answer", "data": data}}
    if name == "save_fact":
        return {"kind": "fact", "fact": normalized}
    if name == "search_history":
        data = toolbox.execute("search_history", normalized, user_id)
        return {"kind": "reply", "body": format_history(data), "payload": {"type": "text"}}
    if name == "ask_user":
        return {
            "kind": "reply",
            "body": normalized["question"],
            "payload": {
                "type": "question",
                "question": normalized["question"],
                "yes": normalized["yes"],
                "no": normalized["no"],
                "answer": None,
            },
        }
    return {"kind": "reply", "body": INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}


def commitment_spec(normalized):
    return {
        "kind": normalized["kind"],
        "title": normalized["title"],
        "amount": normalized["amount"],
        "total_amount": normalized["total_amount"],
        "months": normalized["months"],
        "due_day": normalized["due_day"],
        "start_date": normalized["start_date"],
        "category_id": normalized["category"]["category_id"],
        "category_name": normalized["category"]["category_name"],
    }


def commitment_card(created):
    return {
        "id": created["id"],
        "title": created["title"],
        "kind": created["kind"],
        "amount": created["total_amount"] if created["kind"] == "installment" else created["amount"],
        "months": created["months"],
        "next_due_date": created["next_due_date"].isoformat(),
        "next_due_date_label": created["next_due_date_label"],
        "category_name": created["category_name"],
        "schedule_label": schedule_label(created["kind"], created["due_day"], created["months"]),
    }


def missing_creation_question(name, args):
    required = set(toolbox.DECL_BY_NAME[name]["parameters"]["required"])
    for field, question in CREATION_MISSING_QUESTION:
        if field not in required:
            continue
        value = args.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            return question
    return None


def prepare_creation(text, name, args):
    if not isinstance(args, dict):
        return {"kind": "reply", "body": COMMITMENT_INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}
    properties = toolbox.DECL_BY_NAME[name]["parameters"]["properties"]
    if any(key not in properties for key in args):
        return {"kind": "reply", "body": COMMITMENT_INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}
    amount_field = "total_amount" if name == "create_installment" else "amount"
    error = toolbox.record_amount_error(args.get(amount_field), text)
    if error == "amount_missing":
        return {"kind": "reply", "body": AMOUNT_ASK_BODY, "payload": {"type": "error", "code": error}}
    if error:
        return {"kind": "reply", "body": AMOUNT_WRONG_BODY, "payload": {"type": "error", "code": error}}
    question = missing_creation_question(name, args)
    if question:
        return {"kind": "reply", "body": question, "payload": {"type": "text"}}
    try:
        normalized = toolbox.validate(name, args)
    except toolbox.ToolError:
        return {"kind": "reply", "body": COMMITMENT_INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}
    return {"kind": "commitment", "spec": commitment_spec(normalized)}


def prepare_record(text, turn_day, name, args):
    if not isinstance(args, dict):
        return {"kind": "reply", "body": INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}
    error = toolbox.record_amount_error(args.get("amount"), text)
    if error == "amount_missing":
        return {"kind": "reply", "body": AMOUNT_ASK_BODY, "payload": {"type": "error", "code": error}}
    if error:
        return {"kind": "reply", "body": AMOUNT_WRONG_BODY, "payload": {"type": "error", "code": error}}
    day = toolbox.resolve_record_date(text, args.get("date"), turn_day)
    if day is None:
        return {"kind": "reply", "body": DATE_WRONG_BODY, "payload": {"type": "error", "code": "date_invalid"}}
    try:
        normalized = toolbox.validate(name, dict(args, date=day.isoformat()))
    except toolbox.ToolError:
        return {"kind": "reply", "body": INVALID_BODY, "payload": {"type": "error", "code": "invalid"}}
    return {"kind": "save", "args": normalized}


def creation_message(name, args, normalized):
    effective_start, first_due = commitment_store.new_schedule_dates(
        normalized["start_date"], normalized["due_day"], commitment_store.today_jst()
    )
    total = normalized["total_amount"] if normalized["kind"] == "installment" else normalized["amount"]
    preview = {
        "kind": normalized["kind"],
        "title": normalized["title"],
        "amount": total,
        "months": normalized["months"],
        "due_day": normalized["due_day"],
        "start_date": effective_start.isoformat(),
        "first_due_date": first_due.isoformat(),
        "first_due_date_label": jp_date(first_due),
        "schedule_label": schedule_label(normalized["kind"], normalized["due_day"], normalized["months"]),
        "category": normalized["category"]["category_name"],
    }
    payload = {"type": "commitment_proposal", "tool": name, "raw_args": args, "preview": preview, "status": "pending"}
    return "この内容で支払い予定を作りますか？", payload


def propose_creation(user_id, name, args, normalized):
    body, payload = creation_message(name, args, normalized)
    store(user_id, "assistant", body, payload)
    return {"ok": True, "type": "proposal"}


def commitments_body(user_id, status):
    rows = commitment_store.list_commitments(user_id, status)
    if not rows:
        return "支払い予定はありません。" if status == "active" else "該当する支払い予定はありません。"
    lines = []
    for row in rows:
        line = "・#{} {} ¥{:,} 期日{}".format(
            row["id"], row["title"], row["next_amount"], row["next_due_date"].isoformat()
        )
        if row["months"] is not None:
            line += "（{}/{}回）".format(row["paid_count"], row["months"])
        lines.append(line)
    return "\n".join(lines)


def answer_commitments(user_id, normalized):
    store(user_id, "assistant", commitments_body(user_id, normalized["status"]), {"type": "text"})
    return {"ok": True, "type": "text"}


def payment_message(user_id, normalized):
    commitment_id = normalized["commitment_id"]
    row = commitment_store.get_commitment(user_id, commitment_id)
    if row is None:
        return None, "その支払い予定は見つかりませんでした。支払い予定から選んでください。", "not_found"
    if row["status"] != "active":
        return None, "この支払い予定は完了しています。", "not_active"
    today = toolbox.today_jst()
    preview = {
        "title": row["title"],
        "amount": row["next_amount"],
        "due_date": row["next_due_date"].isoformat(),
        "due_date_label": row["next_due_date_label"],
        "category": row["category_name"],
        "date": today.isoformat(),
        "date_label": jp_date(today),
    }
    payload = {
        "type": "commitment_payment",
        "status": "pending",
        "commitment_id": commitment_id,
        "expected_due_date": row["next_due_date"].isoformat(),
        "expected_last_txn_id": commitment_store.latest_txn_id(user_id, commitment_id),
        "preview": preview,
    }
    return payload, "この支払いを記録しますか？", None


def propose_payment(user_id, normalized):
    payload, body, error = payment_message(user_id, normalized)
    if error:
        store(user_id, "assistant", body, {"type": "error", "code": error})
        return {"ok": False, "error": error}
    store(user_id, "assistant", body, payload)
    return {"ok": True, "type": "proposal"}


def confirm(user_id, message_id, overrides):
    with db.cursor(commit=True) as cur:
        cur.execute(
            "SELECT message_id, payload FROM chat_message WHERE message_id = %s AND user_id = %s FOR UPDATE",
            (message_id, user_id),
        )
        row = cur.fetchone()
        if not row or not row["payload"]:
            return None
        payload = json.loads(row["payload"]) if isinstance(row["payload"], str) else row["payload"]
        if payload.get("status") != "pending":
            return None
        if payload.get("type") == "commitment_payment":
            return confirm_payment(cur, user_id, message_id, payload)
        if payload.get("type") == "commitment_proposal":
            return confirm_creation(cur, user_id, message_id, payload)
    return None


def update_message(cur, user_id, message_id, body, payload):
    cur.execute(
        "UPDATE chat_message SET body = %s, payload = %s WHERE message_id = %s AND user_id = %s",
        (body, json.dumps(payload, ensure_ascii=False), message_id, user_id),
    )
    if cur.rowcount != 1:
        raise commitment_store.CommitmentError("proposal update failed")


def parse_expected_first_due(preview):
    if not isinstance(preview, dict):
        return None
    raw_due = preview.get("first_due_date")
    if not isinstance(raw_due, str) or not toolbox.ISO_DAY.fullmatch(raw_due):
        return None
    try:
        return date.fromisoformat(raw_due)
    except ValueError:
        return None


def confirm_creation(cur, user_id, message_id, payload):
    preview = payload.get("preview")
    expected_first_due = parse_expected_first_due(preview)
    if expected_first_due is None:
        update_message(cur, user_id, message_id, STALE_DATE_BODY, {"type": "error", "code": "stale"})
        return None
    try:
        normalized = toolbox.validate(payload["tool"], dict(payload.get("raw_args") or {}))
    except toolbox.ToolError as exc:
        update_message(
            cur,
            user_id,
            message_id,
            "支払い予定を作成できませんでした。内容をもう一度教えてください。",
            {"type": "error", "code": "invalid", "detail": str(exc)},
        )
        return None
    if preview.get("category") != normalized["category"]["category_name"]:
        update_message(cur, user_id, message_id, STALE_CATEGORY_BODY, {"type": "error", "code": "stale"})
        return None
    spec = commitment_spec(normalized)
    try:
        created = commitment_store.create_commitment(
            cur, user_id, spec, expected_first_due=expected_first_due
        )
    except commitment_store.CommitmentError as exc:
        if str(exc) == "first due date changed":
            update_message(cur, user_id, message_id, STALE_DATE_BODY, {"type": "error", "code": "stale"})
            return None
        update_message(
            cur,
            user_id,
            message_id,
            COMMITMENT_INVALID_BODY,
            {"type": "error", "code": "invalid", "detail": str(exc)},
        )
        return None
    commitment = commitment_card(created)
    body = "支払い予定を作成しました: " + commitment["title"] + " ¥" + contract_amount(commitment["amount"])
    update_message(cur, user_id, message_id, body, {"type": "commitment", "commitment": commitment})
    return commitment


def undo_creation(user_id, message_id):
    with db.cursor(commit=True) as cur:
        return commitment_store.undo_creation(cur, user_id, message_id)


def confirm_payment(cur, user_id, message_id, payload):
    try:
        saved = commitment_store.mark_paid(
            cur,
            user_id,
            int(payload["commitment_id"]),
            date.fromisoformat(payload["expected_due_date"]),
            int(payload["expected_last_txn_id"]),
            "chat",
        )
    except (commitment_store.CommitmentError, KeyError, TypeError, ValueError) as exc:
        code = str(exc) if isinstance(exc, commitment_store.CommitmentError) else "invalid"
        update_message(
            cur,
            user_id,
            message_id,
            PAYMENT_ERROR_BODY.get(code, "支払いを記録できませんでした。"),
            {"type": "error", "code": code},
        )
        return None
    body = "支払いを記録しました: " + describe(saved)
    update_message(cur, user_id, message_id, body, {"type": "saved", "txn": saved})
    return saved


def save_in_cursor(cur, args, user_id, *, source_kind="chat", receipt_id=None):
    cur.execute(
        "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, memo, receipt_id, source_kind) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (
            user_id,
            args["kind"],
            args["amount"],
            args["txn_date"],
            args["category"]["category_id"],
            args["source"],
            args["memo"],
            receipt_id,
            source_kind,
        ),
    )
    return {
        "txn_id": cur.lastrowid,
        "kind": args["kind"],
        "amount": args["amount"],
        "date": args["txn_date"].isoformat(),
        "date_label": jp_date(args["txn_date"]),
        "source": args["source"],
        "category": args["category"]["category_name"],
    }


def undo_transaction(user_id, txn_id):
    link = db.fetch_one(
        "SELECT commitment_id FROM transactions WHERE txn_id = %s AND user_id = %s",
        (txn_id, user_id),
    )
    if link and link["commitment_id"] is not None:
        return undo_commitment_payment(user_id, txn_id)
    with db.cursor(commit=True) as cur:
        cur.execute(
            "UPDATE transactions SET deleted_at = NOW() WHERE txn_id = %s AND user_id = %s "
            "AND deleted_at IS NULL AND created_at >= NOW() - INTERVAL 24 HOUR",
            (txn_id, user_id),
        )
        if cur.rowcount == 1:
            mark_undone_in_cursor(cur, user_id, txn_id)
            return "undone"
        cur.execute(
            "SELECT deleted_at FROM transactions WHERE txn_id = %s AND user_id = %s",
            (txn_id, user_id),
        )
        row = cur.fetchone()
        if row is None or row["deleted_at"] is not None:
            return "ignored"
        cur.execute(
            "INSERT INTO chat_message (user_id, role, body, payload) VALUES (%s, 'assistant', %s, %s)",
            (user_id, UNDO_EXPIRED_BODY, json.dumps({"type": "text"}, ensure_ascii=False)),
        )
        return "expired"


def undo_commitment_payment(user_id, txn_id):
    try:
        with db.cursor(commit=True) as cur:
            restored = commitment_store.undo_payment(cur, user_id, txn_id)
    except commitment_store.CommitmentError as exc:
        if str(exc) == "payment undo window expired":
            store(user_id, "assistant", UNDO_EXPIRED_BODY, {"type": "text"})
            return "expired"
        return "ignored"
    if restored is None:
        return "ignored"
    try:
        with db.cursor(commit=True) as cur:
            mark_undone_in_cursor(cur, user_id, txn_id)
    except Exception:
        pass
    return "undone"


def mark_undone_in_cursor(cur, user_id, txn_id):
    cur.execute(
        "SELECT message_id, payload FROM chat_message WHERE user_id = %s "
        "AND JSON_EXTRACT(payload, '$.txn.txn_id') = %s ORDER BY message_id DESC LIMIT 1",
        (user_id, txn_id),
    )
    row = cur.fetchone()
    if not row:
        return
    payload = json.loads(row["payload"]) if isinstance(row["payload"], str) else row["payload"]
    payload["type"] = "undone"
    cur.execute(
        "UPDATE chat_message SET body = %s, payload = %s WHERE message_id = %s AND user_id = %s",
        ("取り消しました。", json.dumps(payload, ensure_ascii=False), row["message_id"], user_id),
    )


def tool_defs():
    return toolbox.TOOL_DECLS


def describe(item):
    parts = [
        item.get("date_label") or item.get("date", ""),
        item.get("source") or "内容未入力",
        item.get("category", ""),
        "¥" + contract_amount(item.get("amount")),
    ]
    return "・".join(p for p in parts if p)


def contract_amount(value):
    try:
        return "{:,}".format(int(value))
    except (TypeError, ValueError):
        return str(value)


def format_history(data):
    lines = []
    for item in data["transactions"][:5]:
        sign = "+" if item["kind"] == "income" else "−"
        lines.append(
            "・" + item["date"] + " " + (item["source"] or "内容未入力") + " " + sign + "¥" + contract_amount(item["amount"])
        )
    for item in data["messages"][:5]:
        text = item["body"].strip()
        if text:
            lines.append("・" + item["at"] + " 「" + text[:40] + "」")
    if not lines:
        return "「" + data["keyword"] + "」の記録は見つかりませんでした。"
    return "「" + data["keyword"] + "」の記録:\n" + "\n".join(lines)


def format_answer(data):
    if not data["rows"]:
        return data["from"] + " 〜 " + data["to"] + " の記録はありません。"
    head = "支出" if data["kind"] == "expense" else "収入"
    lines = [head + " 合計 ¥" + str(data["total"]) + "（" + data["from"] + " 〜 " + data["to"] + "）"]
    for row in data["rows"][:5]:
        lines.append("・" + row["category"] + " ¥" + str(row["total"]) + "（" + str(row["count"]) + "件）")
    return "\n".join(lines)
