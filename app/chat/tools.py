import re
import unicodedata
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone

from app.shared import db
from app.shared.format import jp_date

JST = timezone(timedelta(hours=9))
MAX_AMOUNT = 10_000_000

TOOL_DECLS = [
    {
        "name": "record_expense",
        "description": "Record money the user spent, using an amount the user already stated.",
        "parameters": {
            "type": "object",
            "properties": {
                "amount": {"type": "integer", "description": "whole yen, positive"},
                "date": {"type": "string", "description": "YYYY-MM-DD"},
                "source": {"type": "string", "description": "the shop, the item, or what the user called it (e.g. ランチ, コンビニ); empty only if the user gave nothing"},
                "category_code": {"type": "string", "enum": ["food", "transport", "daily", "social", "utility", "other"]},
                "memo": {"type": "string"},
            },
            "required": ["amount", "date", "category_code"],
        },
    },
    {
        "name": "record_income",
        "description": "Record money the user received.",
        "parameters": {
            "type": "object",
            "properties": {
                "amount": {"type": "integer"},
                "date": {"type": "string", "description": "YYYY-MM-DD"},
                "source": {"type": "string"},
                "category_code": {"type": "string", "enum": ["salary", "support", "other_income"]},
            },
            "required": ["amount", "date", "category_code"],
        },
    },
    {
        "name": "query_money",
        "description": "Read the user's recorded money. Use for any question about totals or spending.",
        "parameters": {
            "type": "object",
            "properties": {
                "from": {"type": "string", "description": "YYYY-MM-DD"},
                "to": {"type": "string", "description": "YYYY-MM-DD"},
                "kind": {"type": "string", "enum": ["expense", "income"]},
                "category_code": {"type": "string"},
            },
            "required": ["from", "to", "kind"],
        },
    },
    {
        "name": "create_bill",
        "description": "Create a recurring bill schedule, not a transaction. Use the stated yen amount.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "amount": {"type": "integer"},
                "due_day": {"type": "integer"},
                "start_date": {"type": "string", "description": "YYYY-MM-DD"},
                "category_code": {
                    "type": "string",
                    "enum": ["food", "transport", "daily", "social", "utility", "other"],
                },
            },
            "required": ["title", "amount", "due_day", "start_date", "category_code"],
        },
    },
    {
        "name": "create_installment",
        "description": "Create a monthly installment schedule, not a transaction. Use the stated total yen amount.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "total_amount": {"type": "integer"},
                "months": {"type": "integer"},
                "due_day": {"type": "integer"},
                "start_date": {"type": "string", "description": "YYYY-MM-DD"},
                "category_code": {
                    "type": "string",
                    "enum": ["food", "transport", "daily", "social", "utility", "other"],
                },
            },
            "required": ["title", "total_amount", "months", "due_day", "start_date", "category_code"],
        },
    },
    {
        "name": "list_commitments",
        "description": "List the user's commitments. Omit status for active commitments. Use before resolving a payment.",
        "parameters": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["active", "done", "canceled"]},
            },
            "required": [],
        },
    },
    {
        "name": "mark_paid",
        "description": "Request confirmation of one payment for a commitment returned by list_commitments. Never invent an ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "commitment_id": {"type": "integer"},
            },
            "required": ["commitment_id"],
        },
    },
    {
        "name": "ask_user",
        "description": "Ask one short yes/no question only when two choices settle it, for example 食費で記録しますか？. Never use this for a number or a date; ask those in a short text question instead.",
        "parameters": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "one short yes/no question"},
                "yes": {"type": "string", "description": "button label for yes"},
                "no": {"type": "string", "description": "button label for no"},
            },
            "required": ["question", "yes", "no"],
        },
    },
    {
        "name": "save_fact",
        "description": "Remember one lasting fact about the user's money habits. Not for spending records.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "enum": ["salary_day", "rent_day", "payday_amount", "no_spend_weekday", "currency", "other"],
                    "description": "salary_day 給料日 / rent_day 家賃の日 / payday_amount 給料額 / no_spend_weekday 使わない曜日 / currency 通貨 / other その他",
                },
                "value": {"type": "string", "description": "the fact itself, 1 to 64 characters"},
            },
            "required": ["topic", "value"],
        },
    },
    {
        "name": "search_history",
        "description": "Search the user's own past messages and recorded money. Read-only. Use when the user asks what they said or did before.",
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "word to look for, 1 to 40 characters"},
                "from": {"type": "string", "description": "YYYY-MM-DD, optional"},
                "to": {"type": "string", "description": "YYYY-MM-DD, optional"},
            },
            "required": ["keyword"],
        },
    },
    {
        "name": "correct_expense",
        "description": "Correct one or more fields of the user's most recently saved expense card. Supply only the named fields being changed; never supply an ID or the old amount.",
        "parameters": {
            "type": "object",
            "properties": {
                "fields": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["amount", "source", "category_code"]},
                    "description": "non-empty unique list of fields to change",
                },
                "amount": {"type": "integer", "description": "new whole yen amount stated in the user's message"},
                "source": {"type": "string", "description": "new shop or item name, 1 to 120 characters"},
                "category_code": {"type": "string", "enum": ["food", "transport", "daily", "social", "utility", "other"]},
            },
            "required": ["fields"],
        },
    },
]

