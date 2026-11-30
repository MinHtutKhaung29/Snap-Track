# Visual review — 2026-11-28 (phone 390x844, desktop 1280x900)

Captured from the live server on this machine with `tests/ui_report.py`.
Artifacts: `documents/_extract/report_20261128/` (gitignored).
Served for the owner at <http://127.0.0.1:18080>.

## How to point at something

Every screen has an alias, every pin a number, every finding an id, so the owner
can say "fix F2 on C1" instead of describing a position.

| alias | screen | pins |
|---|---|---|
| C1 | chat, phone, light | P1 saved card · P2 confirm card · P3 bill card · P4 composer |
| C2 | chat, phone, dark | P5 bill card · P6 composer |
| R1 | receipt card, light | P7 amount · P8 date · P9 shop · P10 chips · P11 save |
| R2 | receipt card, dark | P12 amount · P13 chips |
| K1 | commitments, empty | none |
| D1 | chat, desktop 1280 | P14 bill card |

Findings: **F1** dropped AI turn (seen twice, no picture — see below) ·
**F2** bill can start in the past · **F3** rent gets an inconsistent category ·
**O1–O3** areas checked and clean.

Pin positions are measured from the element's real box on the page
(`annotations.json`), not placed by eye.

Readable version with the pictures inline: <http://127.0.0.1:18080/report.html>
(rebuilt by `tools/make_report.py` — one file, images embedded, theme toggle,
filters and tabs).

Every screen was reached by real use: register, then three chat turns, then a
photo upload through the camera pill, then the commitments tab.

| where | what is wrong | why it matters | fix |
|---|---|---|---|
| Chat, any theme | 「AIに接続できませんでした。少し待ってからもう一度お試しください。」 appeared for 「ドラッグストア 洗剤 480円」 in one run, and the same message saved normally in the next run | a real user loses a message at random, with no way to know whether it was recorded. This is also what made the browser tests look flaky | decide whether to retry harder, show a retry button, or keep the draft text, then measure the failure rate over ~20 turns |
| Chat, 支払い予定 card | 初回 was `2026年11月25日（水）` while today is `11月28日（土）` — a date in the past | `first_due_date()` picks the due day of that same month when it is not before `start_date`, so the bill is born already overdue (`overdue = next_due_date < today`) | `commitment_start()` in `app/chat/tools.py:318` has no "not in the past" rule; add one, or compute 初回 from today instead of trusting the model |
| Chat, 支払い予定 card | 家賃 was filed as 日用品 in one run and 光熱費 in another | rent is the largest monthly bill and it lands in a different bucket each time, so totals drift | there is no housing category in the fixed nine; either add one or make the prompt say rent goes to `other` |
| Receipts, phone | nothing wrong found | amount, Japanese date, long payee, category chips and the save button all read cleanly at 390 px | — |
| All screens, dark | nothing wrong found | text and the amber warning line stay readable | — |
| Desktop 1280 | layout holds; thread stays centred | — | — |

## Method notes

- Full-page captures draw the sticky header over the thread, which makes the
  first card look duplicated and clipped. That is a capture artifact, not a
  defect: the viewport captures (`phone-chat-top-*`, `phone-chat-bottom-*`) show
  the real layout and were used for the judgement.
- Devices were seeded with the same three turns so the two themes are comparable.
- The photo used for the receipts screen is the repo's generated fixture, so the
  card proves the flow, not real-photo reading accuracy.
