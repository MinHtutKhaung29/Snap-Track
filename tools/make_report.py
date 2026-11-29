import base64
import io
import json
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(ROOT, "documents", "_extract", "report_20261129")
OUT = os.path.join(SRC, "report.html")

SHOTS = [
    ("phone-chat-light", "C1", "Chat, phone, light 390x844", "phone-chat-light.png",
     "Five turns in one thread, every one saved at once. No confirm card anywhere. The rent bill is a saved card too, with 初回 and an undo."),
    ("phone-chat-dark", "C2", "Chat, phone, dark 390x844", "phone-chat-dark.png",
     "The same state with the dark palette. Body text and the cards stay readable."),
    ("phone-receipts-light", "R1", "Receipt card, light", "phone-receipts-light.png",
     "The uploaded photo was read as ¥3,200 on 2026年11月25日（水） from 東京電力エナジーパートナー."),
    ("phone-receipts-dark", "R2", "Receipt card, dark", "phone-receipts-dark.png",
     "The same card in dark. The category chips keep their contrast."),
    ("phone-commitments-light", "K1", "Commitments, after one chat", "phone-commitments-light.png",
     "The rent bill is already here because the chat message saved it. 次回 2026年12月25日, 分類 その他."),
    ("desktop-chat", "D1", "Chat, desktop 1280x900", "desktop-chat.png",
     "The thread stays centred. The card drawn above the header is the sticky-header artifact of a full-page screenshot."),
]

PINS = {
    "phone-chat-light.png": [
        ("P1", "saved card", "ok", "The first expense saved without a confirm step."),
        ("P2", "latest saved card", "ok", "The fifth turn also saved. No dropped AI turn."),
        ("P3", "bill card", "ok", "Rent saved at once: 初回 2026年12月25日, 分類 その他. F2 and F3 fixed."),
        ("P4", "composer", "ok", "Composer with the camera pill."),
    ],
    "phone-chat-dark.png": [
        ("P5", "bill card", "ok", "The same saved rent card in dark."),
        ("P6", "composer", "ok", "Composer, dark palette."),
    ],
    "phone-receipts-light.png": [
        ("P7", "amount row", "ok", "¥3,200 read from the photo."),
        ("P8", "date row", "ok", "Japanese date form, 2026年11月25日（水）."),
        ("P9", "shop row", "ok", "The long payee wraps instead of ending in an ellipsis."),
        ("P10", "category chips", "ok", "Six chips wrap to two rows without clipping."),
        ("P11", "save button", "ok", "Single primary action, full width."),
    ],
    "phone-receipts-dark.png": [
        ("P12", "amount row", "ok", "Same amount in dark."),
        ("P13", "category chips", "ok", "Chips keep contrast in dark."),
    ],
    "phone-commitments-light.png": [
        ("P14", "rent row", "ok", "The saved bill is listed: ¥80,000, 次回 2026年12月25日."),
        ("P15", "rent category", "ok", "分類 その他, the same value every run."),
    ],
    "desktop-chat.png": [
        ("P16", "bill card", "ok", "The same saved rent card on desktop."),
    ],
}

FINDINGS = [
    ("F1", "fixed", "Chat, any theme", "P2 · forced run",
     "A dropped AI turn used to lose the message.",
     "It now keeps the typed text, offers one 再試行, and replays the same turn key: one row, one card.",
     "Forced-provider browser run 35/35 (fail twice, then succeed) and live ui_instant 8/8. Evidence: documents/_extract/ui_instant/f1-failed.png and f1-recovered.png."),
    ("F2", "fixed", "Chat, bill card", "P3 · P14",
     "初回 used to be a past date: 2026年11月25日 on 11月28日.",
     "The store now floors a new schedule at JST today before INSERT, and a stale preview is rejected.",
     "The card shows 初回 2026年12月25日. test_commitments covers due_day 25/28/30 and a proposal confirmed after midnight."),
    ("F3", "fixed", "Chat, bill card", "P3 · P15",
     "家賃 used to drift between 日用品 and 光熱費.",
     "The server maps a rent title to その他 before the category lookup, so the model cannot move it.",
     "Same message, repeated runs: その他 on the card and in the commitments list. 電気代 still resolves to 光熱費."),
    ("OK1", "ok", "Receipts, R1 and R2", "P7 — P13",
     "No defect found: amount, Japanese date, wrapped payee, category chips and the save button all hold at 390 px, in both themes.",
     "This is the screen the owner reviews most.",
     "Nothing to change."),
    ("OK2", "ok", "Chat, dark, C2", "P5 · P6",
     "No defect found in the dark palette.",
     "Dark is reached automatically from the system setting.",
     "Nothing to change."),
    ("OK3", "ok", "Desktop, D1", "P16",
     "No defect found at 1280 wide: the thread stays centred.",
     "The app is reviewed on a laptop even though the target is a phone.",
     "Nothing to change."),
]