CATEGORY_LABEL = {}

COMMITMENT_TOOLS = ("create_bill", "create_installment", "list_commitments", "mark_paid")
MEMORY_TOOLS = ("save_fact", "search_history")
CREATION_TOOLS = ("create_bill", "create_installment")
FACT_TOPICS = ("salary_day", "rent_day", "payday_amount", "no_spend_weekday", "currency", "other")
FACT_DAY_TOPICS = ("salary_day", "rent_day")
FACT_LABEL = {
    "salary_day": "給料日",
    "rent_day": "家賃の日",
    "payday_amount": "給料額",
    "no_spend_weekday": "使わない曜日",
    "currency": "通貨",
    "other": "その他",
}
FACT_LIMIT = 64
KEYWORD_LIMIT = 40
HISTORY_ROWS = 20
EXPENSE_CODES = ("food", "transport", "daily", "social", "utility", "other")
CORRECTION_FIELDS = ("amount", "source", "category_code")
CORRECTION_SOURCE_LIMIT = 120
RENT_EXCLUDED = ("家賃保証", "家賃補助", "賃料保証", "賃料補助")
RENT_KEYWORDS = ("家賃", "賃料")
COMMITMENT_STATUSES = ("active", "done", "canceled")
QUESTION_MAX = 200
LABEL_MAX = 40
MONTHS_MIN = 1
MONTHS_MAX = 24
MAX_ID = 4294967295
ISO_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
DECL_BY_NAME = {decl["name"]: decl for decl in TOOL_DECLS}


class ToolError(Exception):
    pass


def today_jst():
    return datetime.now(JST).date()


def normalize(text):
    return unicodedata.normalize("NFKC", text or "")


def digits_in(text):
    cleaned = normalize(text).replace(",", "").replace("，", "")
    return set(re.findall(r"\d+", cleaned))


DATE_TOKENS = [
    r"\d{4}[-/]\d{1,2}[-/]\d{1,2}",
    r"\d{1,2}月\d{1,2}日",
    r"(?<!\d)\d{1,2}/\d{1,2}(?!\d)",
]

NON_MONEY_TAIL = re.compile(r"\s*(?:%|％|個|本|枚|時|分|回|件|人|歳|年|月|か月|ヶ月|週間|週|日|割|kg|g|ml|L)")

NUMBER_RUN = re.compile(r"(?<![\d.,])(\d[\d.,]*)(?!\d)")

GROUPED_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+")

NEGATIVE_MARKS = "-\u2212\u25b2\u25b3"

YEN_MARKS = "¥￥"


def amount_run_value(run):
    run = run.rstrip(".,")
    if not run or "." in run:
        return None
    if "," in run:
        if not GROUPED_NUMBER.fullmatch(run):
            return None
        run = run.replace(",", "")
    value = int(run)
    return value if 0 < value <= MAX_AMOUNT else None


