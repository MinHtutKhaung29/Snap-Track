import base64
import json
import os
import re
from datetime import datetime

from app.chat import tools as toolbox
from app.receipts.storage import absolute_path
from app.shared import ai

ISO_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
MAX_AMOUNT = 10_000_000
MIN_YEAR = 2000

SYSTEM = (
    "You read payment evidence for a Japanese personal expense tracker. "
    "The image may be a paper receipt, a photo of one, a screenshot of a payment app, "
    "a bank transfer confirmation, an order confirmation, an invoice, "
    "or a photo of something the user bought with no price in the picture. "
    "You extract what is actually visible and never guess: a value you cannot read is null."
)

PROMPT = (
    "Extract the payment details from this image.\n"
    "- amount: the final amount the user paid, tax included, in whole yen. "
    "On a receipt that is 合計 / お買上金額 / 総計 / 領収金額, never 小計, a line item, the tax line, 預り or 釣銭. "
    "On a screenshot it is the transferred or charged amount, labelled 金額 / 合計 / 支払金額 / 送金額 / charged. "
    "Ignore balances, points, fees that were not charged, and account totals.\n"
    "- date: the payment date as YYYY-MM-DD. Japanese eras: 令和 = 2018 + n, 平成 = 1988 + n, 昭和 = 1925 + n. "
    "A screenshot often shows a timestamp; use its date only.\n"
    "- evidence_type: receipt, screenshot, invoice, or other.\n"
    "- Read source by that evidence_type: a receipt gives the shop (店名 / 店舗 / 販売者), "
    "a payment or transfer screenshot gives the recipient (振込先 / 宛先 / 送金先 / payee), "
    "an invoice gives the issuer (発行元 / 請求元).\n"
    "- source: that name exactly as printed. A transfer confirmation always shows a 振込先 / 宛先 row: "
    "fill source from it even when the image is mostly an amount and a green checkmark. "
    "On a receipt use the shop name at the top or in the 領収書 header. "
    "A person, a service, a utility, an app name all count. Never the user's own name, "
    "never the user's own bank or account.\n"
    "- category_code: exactly one of food, transport, daily, social, utility, other.\n"
    "- is_payment: true when the image shows money the user actually paid. "
    "A receipt, a payment screenshot, a transfer confirmation are true. "
    "If the image is not money the user paid, such as a shopping cart before payment, a price list, "
    "a menu, a bank balance, an unpaid invoice, or a chat message, is_payment is false.\n"
    "- single_payment: true only when the image shows one single completed payment. "
    "If several different payments appear, single_payment is false and amount is null. "
    "Never pick one payment out of several.\n"
    "Return null for any field you cannot read. Never invent a digit."
)

CATEGORY_CODES = ["food", "transport", "daily", "social", "utility", "other"]

SCHEMA = {
    "type": "object",
    "properties": {
        "is_payment": {"type": "boolean"},
        "single_payment": {"type": "boolean"},
        "evidence_type": {"type": "string", "enum": ["receipt", "screenshot", "invoice", "other"]},
        "date": {"type": "string", "nullable": True},
        "source": {"type": "string", "nullable": True},
        "amount": {"type": "integer", "nullable": True},
        "category_code": {"type": "string", "enum": CATEGORY_CODES},
        "note": {"type": "string", "nullable": True},
    },
    "required": [
        "is_payment",
        "single_payment",
        "evidence_type",
        "date",
        "source",
        "amount",
        "category_code",
    ],
}


def parse_purchase_caption(value):
    if not isinstance(value, str):
        return None, None
    text = value.strip()
    if len(text) > 32:
        return None, None
    if re.fullmatch(r"(?i)i bought this[.!?]*", text):
        return "purchase", None
    normalized = text.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    match = re.fullmatch(r"(?:¥|￥)?([1-9][0-9]{0,2}(?:,[0-9]{3})*|[1-9][0-9]*)(?:円)?", normalized)
    if not match:
        return None, None
    digits = match.group(1).replace(",", "")
    if len(digits) > len(str(MAX_AMOUNT)):
        return None, None
    amount = int(digits)
    return ("amount", amount) if valid_yen_amount(amount) else (None, None)