STATS = [
    ("6", "screenshots", ""),
    ("3", "fixed", "ok-stat"),
    ("0", "open", ""),
    ("3", "areas clean", "ok-stat"),
]


def data_uri(name):
    img = Image.open(os.path.join(SRC, name)).convert("RGB")
    if img.width > 820:
        img = img.resize((820, round(img.height * 820 / img.width)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=82, method=4)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def load_annotations():
    path = os.path.join(SRC, "annotations.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def pin_html(marks, needles):
    out = []
    for pin_id, label, kind, note in needles:
        found = next((m for m in marks if m["label"] == label), None)
        if not found:
            continue
        out.append(
            '<span class="pin pin-' + kind + '" style="left:' + str(found["x"]) + "%;top:" + str(found["y"]) + '%"'
            ' title="' + pin_id + " " + label + '">' + pin_id + "</span>"
        )
    return "".join(out)


def legend_html(needles):
    items = []
    for pin_id, label, kind, note in needles:
        items.append(
            '<li class="lg-' + kind + '"><b>' + pin_id + "</b><span>" + label + " — " + note + "</span></li>"
        )
    return '<ul class="legend">' + "".join(items) + "</ul>"


def stat_cards():
    return "\n".join(
        '<div class="stat-badge ' + cls + '"><div class="stat-badge-val">' + val + "</div>"
        '<div class="stat-badge-label">' + label + "</div></div>"
        for val, label, cls in STATS
    )


def tab_buttons():
    return "\n".join(
        '<button class="tab-btn' + (" active" if i == 0 else "") + '" data-tab="' + key + '">'
        '<span class="tab-alias">' + alias + "</span>" + label + "</button>"
        for i, (key, alias, label, _, _) in enumerate(SHOTS)
    )


def tab_images(marks_by_shot):
    parts = []
    for i, (key, alias, label, name, caption) in enumerate(SHOTS):
        needles = PINS.get(name, [])
        parts.append(
            '<figure class="shot' + (" active" if i == 0 else "") + '" id="' + key + '-shot">'
            '<div class="shot-head"><span class="alias">' + alias + "</span>" + label + "</div>"
            '<div class="shot-wrap ' + ("wide" if alias.startswith("D") else "narrow") + '"><img src="' + data_uri(name) + '" alt="' + label + '">'
            + pin_html(marks_by_shot.get(name, []), needles)
            + "</div>"
            '<figcaption>' + caption + "</figcaption>"
            + (legend_html(needles) if needles else '<p class="legend empty">No pins on this screen.</p>')
            + "</figure>"
        )
    return "\n".join(parts)


def table_rows():
    rows = []
    for fid, severity, where, seen, what, why, fix in FINDINGS:
        badge = {"high": "err-badge", "medium": "warn-badge", "ok": "ok-badge", "fixed": "ok-badge"}[severity]
        rows.append(
            '<tr id="row-' + fid + '" data-severity="' + severity + '">'
            '<td><span class="fid">' + fid + "</span></td>"
            '<td><span class="status-badge ' + badge + '">' + severity + "</span></td>"
            '<td class="where">' + where + "</td>"
            '<td><div class="issue-desc">' + what + "</div>"
            '<div class="why">' + why + "</div>"
            '<div class="remedy-box"><strong>Fix:</strong> ' + fix + "</div></td>"
            '<td class="seen">' + seen + "</td>"
            "</tr>"
        )
    return "\n".join(rows)


PAGE = """<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Snap &amp; Track — review 2026-11-29</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
:root {
  --bg: #090d16; --panel: #111827; --panel-hdr: #1f2937; --border: #1f2937;
  --border-focus: #3b82f6; --text: #f9fafb; --muted: #9ca3af; --accent: #60a5fa;
  --accent-grad: linear-gradient(135deg, #60a5fa, #3b82f6); --accent-rgb: 96, 165, 250;
  --ok: #34d399; --warn: #fbbf24; --err: #f87171; --bg-soft: #1a2233;
  --shadow-card: 0 4px 20px rgba(0,0,0,0.5), 0 2px 4px rgba(0,0,0,0.3);
  --radius: 12px; --font-sans: 'Manrope', system-ui, -apple-system, sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, monospace;
}
[data-theme="light"] {
  --bg: #f8f9fb; --panel: #ffffff; --panel-hdr: #f1f5f9; --border: #e2e8f0;
  --border-focus: #3b82f6; --text: #0f172a; --muted: #64748b; --accent: #3b82f6;
  --accent-grad: linear-gradient(135deg, #3b82f6, #1d4ed8); --accent-rgb: 59, 130, 246;
  --ok: #0f9d6e; --warn: #b45309; --err: #dc2626; --bg-soft: #f8fafc;
  --shadow-card: 0 4px 20px rgba(0,0,0,0.05), 0 2px 4px rgba(0,0,0,0.02);
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: var(--bg); color: var(--text); font-family: var(--font-sans);
  font-size: 17px; line-height: 1.7; padding-bottom: 64px;
  transition: background-color .25s ease, color .25s ease; }
.container { max-width: 1080px; margin: 0 auto; padding: 28px 20px; }
header { display: flex; justify-content: space-between; align-items: center; gap: 16px;
  margin-bottom: 28px; padding-bottom: 20px; border-bottom: 1px solid var(--border); }
.brand { display: flex; align-items: center; gap: 12px; }
.logo-badge { background: var(--accent-grad); color: #fff; font-weight: 800; width: 52px; height: 52px;
  border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 22px;
  box-shadow: 0 4px 12px rgba(var(--accent-rgb), 0.3); }
.brand-title h1 { font-size: 26px; font-weight: 800; letter-spacing: -0.02em; }
.brand-title p { font-size: 14.5px; color: var(--muted); }
.theme-toggle { background: var(--panel); border: 1px solid var(--border); color: var(--text);
  min-width: 48px; min-height: 48px; border-radius: 10px; cursor: pointer; font-size: 19px;
  transition: all .2s cubic-bezier(0.16, 1, 0.3, 1); }
@media (hover: hover) { .theme-toggle:hover { border-color: var(--border-focus); } }
.theme-toggle:active, .tab-btn:active, .filter-pill:active { transform: scale(0.98); }
:focus-visible { outline: 2px solid var(--border-focus); outline-offset: 2px; }
.howto { background: var(--panel); border: 1px solid var(--border); border-left: 4px solid var(--accent);
  border-radius: var(--radius); padding: 20px 24px; margin-bottom: 24px; font-size: 16px; color: var(--text);
  line-height: 1.8; }
.howto b { color: var(--text); }
.howto code { font-family: var(--font-mono); font-size: 14px; background: var(--bg-soft);
  padding: 2px 7px; border-radius: 5px; border: 1px solid var(--border); }
.stats-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px; margin-bottom: 28px; }
.stat-badge { background: var(--panel); border: 1px solid var(--border); border-radius: var(--radius);
  padding: 20px; text-align: center; box-shadow: var(--shadow-card); }
.stat-badge-val { font-size: 38px; font-weight: 800; line-height: 1.1; }
.stat-badge-label { font-size: 13px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }
.stat-badge.err-stat .stat-badge-val { color: var(--err); }
.stat-badge.warn-stat .stat-badge-val { color: var(--warn); }
.stat-badge.ok-stat .stat-badge-val { color: var(--ok); }
.main-layout { display: grid; grid-template-columns: 1fr; gap: 24px; align-items: start; }
.panel-card { background: var(--panel); border: 1px solid var(--border); border-radius: var(--radius);
  padding: 26px; box-shadow: var(--shadow-card); }
.panel-title { font-size: 19px; font-weight: 800; margin-bottom: 16px; display: flex;
  justify-content: space-between; align-items: center; gap: 8px; }
.panel-title span { font-size: 12.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
.visual-side { position: static; }
.tab-bar { display: flex; flex-wrap: wrap; gap: 4px; background: var(--bg-soft); border: 1px solid var(--border);
  border-radius: 8px; padding: 4px; margin-bottom: 14px; }
.tab-btn { flex: 1 1 auto; background: transparent; border: none; color: var(--muted); padding: 12px 14px;
  border-radius: 8px; cursor: pointer; font-family: var(--font-sans); font-size: 13px; font-weight: 700;
  text-transform: uppercase; letter-spacing: .02em; min-height: 52px;
  transition: all .2s cubic-bezier(0.16, 1, 0.3, 1); }
.tab-btn.active { background: var(--panel); color: var(--text); box-shadow: 0 2px 6px rgba(0,0,0,.15);
  outline: 2px solid var(--accent); outline-offset: -2px; }
.tab-alias { display: inline-block; font-family: var(--font-mono); font-weight: 600; color: var(--accent);
  margin-right: 6px; }
.shot { display: none; }
.shot.active { display: block; }
.shot-head { font-size: 16px; font-weight: 700; margin-bottom: 12px; display: flex; align-items: center; gap: 10px; }
.alias { font-family: var(--font-mono); font-size: 14px; font-weight: 600; background: var(--bg-soft);
  border: 1px solid var(--border); color: var(--accent); padding: 3px 9px; border-radius: 6px; }
.shot-wrap { position: relative; display: block; border-radius: 8px; overflow: hidden; border: 1px solid var(--border); }
.shot-wrap.narrow { max-width: 470px; }
.shot-wrap.wide { max-width: 100%; }
.shot-wrap img { display: block; width: 100%; height: auto; }
.pin { position: absolute; transform: translate(-50%, -50%); font-family: var(--font-mono);
  font-size: 13px; font-weight: 700; padding: 5px 11px; border-radius: 999px; cursor: default;
  box-shadow: 0 3px 10px rgba(0,0,0,.5); border: 2px solid rgba(0,0,0,.4); white-space: nowrap; }
.pin-ok { background: var(--ok); color: #06251b; }
.pin-warn { background: var(--warn); color: #33230a; }
.pin-err { background: var(--err); color: #3a0c0c; }
figcaption { font-size: 15px; color: var(--muted); margin-top: 12px; }
.legend { list-style: none; margin-top: 12px; display: grid; gap: 9px; font-size: 15px; }
.legend li { display: grid; grid-template-columns: 58px 1fr; gap: 10px; align-items: baseline; }
.legend b { font-family: var(--font-mono); font-size: 13px; font-weight: 700; color: var(--text);
  background: var(--bg-soft); border-radius: 5px; padding: 2px 8px; text-align: center; }
.legend.lg-warn b { color: var(--warn); border: 1px solid rgba(251,191,36,.35); }
.legend.lg-err b { color: var(--err); border: 1px solid rgba(248,113,113,.35); }
.legend.lg-ok b { color: var(--ok); border: 1px solid rgba(52,211,153,.3); }
.legend.empty { color: var(--muted); font-style: italic; }
.filter-pills { display: flex; gap: 8px; margin-bottom: 14px; flex-wrap: wrap; }
.filter-pill { background: var(--bg-soft); border: 1px solid var(--border); color: var(--muted);
  padding: 11px 20px; border-radius: 22px; font-size: 14.5px; font-weight: 700; cursor: pointer;
  min-height: 48px; font-family: var(--font-sans); transition: all .2s cubic-bezier(0.16, 1, 0.3, 1); }
@media (hover: hover) { .filter-pill:hover { border-color: var(--accent); color: var(--text); } }
.filter-pill.active { background: var(--accent-grad); color: #fff; border-color: transparent;
  box-shadow: 0 4px 12px rgba(var(--accent-rgb), .2); }
.table-wrap { border: 1px solid var(--border); border-radius: 8px; overflow: hidden; }
table { width: 100%; border-collapse: collapse; text-align: left; }
th { background: var(--panel-hdr); padding: 13px 14px; font-size: 12px; font-weight: 800;
  color: var(--muted); text-transform: uppercase; letter-spacing: .06em; border-bottom: 1px solid var(--border); }
td { padding: 18px 14px; border-bottom: 1px solid var(--border); font-size: 15.5px; vertical-align: top; }
tr:last-child td { border-bottom: none; }
.fid { font-family: var(--font-mono); font-size: 14px; font-weight: 700; color: var(--accent); }
.where { font-weight: 700; font-size: 15px; }
.seen { font-family: var(--font-mono); font-size: 13px; color: var(--muted); }
.issue-desc { font-weight: 600; margin-bottom: 9px; font-size: 15.5px; }
.why { font-size: 14.5px; color: var(--muted); margin-bottom: 11px; }
.remedy-box { font-size: 14.5px; background: var(--bg-soft); padding: 12px 15px; border-radius: 8px;
  border-left: 3px solid var(--accent); line-height: 1.7; }
.status-badge { display: inline-block; padding: 3px 9px; border-radius: 4px; font-size: 10px;
  font-weight: 800; text-transform: uppercase; letter-spacing: .05em; }
.err-badge { background: rgba(248,113,113,.12); color: var(--err); border: 1px solid rgba(248,113,113,.25); }
.warn-badge { background: rgba(251,191,36,.12); color: var(--warn); border: 1px solid rgba(251,191,36,.25); }
.ok-badge { background: rgba(52,211,153,.12); color: var(--ok); border: 1px solid rgba(52,211,153,.25); }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-top: 24px; }
@media (max-width: 760px) { .grid-2 { grid-template-columns: 1fr; } }
.jump { display: flex; gap: 6px; flex-wrap: wrap; }
.jump a { font-size: 14px; font-weight: 700; color: var(--accent); text-decoration: none;
  padding: 11px 16px; border: 1px solid var(--border); border-radius: 999px; background: var(--panel);
  min-height: 44px; display: inline-flex; align-items: center; }
@media (hover: hover) { .jump a:hover { border-color: var(--accent); } }
ul.checks { list-style: none; display: grid; gap: 11px; font-size: 15px; }
ul.checks li { display: flex; gap: 10px; align-items: flex-start; }
ul.checks code, .mono { font-family: var(--font-mono); font-size: 13.5px; }
li .mark { color: var(--ok); font-weight: 800; }
li.miss .mark { color: var(--err); }
.notes { font-size: 15px; color: var(--muted); display: grid; gap: 13px; }
.notes b { color: var(--text); }
</style>
</head>
<body>
<div class="container">
  <header>
    <div class="brand">
      <div class="logo-badge">ST</div>
      <div class="brand-title">
        <h1>Snap &amp; Track — review</h1>
        <p>2026-11-29 · fresh server on 127.0.0.1:8012 · Gemini gemini-3.1-flash-lite</p>
      </div>
    </div>
    <button class="theme-toggle" id="themeToggleBtn" aria-label="Toggle light or dark theme">◑</button>
  </header>
  <nav class="jump">
    <a href="#findings">Findings</a>
    <a href="#pictures">Pictures</a>
    <a href="#proof">Proof and method</a>
  </nav>

  <div class="howto">
    <b>How to point at something.</b> Every screen has an alias — <code>C1</code> chat light,
    <code>C2</code> chat dark, <code>R1</code> receipts light, <code>R2</code> receipts dark,
    <code>K1</code> commitments, <code>D1</code> desktop. Every pin on a picture has a number —
    <code>P1</code>, <code>P2</code> … Every finding has an id — <code>F1</code>, <code>F2</code>, <code>F3</code>.
    So “fix <code>F2</code> on <code>C1</code>” or “the bill card, <code>P3</code>” is enough.
  </div>

  <div class="stats-row">
    __STATS__
  </div>

  <main class="main-layout">
    <section class="report-side">
      <div class="panel-card" id="findings">
        <div class="panel-title">Findings <span id="shownCount"></span></div>
        <div class="filter-pills">
          <button class="filter-pill active" data-filter="all">All</button>
          <button class="filter-pill" data-filter="fixed">Fixed</button>
          <button class="filter-pill" data-filter="ok">Clean</button>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th style="width:52px">ID</th>
                <th style="width:96px">Status</th>
                <th style="width:150px">Where</th>
                <th>Observation and fix</th>
                <th style="width:118px">Seen at</th>
              </tr>
            </thead>
            <tbody id="logTableBody">
__ROWS__
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="visual-side" id="pictures">
      <div class="panel-card">
        <div class="panel-title">What it looks like <span>6 views</span></div>
        <div class="tab-bar">
__TABS__
        </div>
__SHOTS__
      </div>
    </section>
  </main>

  <div class="grid-2" id="proof">
    <div class="panel-card">
      <div class="panel-title">What was proven on this machine</div>
      <ul class="checks">
        <li><span class="mark">✓</span><span><code>test_gate</code> 72/72, <code>test_confirm</code> 93/93, <code>test_commitments</code> 24/24</span></li>
        <li><span class="mark">✓</span><span><code>smoke_auth</code> 10/10, <code>smoke_chat</code> 13/13</span></li>
        <li><span class="mark">✓</span><span><code>test_extract</code> 6/6 live — ¥3,200, 2026-11-25, 東京電力エナジーパートナー</span></li>
        <li><span class="mark">✓</span><span><code>ui_image_forms</code> 11/11, <code>ui_instant</code> 8/8 live and 35/35 under a forced provider failure</span></li>
        <li><span class="mark">✓</span><span>journey <code>chat</code> 12/12 on this checkout</span></li>
        <li class="miss"><span class="mark">✗</span><span>receipts suites cannot run: they need real photos, which are not in the repo</span></li>
      </ul>
    </div>
    <div class="panel-card">
      <div class="panel-title">How these pictures were made</div>
      <div class="notes">
        <div><b>Same clicks a user makes.</b> Register, five chat turns, one photo through the camera pill, then the other tabs.</div>
        <div><b>Pins are measured, not eyeballed.</b> Each pin position comes from the element's real box on the page, so it stays on the right thing if the picture is scaled.</div>
        <div><b>Full-page shots lie about sticky headers.</b> The header is drawn over the thread, which makes the first card look doubled. That is the capture, not a layout bug.</div>
        <div><b>The photo is the repo's own fixture.</b> It proves the flow, not real-receipt reading accuracy.</div>
        <div><b>Which code these show.</b> A fresh server on 8012 from commit 84579fb, after every M5 code change landed.</div>
        <div><b>All three findings are fixed.</b> F1, F2 and F3 were reproduced first, then fixed at the root and proven by the checks on the left.</div>
      </div>
    </div>
  </div>
</div>

<script>
let filter = 'all';

function applyFilter() {
  const rows = Array.from(document.querySelectorAll('#logTableBody tr'));
  let shown = 0;
  rows.forEach(row => {
    const sev = row.getAttribute('data-severity');
    const match = filter === 'all' || sev === filter;
    row.style.display = match ? '' : 'none';
    if (match) shown++;
  });
  document.getElementById('shownCount').textContent = shown + ' of ' + rows.length;
}

document.querySelectorAll('.filter-pill').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.filter-pill').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    filter = btn.getAttribute('data-filter');
    applyFilter();
  });
});

document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.querySelectorAll('.shot').forEach(s => s.classList.remove('active'));
    const target = document.getElementById(btn.getAttribute('data-tab') + '-shot');
    if (target) { target.classList.add('active'); }
  });
});

document.getElementById('themeToggleBtn').addEventListener('click', () => {
  const el = document.documentElement;
  el.setAttribute('data-theme', el.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
});

applyFilter();
</script>
</body>
</html>
"""


def main():
    marks = load_annotations()
    html = (
        PAGE.replace("__STATS__", stat_cards())
        .replace("__ROWS__", table_rows())
        .replace("__TABS__", tab_buttons())
        .replace("__SHOTS__", tab_images(marks))
    )
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(html)
    pinned = sum(len(v) for v in PINS.values())
    print("wrote " + OUT)
    print("size " + str(os.path.getsize(OUT)) + " bytes, pins configured " + str(pinned))


if __name__ == "__main__":
    main()