def money_tokens(text):
    cleaned = normalize(text)
    for pattern in DATE_TOKENS:
        cleaned = re.sub(pattern, " ", cleaned)
    explicit = set()
    loose = set()
    for match in NUMBER_RUN.finditer(cleaned):
        value = amount_run_value(match.group(1))
        if value is None:
            continue
        prefix = cleaned[: match.start()].rstrip()
        if prefix and prefix[-1] in NEGATIVE_MARKS:
            continue
        if NON_MONEY_TAIL.match(cleaned[match.end() : match.end() + 3]):
            continue
        loose.add(value)
        if (prefix and prefix[-1] in YEN_MARKS) or cleaned[match.end() : match.end() + 2].strip().startswith("円"):
            explicit.add(value)
    return explicit, loose


FULL_DATE = re.compile(r"(?<!\d)(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?!\d)")

JP_FULL_DATE = re.compile(r"(?<!\d)(\d{4})年(\d{1,2})月(\d{1,2})日")

MONTH_DAY = re.compile(r"(?<!\d)(\d{1,2})月(\d{1,2})日")

SLASH_DAY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})(?!\d)")

LAST_WEEK = re.compile(r"先週")

FUTURE_CUE = re.compile(r"来月|再来月|来週|来年|明日|あした|明後日")

PAST_CUES = (("先々月", 2), ("先月", 1))

RELATIVE_DAYS = (("おととい", 2), ("昨日", 1), ("きのう", 1), ("今日", 0), ("きょう", 0))

PLAUSIBLE_YEAR = 2000


def recent_month_day(month, day, turn_day):
    for year in range(turn_day.year, PLAUSIBLE_YEAR - 1, -1):
        try:
            candidate = date(year, month, day)
        except ValueError:
            continue
        if candidate <= turn_day:
            return candidate
    return None


def model_day(value, turn_day):
    if isinstance(value, datetime):
        candidate = value.date()
    elif isinstance(value, date):
        candidate = value
    elif isinstance(value, str):
        try:
            candidate = datetime.strptime(value.strip(), "%Y-%m-%d").date()
        except ValueError:
            return None
    else:
        return None
    if candidate > turn_day or candidate.year < PLAUSIBLE_YEAR:
        return None
    return candidate


def last_week_range(turn_day):
    monday = turn_day - timedelta(days=turn_day.isoweekday() - 1)
    return monday - timedelta(days=7), monday - timedelta(days=1)


def explicit_days(text, turn_day):
    days = set()
    for pattern in (FULL_DATE, JP_FULL_DATE):
        for match in pattern.finditer(text):
            try:
                candidate = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
            except ValueError:
                return None
            if candidate > turn_day or candidate.year < PLAUSIBLE_YEAR:
                return None
            days.add(candidate)
        text = pattern.sub(" ", text)
    for pattern in (MONTH_DAY, SLASH_DAY):
        for match in pattern.finditer(text):
            candidate = recent_month_day(int(match.group(1)), int(match.group(2)), turn_day)
            if candidate is None:
                return None
            days.add(candidate)
        text = pattern.sub(" ", text)
    for word, back in RELATIVE_DAYS:
        if word in text:
            days.add(turn_day - timedelta(days=back))
    return days


def past_cue_month(text, turn_day):
    for word, back in PAST_CUES:
        if word in text:
            return add_months(turn_day.replace(day=1), -back)
    return None


def resolve_record_date(user_text, proposed_date, turn_day):
    day = turn_day.date() if isinstance(turn_day, datetime) else turn_day
    if not isinstance(day, date):
        day = today_jst()
    text = normalize(user_text)
    days = explicit_days(text, day)
    if days is None:
        return None
    if days:
        return days.pop() if len(days) == 1 else None
    if LAST_WEEK.search(text):
        proposed = model_day(proposed_date, day)
        start, end = last_week_range(day)
        if proposed is not None and start <= proposed <= end:
            return proposed
        return day - timedelta(days=7)
    if FUTURE_CUE.search(text):
        return None
    proposed = model_day(proposed_date, day)
    target = past_cue_month(text, day)
    if target is None:
        return day if proposed is None else proposed
    if proposed is not None and (proposed.year, proposed.month) == (target.year, target.month):
        return proposed
    return None


