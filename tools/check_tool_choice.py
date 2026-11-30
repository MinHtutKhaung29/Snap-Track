import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from app.chat import service
from app.chat import tools
from app.shared import ai
from app.shared.config import settings

CASES = [
    ("給料日は毎月25日です", "save_fact"),
    ("先月コンビニで何買ったっけ?", "search_history"),
    ("コンビニで何買ったっけ?", "search_history"),
    ("今日 ランチ 850円", "record_expense"),
    ("先月の食費いくら?", "query_money"),
    ("電気代 7800円を毎月27日に払います", "create_bill"),
]

if settings.ai_mode == "stub":
    print("AI_MODE=stub: set the live key first, a stub cannot choose a tool")
    sys.exit(2)

passed = 0
for text, expected in CASES:
    result = ai.generate(service.system_prompt(0), [ai.user_turn(text)], tools.TOOL_DECLS)
    calls = result["calls"]
    got = calls[0]["name"] if calls else "(text) " + (result["text"] or "")[:40]
    args = calls[0].get("args") if calls else {}
    ok = got == expected
    passed += 1 if ok else 0
    print(("PASS " if ok else "FAIL ") + text + "  -> " + str(got) + " " + str(args))

print()
print("SCORE " + str(passed) + "/" + str(len(CASES)))
sys.exit(0 if passed == len(CASES) else 1)
