import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

DUE_PAGE = "\n".join(
    [
        '{% extends "base.html" %}',
        "{% block title %}支払い予定 — Snap &amp; Track{% endblock %}",
        "{% block heading %}支払い予定{% endblock %}",
        "{% block content %}",
        '<section class="due">',
        '  {% if note %}<p class="note" role="status">{{ note }}</p>{% endif %}',
        '  {% if error_message %}<p class="err" role="alert">{{ error_message }}</p>{% endif %}',
        "  {% if not rows %}",
        '  <div class="empty">',
        "    <p class=\"empty-title\">支払い予定はありません</p>",
        '    <p class="hint">チャットで「家賃 85000円 27日払い」のように話しかけると登録できます。</p>',
        '    <a class="primary btn-link" href="/chat">チャットへ</a>',
        "  </div>",
        "  {% else %}",
        '  <ul class="list">',
        "    {% for r in rows %}",
        '    <li class="item{% if r.is_due %} due{% endif %}{% if r.overdue %} overdue{% endif %}">',
        '      <div class="item-head">',
        '        <span class="item-title">{{ r.title }}</span>',
        '        <span class="item-kind">{{ "分割払い" if r.kind == "installment" else "毎月の支払い" }}</span>',
        "      </div>",
        '      <div class="item-amount">¥{{ "{:,}".format(r.next_amount) }}</div>',
        '      <div class="sheet">',
        '        <div class="row"><span class="row-k">次回</span><span class="row-v">{{ r.next_due_date_label }}{% if r.overdue %} <em class="flag">期限超過</em>{% endif %}</span></div>',
        '        <div class="row"><span class="row-k">分類</span><span class="row-v">{{ r.category_name }}</span></div>',
        '        <div class="row"><span class="row-k">支払済み</span><span class="row-v">{% if r.kind == "installment" %}{{ r.paid_count }} / {{ r.months }} 回{% else %}{{ r.paid_count }} 回{% endif %}</span></div>',
        '        {% if r.kind == "installment" %}<div class="row"><span class="row-k">残り</span><span class="row-v">{{ r.remaining }} 回</span></div>{% endif %}',
        "      </div>",
        '      <p class="hint">支払ったら、チャットで支払い名を教えてください。</p>',
        "    </li>",
        "    {% endfor %}",
        "  </ul>",
        "  {% endif %}",
        "</section>",
        "{% endblock %}",
        "",
    ]
)

MSG_PART = "\n".join(
    [
        "{% set p = m.payload %}",
        '{% if p and p.type in ("commitment_payment", "commitment_proposal") %}',
        '<div class="msg bot" data-message-id="{{ m.message_id }}">',
        '  <p>この記録は保存されていません。{% if p.preview and p.preview.title %}（{{ p.preview.title }}）{% endif %}</p>',
        '  {% if show_time and m.created_at %}<span class="ts">{{ m.created_at.strftime("%H:%M") }}</span>{% endif %}',
        "</div>",
        '{% elif p and p.type == "commitment" and p.commitment %}',
        '<div class="msg bot entry">',
        '  <div class="amt">¥{{ "{:,}".format(p.commitment.amount) }}</div>',
        '  <div class="meta"><span>{{ p.commitment.title }}</span>{% if p.commitment.category_name %}<span class="cat"><i></i>{{ p.commitment.category_name }}</span>{% endif %}</div>',
        '  <div class="meta"><span class="sub">{{ p.commitment.schedule_label }}</span><span class="sub">初回 {{ p.commitment.next_due_date_label }}</span></div>',
        '  <a class="more" href="/commitments">支払い予定を見る</a>',
        "</div>",
        "{% else %}",
        '<div class="msg bot"><p>{{ m.body }}</p>{% if show_time and m.created_at %}<span class="ts">{{ m.created_at.strftime("%H:%M") }}</span>{% endif %}</div>',
        "{% endif %}",
        "",
    ]
)

CSS = "\n".join(
    [
        ".due{padding-bottom:calc(16px + env(safe-area-inset-bottom))}",
        ".list{list-style:none;margin:0;padding:0;display:grid;gap:12px}",
        ".item{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:16px}",
        ".item.overdue{border-color:var(--overdue)}",
        ".item-head{display:flex;align-items:baseline;gap:8px}",
        ".item-title{flex:1;min-width:0;font-size:var(--t3);font-weight:600;line-height:1.4;color:var(--muted);overflow-wrap:anywhere}",
        ".item.due .item-title{color:var(--fg)}",
        ".item-kind{flex:0 0 auto;font-size:var(--t5);color:var(--muted);letter-spacing:.04em}",
        ".item-amount{margin:4px 0 12px;font-size:var(--t2);font-weight:600;line-height:1.3;letter-spacing:-.01em;color:var(--muted);font-variant-numeric:tabular-nums}",
        ".item.due .item-amount{font-size:var(--t1);color:var(--fg)}",
        ".item .sheet{background:var(--field)}",
        ".item .sheet .row{padding:0 12px}",
        ".flag{font-style:normal;font-size:var(--t5);color:var(--ng)}",
        ".item .hint{margin:8px 0 0;font-size:var(--t5)}",
        "",
    ]
)


def write(rel, content):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("wrote", rel.replace(os.sep, "/"), os.path.getsize(path), "bytes")


write(os.path.join("app", "commitments", "templates", "commitments.html"), DUE_PAGE)
write(os.path.join("app", "commitments", "templates", "_commitment_msg.html"), MSG_PART)
write(os.path.join("app", "static", "commitments.css"), CSS)