def record_amount_error(amount, user_text):
    explicit, loose = money_tokens(user_text)
    allowed = explicit if explicit else loose
    if not allowed:
        return "amount_missing"
    value = whole_yen(amount)
    if value is None or not 1 <= value <= MAX_AMOUNT or value not in allowed:
        return "amount_not_in_message"
    return None


def load_categories():
    rows = db.fetch_all("SELECT category_id, code, kind, category_name FROM categories")
    mapping = {}
    for row in rows:
        mapping[(row["kind"], row["code"])] = row
        CATEGORY_LABEL[(row["kind"], row["code"])] = row["category_name"]
    return mapping


def category_for(kind, code):
    rows = db.fetch_all(
        "SELECT category_id, category_name FROM categories WHERE kind = %s AND code = %s",
        (kind, code),
    )
    if not rows:
        raise ToolError("unknown category " + str(code) + " for " + kind)
    return rows[0]


def parse_date(value):
    try:
        parsed = datetime.strptime(str(value), "%Y-%m-%d").date()
    except (ValueError, TypeError):
        raise ToolError("date must be YYYY-MM-DD")
    if parsed > today_jst():
        raise ToolError("date is in the future")
    if parsed.year < 2000:
        raise ToolError("date is implausible")
    return parsed


def parse_amount(value):
    amount = whole_yen(value)
    if amount is None:
        raise ToolError("amount must be an integer")
    if amount <= 0:
        raise ToolError("amount must be positive")
    if amount > MAX_AMOUNT:
        raise ToolError("amount is implausibly large")
    return amount


def clean_text(value, limit):
    if value is None:
        return None
    text = str(value).strip()
    return text[:limit] if text else None


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def whole_yen(value):
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return value if is_int(value) else None


def add_months(value, months):
    year, index = divmod(value.year * 12 + value.month - 1 + int(months), 12)
    month = index + 1
    return date(year, month, min(value.day, monthrange(year, month)[1]))


def commitment_title(value):
    if not isinstance(value, str):
        raise ToolError("title must be a string of 1 to 120 characters")
    text = value.strip()
    if not 1 <= len(text) <= 120:
        raise ToolError("title must be a string of 1 to 120 characters")
    return text


def commitment_amount(value, field):
    if not is_int(value):
        raise ToolError(field + " must be an integer")
    if value < 1:
        raise ToolError(field + " must be positive")
    if value > MAX_AMOUNT:
        raise ToolError(field + " is implausibly large")
    return value


def commitment_due_day(value):
    if not is_int(value) or not 1 <= value <= 31:
        raise ToolError("due_day must be an integer from 1 to 31")
    return value


def commitment_months(value):
    if not is_int(value) or not MONTHS_MIN <= value <= MONTHS_MAX:
        raise ToolError("months must be an integer from 1 to 24")
    return value


def commitment_start(value):
    if not isinstance(value, str) or not ISO_DAY.fullmatch(value):
        raise ToolError("start_date must be YYYY-MM-DD")
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ToolError("start_date must be YYYY-MM-DD")
    if parsed.year < 2000:
        raise ToolError("start_date is implausible")
    if parsed > add_months(today_jst(), 12):
        raise ToolError("start_date must be within 12 months of today")
    return parsed


def is_rent_title(title):
    if not isinstance(title, str):
        return False
    text = normalize(title).strip()
    if not text:
        return False
    if text.casefold() == "rent":
        return True
    if any(excluded in text for excluded in RENT_EXCLUDED):
        return False
    return any(keyword in text for keyword in RENT_KEYWORDS)


def commitment_category(code, title=None):
    if code not in EXPENSE_CODES:
        raise ToolError("category_code must be a seeded expense category")
    if is_rent_title(title):
        code = "other"
    rows = db.fetch_all(
        "SELECT category_id, category_name FROM categories WHERE kind = 'expense' AND code = %s",
        (code,),
    )
    if not rows:
        raise ToolError("category_code must be a seeded expense category")
    return {"category_id": rows[0]["category_id"], "category_name": rows[0]["category_name"], "code": code}


