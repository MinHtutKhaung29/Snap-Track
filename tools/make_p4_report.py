import base64
import io
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.join(ROOT, "documents", "_extract", "p4-report")
OUT = os.path.join(SRC, "report.html")

SHOTS = [
    ("P1", "01-fact-light.png", "Phone, light — remembered fact",
     "「私の給料日は毎月25日です」 → the new save_fact tool fires and the chat answers 「覚えました: 給料日 = 25」. No confirm card, because no money was written."),
    ("P2", "02-history-light.png", "Phone, light — history answer",
     "「コンビニで何買ったっけ?」 → search_history finds the ¥400 purchase plus the user's own words. The bot's own echo lines stay out of the answer."),
    ("P3", "03-thread-light.png", "Whole thread, light",
     "Three turns in one permanent thread: a purchase saved without asking, a fact remembered, then a question answered from the user's own history."),
    ("P4", "04-history-dark.png", "Phone, dark — same state",
     "Dark mode reuses the existing plain-text bubble, so nothing invented a new card shape."),
]

STATS = [
    ("2", "new tools", "save_fact, search_history"),
    ("33", "logic checks green", "tests/test_memory.py"),
    ("6/6", "real model picks the right tool", "tools/check_tool_choice.py"),
    ("11/11", "live chat journey", "tests/smoke_chat.py"),
]

FLOW = [
    ("You type one line", "「私の給料日は毎月25日です」 / 「コンビニで何買ったっけ?」"),
    ("The model may call one of 9 tools", "Only save_fact or search_history can touch this feature. It never writes SQL and never sees a user id."),
    ("The server checks every argument", "Closed topic list, 1–31 day normalisation, 1–64 characters, real dates. A bad argument writes nothing."),
    ("The row is yours only", "Every query carries user_id from the session, so one user can never read another's facts or history."),
]

EVIDENCE = [
    ("E1", "Bad topic, blank value, control character, oversize value and an extra argument are all refused", "tests/test_memory.py", "PASS"),
    ("E2", "「25日」 normalises to 25; 0 and 32 are refused", "tests/test_memory.py", "PASS"),
    ("E3", "A second save updates the same topic instead of adding a row", "tests/test_memory.py", "PASS"),
    ("E4", "Facts and history are per user", "tests/test_memory.py", "PASS"),
    ("E5", "A keyword of % is a literal percent, not a wildcard", "tests/test_memory.py", "PASS"),
    ("E6", "Bot echo lines stay out of a history answer", "tests/test_memory.py", "PASS"),
    ("E7", "A saved fact rides into the next system prompt as 「給料日: 25」", "tests/test_memory.py", "PASS"),
    ("E8", "The real model chooses both new tools with usable arguments", "tools/check_tool_choice.py", "6/6"),
    ("E9", "The same journeys work over HTTP on a live server", "tests/smoke_chat.py on :8011", "11/11"),
    ("E10", "Nothing else on the chat spine broke", "test_gate 15/15 · test_confirm 15/15 · test_commitments OK · smoke_auth 10/10", "PASS"),
]

DECISIONS = [
    ("D1", "64 characters, not 255", "The plan said 255, but the real column is VARCHAR(64). The checker refuses at 64 so MySQL can never silently cut a fact short."),
    ("D2", "No read_facts tool", "The specification already puts facts into every prompt. A tool the model never needs is one more chance to call the wrong thing."),
    ("D3", "INSTR, not LIKE", "A plain substring search needs no escaping, so a search for 「%」 cannot turn into 'match everything'."),
    ("D4", "No confirm card for facts", "The confirm card exists to stop wrong amounts. Remembering a salary day writes no money, so asking twice would be noise."),
]