def valid_yen_amount(value):
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= MAX_AMOUNT


def valid_caption_proposal(result):
    return (
        isinstance(result, dict)
        and result.get("is_payment") is False
        and result.get("single_payment") is False
        and result.get("evidence_type") == "other"
        and isinstance(result.get("purchase_photo_kind"), str)
        and result.get("purchase_photo_kind") in {"beverage_item", "single_item", "single_price_tag"}
        and "visible_price" in result
        and (result["visible_price"] is None or valid_yen_amount(result["visible_price"]))
    )


def photo_gate(extracted):
    if not isinstance(extracted, dict):
        return False, "invalid"
    if extracted.get("is_payment") is not True:
        return False, "not_payment"
    if extracted.get("single_payment") is not True:
        return False, "multi_payment"
    amount = extracted.get("amount")
    if amount is None:
        return False, "missing_amount"
    if not isinstance(amount, int) or isinstance(amount, bool):
        return False, "invalid_amount"
    if not 1 <= amount <= MAX_AMOUNT:
        return False, "invalid_amount"
    raw_date = extracted.get("date")
    if not isinstance(raw_date, str) or ISO_DAY.fullmatch(raw_date) is None:
        return False, "invalid_date"
    try:
        parsed = datetime.strptime(raw_date, "%Y-%m-%d").date()
    except ValueError:
        return False, "invalid_date"
    if parsed.year < MIN_YEAR:
        return False, "invalid_date"
    if parsed > toolbox.today_jst():
        return False, "future_date"
    return True, "ok"

PURCHASE_SCHEMA = {
    **SCHEMA,
    "properties": {
        **SCHEMA["properties"],
        "purchase_photo_kind": {"type": "string", "enum": ["beverage_item", "single_item", "single_price_tag", "ineligible"]},
        "visible_price": {"type": "integer", "nullable": True},
    },
    "required": SCHEMA["required"] + ["purchase_photo_kind", "visible_price"],
}

PURCHASE_PROMPT = PROMPT + (
    "\\nAlso classify purchase-photo evidence without changing any payment fields. A single clearly identifiable beverage product, "
    "including a simple labeled bottle illustration, drawing, or photo, is eligible even when no price is visible: "
    "set purchase_photo_kind=beverage_item and visible_price=null. A single clearly identifiable non-beverage product "
    "or illustration with no visible price is eligible as purchase_photo_kind=single_item. A single clearly labeled "
    "price tag with one readable whole-yen price is eligible as purchase_photo_kind=single_price_tag. Set visible_price "
    "only to one whole-yen price visibly labeled on that item or tag; otherwise set it to null. Missing price alone is "
    "not a reason to mark an image ineligible. Set purchase_photo_kind=ineligible only for payment evidence (including "
    "multiple or unclear payments), screenshots, invoices, pending or declined payments, carts, lists, refunds, "
    "multiple items or an unclear photo, or a price that is shown but unreadable or contradictory. Never treat a product "
    "price as an amount paid, and do not change is_payment, single_payment, or evidence_type to make a purchase item eligible."
)


def read_receipt(relative_path, caption_eligible=False):
    path = absolute_path(relative_path)
    if not os.path.exists(path):
        raise ai.AIError("missing_file", relative_path)
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode("ascii")
    contents = [
        {
            "role": "user",
            "parts": [
                {"text": PROMPT},
                {"inline_data": {"mime_type": "image/jpeg", "data": data}},
            ],
        }
    ]
    if caption_eligible:
        contents[0]["parts"][0]["text"] = PURCHASE_PROMPT
    raw = ai.generate_raw(SYSTEM, contents, schema=PURCHASE_SCHEMA if caption_eligible else SCHEMA)
    return json.loads(raw)