def check_arguments(name, args):
    if not isinstance(args, dict):
        raise ToolError("arguments must be an object")
    decl = DECL_BY_NAME[name]
    properties = decl["parameters"]["properties"]
    extra = sorted(key for key in args if key not in properties)
    if extra:
        raise ToolError("unexpected argument: " + str(extra[0]))
    for key in decl["parameters"]["required"]:
        if key not in args:
            raise ToolError("missing argument: " + key)


def ask_text(value, field, limit):
    if not isinstance(value, str):
        raise ToolError(field + " must be a string")
    text = value.strip()
    if not text:
        raise ToolError(field + " must not be empty")
    if len(text) > limit:
        raise ToolError(field + " must be at most " + str(limit) + " characters")
    return text


def validate_ask(args):
    check_arguments("ask_user", args)
    return {
        "question": ask_text(args["question"], "question", QUESTION_MAX),
        "yes": ask_text(args["yes"], "yes", LABEL_MAX),
        "no": ask_text(args["no"], "no", LABEL_MAX),
    }


def fact_value(topic, value):
    if not isinstance(value, str):
        raise ToolError("value must be a string")
    text = unicodedata.normalize("NFKC", value).strip()
    if not text or len(text) > FACT_LIMIT:
        raise ToolError("value must be 1 to 64 characters")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        raise ToolError("value must not contain control characters")
    if topic in FACT_DAY_TOPICS:
        match = re.fullmatch(r"([0-9]{1,2})\s*日?", text)
        if not match or not 1 <= int(match.group(1)) <= 31:
            raise ToolError("day topics need a whole day from 1 to 31")
        return str(int(match.group(1)))
    return text


def search_day(value, label):
    if not ISO_DAY.fullmatch(str(value)):
        raise ToolError(label + " must be YYYY-MM-DD")
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise ToolError(label + " must be YYYY-MM-DD")


def validate_memory_tool(name, args):
    check_arguments(name, args)
    if name == "save_fact":
        topic = args["topic"]
        if topic not in FACT_TOPICS:
            raise ToolError("topic must be one of " + ", ".join(FACT_TOPICS))
        return {"topic": topic, "value": fact_value(topic, args["value"]), "label": FACT_LABEL[topic]}
    keyword = args["keyword"]
    if not isinstance(keyword, str):
        raise ToolError("keyword must be a string")
    text = unicodedata.normalize("NFKC", keyword).strip()
    if not text or len(text) > KEYWORD_LIMIT:
        raise ToolError("keyword must be 1 to 40 characters")
    start = search_day(args["from"], "from") if args.get("from") else None
    end = search_day(args["to"], "to") if args.get("to") else None
    if start and end and end < start:
        raise ToolError("range is backwards")
    return {"keyword": text, "from": start, "to": end}


def validate_commitment_tool(name, args):
    check_arguments(name, args)
    if name == "create_bill":
        title = commitment_title(args["title"])
        return {
            "kind": "bill",
            "title": title,
            "amount": commitment_amount(args["amount"], "amount"),
            "total_amount": None,
            "months": None,
            "due_day": commitment_due_day(args["due_day"]),
            "start_date": commitment_start(args["start_date"]),
            "category": commitment_category(args["category_code"], title),
        }
    if name == "create_installment":
        title = commitment_title(args["title"])
        total = commitment_amount(args["total_amount"], "total_amount")
        months = commitment_months(args["months"])
        due_day = commitment_due_day(args["due_day"])
        start = commitment_start(args["start_date"])
        category = commitment_category(args["category_code"], title)
        if total < months:
            raise ToolError("total_amount must be at least months")
        return {
            "kind": "installment",
            "title": title,
            "amount": total // months,
            "total_amount": total,
            "months": months,
            "due_day": due_day,
            "start_date": start,
            "category": category,
        }
    if name == "list_commitments":
        status = args.get("status", "active")
        if status not in COMMITMENT_STATUSES:
            raise ToolError("status must be active, done, or canceled")
        return {"status": status}
    if name == "mark_paid":
        value = args["commitment_id"]
        if not is_int(value) or not 1 <= value <= MAX_ID:
            raise ToolError("commitment_id must be an integer from 1 to 4294967295")
        return {"commitment_id": value}
    raise ToolError("unknown tool " + str(name))