OPEN = [
    ("G1", "The full gate was not re-run on this code",
     "Port 8010 still serves the process started before the change, and another agent is using it. Do: restart 8010, then run ui_image_forms, ui_instant and the login/chat journeys."),
    ("G2", "query_money still ignores keyword and group_by",
     "The same P4 section of the plan lists both. 「先月コンビニでいくら?」 currently answers with all spending, not just the convenience store."),
    ("G3", "History search does not read receipt photos",
     "search_history looks at chat messages and money rows only. A receipt saved through the camera is reachable by its amount, not by its shop name."),
    ("G4", "Nothing is committed yet",
     "The change sits on top of another agent's branch fix/setup-and-test-waits (PR #5). Decide: own branch and PR, or fold into #5. A patch backup waits in %TEMP%."),
]


def data_uri(name, width=560):
    path = os.path.join(SRC, name)
    img = Image.open(path).convert("RGB")
    if img.width > width:
        img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=84, method=4)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def pill(code, kind=""):
    return '<span class="code ' + kind + '">' + code + "</span>"


def stat_cards():
    out = []
    for big, label, detail in STATS:
        out.append(
            '<div class="stat"><div class="big">' + big + '</div><div class="label">' + label
            + '</div><div class="detail">' + detail + "</div></div>"
        )
    return "\n".join(out)


def shot_cards():
    out = []
    for code, name, caption, text in SHOTS:
        out.append(
            '<figure class="shot" id="' + code.lower() + '"><img alt="' + caption + '" src="' + data_uri(name) + '">'
            '<figcaption>' + pill(code) + "<strong>" + caption + "</strong><span>" + text + "</span></figcaption></figure>"
        )
    return "\n".join(out)


def flow_steps():
    out = []
    for index, (title, text) in enumerate(FLOW, start=1):
        out.append(
            '<li id="f' + str(index) + '">' + pill("F" + str(index)) + "<div><strong>" + title
            + "</strong><span>" + text + "</span></div></li>"
        )
    return "\n".join(out)


def evidence_rows():
    out = []
    for code, what, how, result in EVIDENCE:
        out.append(
            '<tr id="' + code.lower() + '"><td>' + pill(code) + "</td><td>" + what
            + '</td><td class="mono">' + how + '</td><td class="pass">' + result + "</td></tr>"
        )
    return "\n".join(out)


def decision_rows():
    out = []
    for code, title, text in DECISIONS:
        out.append(
            '<li id="' + code.lower() + '">' + pill(code) + "<div><strong>" + title
            + "</strong><span>" + text + "</span></div></li>"
        )
    return "\n".join(out)


def open_rows():
    out = []
    for code, title, text in OPEN:
        out.append(
            '<li id="' + code.lower() + '">' + pill(code, "warn") + "<div><strong>" + title
            + "</strong><span>" + text + "</span></div></li>"
        )
    return "\n".join(out)


def jump_bar():
    groups = [
        ("Pictures", [code for code, _, _, _ in SHOTS]),
        ("Flow", ["F" + str(index) for index in range(1, len(FLOW) + 1)]),
        ("Evidence", [code for code, _, _, _ in EVIDENCE]),
        ("Decisions", [code for code, _, _ in DECISIONS]),
        ("Gaps", [code for code, _, _ in OPEN]),
    ]
    parts = []
    for label, codes in groups:
        links = " ".join('<a href="#' + code.lower() + '">' + code + "</a>" for code in codes)
        parts.append('<div class="jump-group"><span>' + label + "</span>" + links + "</div>")
    return "\n".join(parts)


HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>P4 — facts and history, proven</title>
<style>
  :root {
    --ink: #12161c; --muted: #5c6675; --line: #e3e7ee; --bg: #f6f7fa;
    --card: #ffffff; --accent: #2f5bea; --ok: #0d7a4a; --warn: #8a5a00; --warnbg: #fdf3e0;
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink);
         font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Hiragino Sans", "Yu Gothic", sans-serif;
         line-height: 1.55; }
  .wrap { max-width: 1080px; margin: 0 auto; padding: 40px 24px 72px; }
  header.hero { background: linear-gradient(150deg, #17233d, #2f5bea 85%); color: #fff;
                border-radius: 20px; padding: 36px 34px; }
  header.hero .eyebrow { text-transform: uppercase; letter-spacing: .14em; font-size: 12px; opacity: .8; }
  header.hero h1 { font-size: 32px; line-height: 1.2; margin: 10px 0 12px; }
  header.hero p { margin: 0; max-width: 62ch; font-size: 16px; opacity: .92; }
  header.hero .meta { margin-top: 18px; font-size: 13px; opacity: .75; }
  .howto { margin-top: 14px; background: #eef2ff; border: 1px solid #cdd8ff; color: #23346b;
           border-radius: 12px; padding: 12px 16px; font-size: 13.5px; }
  .howto b { color: #17233d; }
  .jump { display: flex; flex-wrap: wrap; gap: 8px 22px; margin-top: 14px; font-size: 13px; }
  .jump-group { display: flex; align-items: center; gap: 6px; }
  .jump-group > span { color: var(--muted); font-size: 11.5px; text-transform: uppercase;
                       letter-spacing: .08em; margin-right: 2px; }
  .jump a { text-decoration: none; color: var(--accent); font-weight: 600;
            border: 1px solid #cdd8ff; background: #fff; border-radius: 999px; padding: 2px 9px; }
  .jump a:hover { background: #eef2ff; }
  .jump a:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: 18px 0 8px; }
  .stat { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 18px 20px; }
  .stat .big { font-size: 28px; font-weight: 700; letter-spacing: -.02em; }
  .stat .label { font-size: 13px; font-weight: 600; margin-top: 2px; }
  .stat .detail { font-size: 12px; color: var(--muted); margin-top: 4px; word-break: break-word; }
  section { margin-top: 40px; }
  h2 { font-size: 20px; margin: 0 0 6px; letter-spacing: -.01em; }
  .lede { margin: 0 0 18px; color: var(--muted); max-width: 74ch; }
  .code { display: inline-block; font-family: ui-monospace, "Cascadia Mono", Consolas, monospace;
          font-size: 11.5px; font-weight: 700; letter-spacing: .04em; color: #fff; background: #47536b;
          border-radius: 6px; padding: 1px 7px; margin-right: 8px; vertical-align: 1px; }
  .code.warn { background: #a86a00; }
  [id] { scroll-margin-top: 18px; }
  .shots { display: grid; grid-template-columns: repeat(2, 1fr); gap: 22px; }
  figure.shot { margin: 0; background: var(--card); border: 1px solid var(--line); border-radius: 16px;
                overflow: hidden; }
  figure.shot:target, tr:target, li:target { outline: 3px solid #7d9bff; outline-offset: 3px; }
  figure.shot img { display: block; width: 100%; height: auto; background: #eef1f6; }
  figure.shot figcaption { padding: 14px 18px 18px; font-size: 13px; color: var(--muted); }
  figure.shot figcaption strong { display: block; font-size: 12px; letter-spacing: .06em;
                text-transform: uppercase; color: var(--ink); margin: 4px 0 4px; }
  ol.flow { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }
  ol.flow li { display: flex; gap: 6px; background: var(--card); border: 1px solid var(--line);
               border-radius: 14px; padding: 16px 20px; }
  ol.flow strong, ul.plain strong, .open strong { display: block; font-size: 15px; }
  ol.flow span, ul.plain span, .open span { font-size: 13.5px; color: var(--muted); }
  table { width: 100%; border-collapse: collapse; background: var(--card); border: 1px solid var(--line);
          border-radius: 14px; overflow: hidden; font-size: 14px; }
  th, td { text-align: left; padding: 12px 16px; border-bottom: 1px solid var(--line); vertical-align: top; }
  th { font-size: 12px; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); background: #fafbfd; }
  tr:last-child td { border-bottom: 0; }
  td.mono { font-family: ui-monospace, "Cascadia Mono", Consolas, monospace; font-size: 12.5px; color: var(--muted); }
  td.pass { color: var(--ok); font-weight: 700; white-space: nowrap; }
  ul.plain { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }
  ul.plain li { display: flex; gap: 6px; background: var(--card); border: 1px solid var(--line);
                border-radius: 14px; padding: 16px 20px; }
  .open { background: var(--warnbg); border: 1px solid #f0d9ae; border-radius: 14px; padding: 20px 22px; }
  .open h2 { margin-top: 0; color: var(--warn); }
  .open ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; }
  .open li { display: flex; gap: 6px; background: #fffdf8; border: 1px solid #f0d9ae;
             border-radius: 12px; padding: 14px 16px; }
  .open strong { color: #4a3a12; }
  .open span { color: #6b5726; }
  footer { margin-top: 44px; font-size: 12px; color: var(--muted); }
  @media (max-width: 760px) {
    .stats { grid-template-columns: repeat(2, 1fr); }
    .shots { grid-template-columns: 1fr; }
    header.hero h1 { font-size: 25px; }
  }
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="eyebrow">Snap &amp; Track · Phase P4</div>
    <h1>The app can now remember a fact, and search your own history</h1>
    <p>Two tools existed only on paper. They are now built, guarded by the server, proven by tests,
       and used correctly by the real model. The screenshots below are this machine, today.</p>
    <div class="meta">Built and measured 2026-11-28 · Gemini gemini-3.1-flash-lite · MySQL 8.4.9</div>
  </header>

  <div class="howto">
    Every item has a short code. To send me a fix, just name the code — for example
    <b>「fix G2」</b>, <b>「P2 looks wrong」</b>, or <b>「redo E6」</b>.
  </div>
  <nav class="jump">__JUMP__</nav>

  <div class="stats">__STATS__</div>

  <section>
    <h2>What you can say now</h2>
    <p class="lede">Both lines below are real chat turns. P1 is a remembered fact; P2 is a search of the
       user's own past. Neither needed a confirm card, because neither wrote money.</p>
    <div class="shots">__SHOTS__</div>
  </section>

  <section>
    <h2>How it works, in four steps</h2>
    <p class="lede">The model proposes. The server decides. Nothing reaches the database on the model's word alone.</p>
    <ol class="flow">__FLOW__</ol>
  </section>

  <section>
    <h2>What proves it</h2>
    <p class="lede">Each row is a guarantee someone could break later, and the check that would notice.</p>
    <table>
      <thead><tr><th style="width:64px">Code</th><th>Guarantee</th><th>Check</th><th>Result</th></tr></thead>
      <tbody>__EVIDENCE__</tbody>
    </table>
  </section>

  <section>
    <h2>Four decisions worth knowing</h2>
    <ul class="plain">__DECISIONS__</ul>
  </section>

  <section class="open">
    <h2>Honest gaps</h2>
    <p class="lede">These are the things still open. Name the code to send one back to me.</p>
    <ul>__OPEN__</ul>
  </section>

  <footer>Generated by tools/make_p4_report.py · screenshots in documents/_extract/p4-report/ · detail: docs/p4-facts-and-history.md</footer>
</div>
</body>
</html>
"""

html = (
    HTML.replace("__JUMP__", jump_bar())
    .replace("__STATS__", stat_cards())
    .replace("__SHOTS__", shot_cards())
    .replace("__FLOW__", flow_steps())
    .replace("__EVIDENCE__", evidence_rows())
    .replace("__DECISIONS__", decision_rows())
    .replace("__OPEN__", open_rows())
)

with open(OUT, "w", encoding="utf-8") as handle:
    handle.write(html)

print("WROTE " + OUT)
print("BYTES " + str(os.path.getsize(OUT)))
print("CODES " + " ".join(code for code, _, _, _ in SHOTS) + " F1-F4 "
      + " ".join(code for code, _, _, _ in EVIDENCE) + " "
      + " ".join(code for code, _, _ in DECISIONS) + " "
      + " ".join(code for code, _, _ in OPEN))
