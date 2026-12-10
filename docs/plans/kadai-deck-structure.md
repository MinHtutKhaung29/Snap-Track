# Kadai Interim Presentation Deck Structure

Source: `pptx/ＭＩＮ ＨＴＵＴ ＫＨＡＵＮＧ K025C2068 - 卒業制作2　中間発表フォーマット.pdf` (4 pages; text layer present on all 4 pages, verified against rendered PNGs at scale 2.0).

## 1. Document Section List (In Order)

The PDF instructs presenters to explain in this exact order (`中間発表では、次の順番で説明してください。`):

1. `1．制作テーマ・システム名` — Project Theme / System Name
2. `2．システムの目的` — System Purpose
3. `3．主な利用者` — Main Users
4. `4．主な機能` — Main Functions
5. `5．現在の進捗` — Current Progress
6. `6．デモ` — Demonstration (Demo)
7. `7．現在の問題・課題` — Current Problems / Issues
8. `8．今後の予定` — Future Plans

Trailing guidance sections in the PDF (pages 3–4, unnumbered):
- `発表時間の目安` — Presentation Time Guidelines
- `発表するときの注意` — Presentation Cautions
- `中間発表で確認するポイント` — Points Checked at the Interim Presentation

*(Note: In the PDF text layer, section numbers use full-width `．`, e.g. `1．制作テーマ・システム名`, which renders visually as `1. 制作テーマ・システム名`.)*

## 2. Per-Section Breakdown and Stated Rules

### Stated Format & Logistics Rules in the PDF

| Rule | PDF Specification |
|---|---|
| Page / slide count | **Not specified.** No minimum or maximum slide count is stated. |
| Fonts / layout | **Not specified.** No font family, size, or template rule is stated. |
| Footer / slide numbers | **Not specified.** |
| Cover fields | **Not specified** in the PDF body (see Section 4 below). |
| File naming | **Not specified** in the PDF body (the PDF file itself is named `ＭＩＮ ＨＴＵＴ ＫＨＡＵＮＧ K025C2068 - 卒業制作2　中間発表フォーマット.pdf`). |
| Deadline | **Not specified** in the PDF. |
| Time allocation (`発表時間の目安`) | **説明 約2分** (Sections 1–5: theme/purpose, main users, main functions, current progress) / **デモ 約2分** (Section 6: live operation of working major functions) / **進捗・課題・今後 約1分** (Sections 7–8: current problems & future plans) / **質疑応答** (Q&A with faculty, duration not specified). Total guided presentation time: ~5 minutes + Q&A. |

### Per-Section Content & Implied Slides

| # | Section | Implied Slides | What Belongs On It (Verbatim Prompts & Requirements) |
|---:|---|---:|---|
| 1 | `1．制作テーマ・システム名` | 1 (can double as cover/opening or follow cover) | Fill in the template: `私たちのグループは、「　」というシステムを制作しています。` State the project theme and system name (`Snap & Track`). |
| 2 | `2．システムの目的` | 1 | Explain `「誰の、どのような課題を解決するのか」` (whose problem and what problem the system solves). Example given: `「○○を利用する人が、△△で困っているという課題を解決するためのシステムです。」` |
| 3 | `3．主な利用者` | 1 | Fill in: `このシステムを主に利用する人は、「　」です。` Explain roles per user type if needed (`必要であれば、利用者ごとの役割も説明してください。`). |
| 4 | `4．主な機能` | 1–2 | Explain about 3–5 main functions (`このシステムの主な機能を、3〜5個程度説明してください。`) and explicitly identify/explain the most important function (`その中で、「最も重要な機能」についても説明してください。`). |
| 5 | `5．現在の進捗` | 1 | Explain implementation status separated into 3 explicit buckets: `完成・動作しているもの` (completed/working), `開発途中のもの` (in development), `まだ未着手のもの` (not yet started). |
| 6 | `6．デモ` | 1+ (plus ~2 min live demo) | Operate the currently working system (`現在動いているシステムを、実際に操作して見せてください。`). Explain `「何を入力・操作すると、何が起きるのか」` (what happens when you input/operate X). Do not show every feature; focus on major features that show the system's character (`システムの特徴が分かる主要機能を中心に見せてください。`). |
| 7 | `7．現在の問題・課題` | 1 | Explain current development difficulties/problems. Examples listed: `技術的にまだ実現できていない`, `エラーが発生している`, `DB設計を変更する必要がある`, `予定より進捗が遅れている`, `外部APIとの連携に問題がある`. Fill in `現在の課題：「　」`. |
| 8 | `8．今後の予定` | 1 | Explain what to prioritize after the interim presentation toward completion (`中間発表後、完成に向けて何を優先して進めるか説明してください。`) and state `次に行うこと` (what to do next). |

## 3. Mapping Table: Required Sections vs. Current Assets

Current deck builder: `pptx/build/rebuild-deck.js` -> `pptx/New folder/SnapAndTrack-midterm-v2.pptx` (English-only body, 12 slides).  
Earlier Japanese/bilingual copy: `pptx/New folder/slide-copy.md` and `pptx/New folder/slides.txt`.