def correction_source(value):
    if not isinstance(value, str):
        raise ToolError("source must be a string")
    if any(ord(ch) < 32 or ord(ch) == 127 or unicodedata.category(ch) == "Cc" for ch in value):
        raise ToolError("source must not contain control characters")
    text = value.strip()
    if not text or len(text) > CORRECTION_SOURCE_LIMIT:
        raise ToolError("source must be 1 to 120 characters")
    return text


def validate_correction(args):
    check_arguments("correct_expense", args)
    fields = args["fields"]
    if not isinstance(fields, list) or not fields:
        raise ToolError("fields must be a non-empty list")
    seen = set()
    for field in fields:
        if not isinstance(field, str) or field not in CORRECTION_FIELDS:
            raise ToolError("invalid field: " + str(field))
        if field in seen:
            raise ToolError("duplicate field: " + field)
        seen.add(field)
    extra = sorted(key for key in args if key != "fields" and key not in seen)
    if extra:
        raise ToolError("unexpected argument: " + str(extra[0]))
    normalized = {"fields": list(fields)}
    for field in fields:
        if field not in args:
            raise ToolError("missing argument: " + field)
        if field == "amount":
            normalized["amount"] = parse_amount(args["amount"])
        elif field == "source":
            normalized["source"] = correction_source(args["source"])
        elif field == "category_code":
            code = args["category_code"]
            if code not in EXPENSE_CODES:
                raise ToolError("category_code must be a seeded expense category")
            category = category_for("expense", code)
            normalized["category"] = {
                "category_id": category["category_id"],
                "category_name": category["category_name"],
                "code": code,
            }
    return normalized


def apply_correction_in_cursor(cur, user_id, txn_id, patch):
    clauses = []
    params = []
    for field in patch["fields"]:
        if field == "amount":
            clauses.append("amount = %s")
            params.append(patch["amount"])
        elif field == "source":
            clauses.append("source = %s")
            params.append(patch["source"])
        elif field == "category_code":
            clauses.append("category_id = %s")
            params.append(patch["category"]["category_id"])
    if not clauses:
        return False
    params.extend([txn_id, user_id])
    cur.execute(
        "UPDATE transactions SET "
        + ", ".join(clauses)
        + " WHERE txn_id = %s AND user_id = %s AND deleted_at IS NULL AND kind = 'expense' AND commitment_id IS NULL",
        tuple(params),
    )
    return cur.rowcount == 1


def validate(name, args):
    if name == "correct_expense":
        return validate_correction(args)
    if name == "ask_user":
        return validate_ask(args)
    if name in COMMITMENT_TOOLS:
        return validate_commitment_tool(name, args)
    if name in MEMORY_TOOLS:
        return validate_memory_tool(name, args)
    if name in ("record_expense", "record_income"):
        kind = "expense" if name == "record_expense" else "income"
        normalized = {
            "kind": kind,
            "amount": parse_amount(args.get("amount")),
            "txn_date": parse_date(args.get("date")),
            "source": clean_text(args.get("source"), 120),
            "memo": clean_text(args.get("memo"), 255),
        }
        normalized["category"] = category_for(kind, args.get("category_code"))
        return normalized
    if name == "query_money":
        start = datetime.strptime(str(args.get("from")), "%Y-%m-%d").date()
        end = datetime.strptime(str(args.get("to")), "%Y-%m-%d").date()
        if end < start:
            raise ToolError("range is backwards")
        kind = args.get("kind")
        if kind not in ("expense", "income"):
            raise ToolError("kind must be expense or income")
        return {"from": start, "to": end, "kind": kind, "category_code": args.get("category_code")}
    raise ToolError("unknown tool " + str(name))


