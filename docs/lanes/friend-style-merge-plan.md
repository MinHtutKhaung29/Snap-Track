# Lane brief: adopt her exact style and functions, per page

Owner's direction: make our pages feel exactly like the friend team's prototype, combined with our app — her "pill up / pill down" category treatment, her pills, her functions — not just the colours.

Outcome wanted: one written plan document. No code changes.

Use the `writing-plans` skill (C:/Users/minht/.pi/agent/git/github.com/obra/superpowers/skills/writing-plans/SKILL.md) for the shape of the plan: header block, global constraints, review focus, then small tasks with exact files, exact names and a checkable step each. Also use `emil-design-eng` for judgement on press states, hover, focus and motion timing.

Save the plan to `docs/plans/2026-12-03-friend-style-merge-plan.md`.

## Source of truth

Read her prototype straight from GitHub. Do not merge, cherry-pick or copy files into the repo; keep scratch copies only under `.pi/tmp/plan/`.

- PR #11 branch `feat/landing-and-dashboard`: `category.html`, `index.html`, `login.html`, `signup.html`, `style.css`, `script.js`
- PR #10 branch `feat/upload-html-app`: `index.html`, `app.js`, `style.css`

Read contents with, for example:
`gh api "repos/MinHtutKhaung29/Snap-Track/contents/style.css?ref=feat/landing-and-dashboard" --jq '.content' | base64 -d`

Our side to read: `app/shared/templates/base.html`, `tools/make_assets.py`, `app/static/base.css`, `app/static/categories.css`, `app/static/chat.css`, `app/static/receipts.css`, `app/static/commitments.css`, and every template under `app/*/templates/`.

## What the plan must contain

1. Her design system with exact values quoted: colour tokens, radii, the neumorphic raised/pressed pair, shadows, spacing scale, type scale, borders, gradients, motion timings, focus rings.
2. Component inventory with the CSS that builds each: pill buttons, pill tabs, pressed/raised pair, cards, menu tiles, the graph, the modal preview, chat bubbles.
3. Function inventory: every interaction in her `script.js`, marked as already covered by us, missing, or conflicting.
4. Page-by-page mapping: her screen to our route (`/chat`, `/receipts`, `/commitments`, `/categories`, `/login`, `/register`), what we keep, adopt, drop, and why.
5. Conflict list: her standalone HTML versus our Jinja `base.html` that `tools/make_assets.py` generates, class-name collisions with our CSS, dark mode, and 390px behaviour. Name every place a straight copy would break.
6. Ordered tasks in small steps — shared tokens first, then pill components, then one page at a time — each with acceptance a human can see in a screenshot.
7. Risk verdict per borrowed item: safe, needs adaptation, or do not take.

## Rules

Do not edit app code, templates, CSS, tests, `MEMORY.md` or `DECISIONS.md`. No git commands that change anything.

## Answer shape

The plan file above, plus a reply of at most 12 lines naming the three highest-value steps and the one thing you judge too risky to copy.