| Required Section | What We Have: Text | What We Have: Screenshots | Gaps Visible |
|---|---|---|---|
| **Cover** *(not in PDF body, recommended)* | `rebuild-deck.js` has `卒業制作２ / 中間発表`, `Snap & Track`, tagline. | None needed (geometric shapes). | Missing student name (`ＭＩＮ ＨＴＵＴ ＫＨＡＵＮＧ`), student ID (`K025C2068`), and date. |
| **1．制作テーマ・システム名** | Japanese copy in `slide-copy.md` (`私たちは、個人のお金を記録・確認する「Snap & Track」を制作しています。`). **Missing** as a dedicated slide in `rebuild-deck.js` (merged into Cover). | `documents/_extract/pages/style/login_1280x900.png`, `register_1280x900.png`. | `rebuild-deck.js` has no explicit Japanese `1．制作テーマ・システム名` slide or `私たちのグループは…` statement. |
| **2．システムの目的** | Japanese copy in `slide-copy.md`; English summary in `rebuild-deck.js` (`01 / PURPOSE`). | `documents/_extract/pages/demo/demo_chat_desktop.png`. | `rebuild-deck.js` is English-only and merges Purpose + Main Users onto one slide (`01 / PURPOSE`). Does not follow the Japanese `「誰の、どのような課題を解決するのか」` framing. |
| **3．主な利用者** | Japanese copy in `slide-copy.md`; English card in `rebuild-deck.js` (`01 / PURPOSE`). | `documents/_extract/pages/demo/demo_chat_desktop.png` (user chat). | Merged onto `01 / PURPOSE` in `rebuild-deck.js`; English-only; no Japanese `「　」です` or role note. |
| **4．主な機能** | Japanese copy in `slide-copy.md`; English 4-row list + `MOST IMPORTANT` in `rebuild-deck.js` (`02 / MAIN FUNCTIONS`). | `demo_chat_desktop.png`, `demo_receipts_desktop.png`, `demo_commitments_desktop.png`, `D1_cards_desk.png`, `D2_chart_desk.png`. | `rebuild-deck.js` is English-only; `slide-copy.md` predates the Categories & Chart screens (`D1_cards_desk.png`, `D2_chart_desk.png`). |
| **5．現在の進捗** | Japanese copy in `slide-copy.md`; English 3-column (`WORKING` / `IN DEVELOPMENT` / `NOT STARTED`) in `rebuild-deck.js` (`03 / PROGRESS`). | `demo_receipts_desktop.png`, `demo_commitments_desktop.png`, `D1_cards_desk.png`. | `rebuild-deck.js` is English-only; `slide-copy.md` is stale (still says monthly summary / categories are unstarted, whereas category cards + yearly chart now exist in `D1`/`D2`). |
| **6．デモ** | Japanese copy in `slide-copy.md` (chat entry only); `rebuild-deck.js` has 7 `04 / PRODUCT SCREEN 01–07` slides in English. | 7 desktop screenshots in `documents/_extract/pages/demo/`, `category-views/`, and `style/` (plus phone shots in `docs/reports/demo/`). | `rebuild-deck.js` shows static screen gallery slides rather than an explicit `「何を入力・操作すると、何が起きるのか」` input->output demo guide for the ~2 min live demo. |
| **7．現在の問題・課題** | Japanese copy in `slide-copy.md`; English card (`KNOWN LIMITS`) in `rebuild-deck.js` (`05 / CURRENT ISSUES`). | `demo_receipts_desktop.png` (photo gallery without manual edit). | `rebuild-deck.js` is English-only and merges Issues + Future Plans onto one slide (`05 / CURRENT ISSUES`). |
| **8．今後の予定** | Japanese copy in `slide-copy.md`; English `NEXT` card in `rebuild-deck.js` (`05 / CURRENT ISSUES`). | None specific (uses `07-schedule-dark.png` in old copy). | Merged onto `05 / CURRENT ISSUES` in `rebuild-deck.js`; English-only; no Japanese `次に行うこと` priority list. |

## 4. Cover Requirements

- **PDF body:** The format PDF does **not** define a cover slide or list required cover fields. Page 1 begins directly with the header `卒業制作2　中間発表フォーマット` and `1．制作テーマ・システム名`.
- **From PDF filename & course context:** The source file is named `ＭＩＮ ＨＴＵＴ ＫＨＡＵＮＧ K025C2068 - 卒業制作2　中間発表フォーマット.pdf`.
- **Recommended cover fields** (to satisfy standard school submission expectations alongside the format):
  - **Title:** `Snap & Track`
  - **Course / Event:** `卒業制作2　中間発表`
  - **Student Name:** `ＭＩＮ ＨＴＵＴ ＫＨＡＵＮＧ` (Min Htut Khaung)
  - **Student Number:** `K025C2068`
  - **Date:** Presentation date (not specified in PDF)

## 5. Forbidden Items & Deduction / Evaluation Criteria

The PDF states **no numeric grading rubric or explicit point deductions**, and **no explicitly forbidden content**, except the following mandatory cautions (`発表するときの注意`, pages 3–4) and faculty check points (`中間発表で確認するポイント`, page 4):

### Cautions (`発表するときの注意`)
- **Do not hide incomplete parts:** `完成していなくても問題ありません。` / `未完成の部分を隠す必要はありません。`
- **Be accurate about current status:** `「どこまでできているか」を正確に説明してください。`
- **Explain failures honestly if the demo breaks:** `デモがうまく動かなかった場合も、どこまで動いていて何が問題なのか説明してください。`
- **Do not prioritize slide polish over substance:** `発表資料をきれいに作ることより、実際のシステムと開発状況を説明することを優先してください。`
- **Team readiness:** `チーム全員が、自分たちのシステムについて説明できるようにしてください。`

### Faculty Check Points (`中間発表で確認するポイント`)
1. `システムの目的が明確か` — Is the system's purpose clear?
2. `実際に開発が進んでいるか` — Is development actually progressing?
3. `主要機能が動いているか` — Are the main functions working?
4. `現在の問題を把握しているか` — Are current problems understood?
5. `今後の計画が考えられているか` — Is a future plan thought out?
6. `チーム全員がシステムの内容を理解しているか` — Does the whole team understand the system?