def execute(name, args, user_id):
    if name == "correct_expense":
        txn_id = args.get("txn_id")
        if not is_int(txn_id) or not 1 <= txn_id <= MAX_ID:
            raise ToolError("missing txn_id")
        with db.cursor(commit=True) as cur:
            updated = apply_correction_in_cursor(cur, user_id, txn_id, args)
        if not updated:
            raise ToolError("transaction not found")
        return {"txn_id": txn_id, "fields": list(args["fields"])}
    if name in ("record_expense", "record_income"):
        txn_id = db.execute(
            "INSERT INTO transactions (user_id, kind, amount, txn_date, category_id, source, memo, source_kind) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, 'chat')",
            (
                user_id,
                args["kind"],
                args["amount"],
                args["txn_date"],
                args["category"]["category_id"],
                args["source"],
                args["memo"],
            ),
        )
        return {
            "txn_id": txn_id,
            "kind": args["kind"],
            "amount": args["amount"],
            "date": args["txn_date"].isoformat(),
            "date_label": jp_date(args["txn_date"]),
            "source": args["source"],
            "category": args["category"]["category_name"],
        }
    if name == "save_fact":
        db.execute(
            "INSERT INTO memory_fact (user_id, topic, value) VALUES (%s, %s, %s) "
            "ON DUPLICATE KEY UPDATE value = VALUES(value)",
            (user_id, args["topic"], args["value"]),
        )
        return {"topic": args["topic"], "label": args["label"], "value": args["value"]}
    if name == "search_history":
        message_sql = (
            "SELECT body, created_at FROM chat_message "
            "WHERE user_id = %s AND role = 'user' AND INSTR(body, %s) > 0 "
        )
        message_params = [user_id, args["keyword"]]
        txn_sql = (
            "SELECT t.txn_id, t.kind, t.amount, t.txn_date, t.source, c.category_name "
            "FROM transactions t JOIN categories c ON c.category_id = t.category_id "
            "WHERE t.user_id = %s AND t.deleted_at IS NULL "
            "AND (INSTR(t.source, %s) > 0 OR INSTR(t.memo, %s) > 0) "
        )
        txn_params = [user_id, args["keyword"], args["keyword"]]
        if args["from"]:
            message_sql += "AND DATE(created_at) >= %s "
            txn_sql += "AND t.txn_date >= %s "
            message_params.append(args["from"])
            txn_params.append(args["from"])
        if args["to"]:
            message_sql += "AND DATE(created_at) <= %s "
            txn_sql += "AND t.txn_date <= %s "
            message_params.append(args["to"])
            txn_params.append(args["to"])
        message_sql += "ORDER BY message_id DESC LIMIT %s"
        txn_sql += "ORDER BY t.txn_date DESC, t.txn_id DESC LIMIT %s"
        message_params.append(HISTORY_ROWS)
        txn_params.append(HISTORY_ROWS)
        messages = [
            {"body": row["body"], "at": row["created_at"].strftime("%Y-%m-%d")}
            for row in db.fetch_all(message_sql, tuple(message_params))
        ]
        transactions = [
            {
                "txn_id": row["txn_id"],
                "kind": row["kind"],
                "amount": int(row["amount"]),
                "date": row["txn_date"].isoformat(),
                "source": row["source"],
                "category": row["category_name"],
            }
            for row in db.fetch_all(txn_sql, tuple(txn_params))
        ]
        return {
            "keyword": args["keyword"],
            "from": args["from"].isoformat() if args["from"] else None,
            "to": args["to"].isoformat() if args["to"] else None,
            "messages": messages,
            "transactions": transactions,
        }
    if name == "query_money":
        sql = (
            "SELECT c.category_name AS category, SUM(t.amount) AS total, COUNT(*) AS n "
            "FROM transactions t JOIN categories c ON c.category_id = t.category_id "
            "WHERE t.user_id = %s AND t.deleted_at IS NULL AND t.kind = %s "
            "AND t.txn_date BETWEEN %s AND %s "
        )
        params = [user_id, args["kind"], args["from"], args["to"]]
        if args.get("category_code"):
            sql += "AND c.code = %s "
            params.append(args["category_code"])
        sql += "GROUP BY c.category_id, c.category_name ORDER BY total DESC"
        rows = db.fetch_all(sql, tuple(params))
        total = sum(int(r["total"]) for r in rows)
        return {
            "kind": args["kind"],
            "from": args["from"].isoformat(),
            "to": args["to"].isoformat(),
            "total": total,
            "rows": [{"category": r["category"], "total": int(r["total"]), "count": int(r["n"])} for r in rows],
        }
    raise ToolError("unknown tool " + str(name))
