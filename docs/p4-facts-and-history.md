# P4 — facts and history search

Built on 2026-11-28, after the fresh-machine setup. This closes the two P4 gaps
named in `docs/status-2026-11-28.md`: `save_fact` (nothing ever wrote
`memory_fact`) and `search_history` (no code anywhere).

## What a user can now do

- 「私の給料日は毎月25日です」 → the fact is stored and the chat replies
  「覚えました: 給料日 = 25」.
- 「コンビニで何買ったっけ?」 → the assistant searches the user's own past
  messages and recorded money and answers with both.
- On every later turn those facts ride in the system prompt, so the assistant
  stops re-asking.

## The contract

`app/chat/tools.py`, tool declarations plus validation:

| Tool | Arguments | Server validation |
|---|---|---|
| `save_fact` | `topic`, `value` | `topic` ∈ `salary_day, rent_day, payday_amount, no_spend_weekday, currency, other`. `value` is trimmed, NFKC-normalised, 1–64 characters, no control characters. For `salary_day`/`rent_day` the value must resolve to a whole day 1–31 (`25日` → `25`). One row per (user, topic), updated in place. |
| `search_history` | `keyword`, `from?`, `to?` | `keyword` trimmed 1–40 characters. `from`/`to` strict `YYYY-MM-DD`, `to ≥ from`. Read-only. |

Both are user-scoped from the session. Neither sits behind the confirm gate,
because neither writes money — the gate exists to stop wrong amounts, not to
confirm a remembered fact.

`app/chat/service.py` puts up to 20 facts into the system prompt as Japanese
labels (`- 給料日: 25`) with an explicit instruction that facts never serve as
evidence for an amount or a date.

## Decisions and why

- **No `read_facts` tool.** `docs/implementation-plan.md` lists one, but
  `docs/base-plan.md` §5 already puts `memory_fact` rows in every prompt. A tool
  the model can never need is one more declaration to mis-call. The plan is the
  older document; the specification won.
- **64 characters, not 255.** The plan says `value` up to 255, but
  `db/schema.py` defines `value VARCHAR(64)`. The schema is what runs, so the
  validator refuses at 64 instead of letting MySQL truncate a fact silently.
- **`INSTR(body, %s) > 0`, not `LIKE`.** A literal substring match needs no
  escaping, so a keyword of `%` or `_` cannot turn into a wildcard. Both scan
  the same rows anyway; this is one fewer bug for the same cost. Proven by the
  「50%引き」 case in `tests/test_memory.py`.
- **Soft-deleted money stays hidden.** `search_history` skips rows with
  `deleted_at` set, so an undone purchase cannot come back as history.
- **Only the user's own words count as history.** The first live screenshot
  showed the answer repeating the bot's own 「記録しました」 lines three times for
  one purchase. The message search is now `role = 'user'`, so an answer lists the
  money rows plus what the person said, not the app's echo. This narrows the
  plan's literal "search `chat_message.body`" on purpose.
- **Plain text replies, not the money card.** The thread template's `answer`
  payload requires `kind`/`total`; a search result is not a total. Both tools
  store `{"type": "text"}`, which renders in the existing fallback bubble.
- **Case-sensitivity** comes from the column collation (`utf8mb4_0900_ai_ci`),
  so `ランチ` and `らんち`… do not match accented-letter style, but ASCII case
  does. No extra `COLLATE` was added.

## Evidence

| # | Guarantee | How it was proven | Result |
|---|---|---|---|
| 1 | Bad topics, blank/control/oversize values, extra arguments are refused | `tests/test_memory.py` | PASS |
| 2 | `25日` normalises to `25`; `0`, `32` refused | `tests/test_memory.py` | PASS |
| 3 | A keyword-only search is accepted; backwards or invalid ranges are refused | `tests/test_memory.py` | PASS |
| 4 | A second save updates the same topic instead of adding a row | `tests/test_memory.py` | PASS |
| 5 | Facts and history are per user | `tests/test_memory.py` | PASS |
| 6 | `%` is a literal character, not a wildcard | `tests/test_memory.py` | PASS |
| 7 | The bot's own echo lines stay out of a history answer | `tests/test_memory.py` | PASS |
| 8 | A chat turn saves the fact and stores no confirm card | `tests/test_memory.py` | PASS |
| 9 | The fact appears in the system prompt as `給料日: 25` | `tests/test_memory.py` | PASS |
| 10 | A history turn answers in a plain bubble | `tests/test_memory.py` | PASS |
| 11 | The real model picks both new tools with usable arguments | `tools/check_tool_choice.py` | 6/6 |
| 12 | The same journey works over HTTP on a live server | `tests/smoke_chat.py http://127.0.0.1:8011` | 11/11 |

Full runs on 2026-11-28, this machine:

```
test_gate          SCORE 15/15
test_confirm       SCORE 15/15
test_memory        SCORE 33/33
test_commitments   OK
smoke_auth         SCORE 10/10   (port 8011)
smoke_chat         SCORE 11/11   (port 8011)
check_tool_choice  SCORE 6/6     (live Gemini)
```

`tests/test_commitments.py` asserted the exact tool list; it now also expects
`save_fact` and `search_history`, so the declaration list cannot drift unnoticed.

## What is not proven yet

- The UI suites (`ui_image_forms`, `ui_instant`, `ui_receipts`) and the
  `login`/`chat` journeys were **not** re-run on this code. The server on 8010 is
  still the process from before this change, so a run there would test old code;
  a second server on 8011 covered the HTTP spine instead. Restart 8010 and run
  the full gate once the other work in the tree is finished.
- The change is uncommitted, because this checkout belongs to another agent's
  branch `fix/setup-and-test-waits` (PR #5) and the isolation path refuses a dirty
  tree. A patch backup is at `%TEMP%\p4-facts-and-history.patch`.
- A visual report with live screenshots is at
  `documents/_extract/p4-report/report.html`, generated by
  `tools/make_p4_report.py` from `tests/capture_p4.py`.
- `query_money` still ignores `keyword` and `group_by`, which `docs/base-plan.md`
  §5 lists. That is P4 scope too, but it was not part of this change.
- The fact labels are Japanese-only in the prompt; an English-speaking user sees
  Japanese topic labels. Acceptable for this app, which answers in Japanese.

## Build note

`.env` stays as it is. Nothing new needs installing, no schema change was
required — `memory_fact` has existed since P0 and was simply never written.
