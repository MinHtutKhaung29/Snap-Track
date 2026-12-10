# Lane P: author the app-design skill from real sources

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Owner's instruction: stop copying any single reference; learn interface design from published sources and make it a skill this agent follows for every page.

Read: C:/Users/minht/.pi/agent/skills/writing-skills/SKILL.md, and the sibling skill `C:/Users/minht/.pi/agent/skills/deck-craft/SKILL.md` for the shape and tone that already worked.

## Material to fold in

Two research passes, both in the session artifacts, all with URLs:

- Foundations: 8px spacing scale (4/8/12/16/24/32/40/48), type sizes (body 15-16px with 22-24px line height, captions 12-13px, one accent), card versus hairline borders, WCAG contrast, empty-state anatomy.
- Data display: rows beat cards for homogeneous category totals; cards only for heterogeneous summaries; sorted horizontal bars beat pie/donut/3D/stacked; bars always start at zero; linear progress with a target marker beats radial dials; always pair a number with its context.

Keep the links, and name the principle when you keep it. Drop anything you cannot source.

## Deliverable

`C:/Users/minht/.pi/agent/skills/app-design/SKILL.md`, operational, for a server-rendered Jinja app with inline page styles:

1. When to use it.
2. The page frame: content fills the shell, one shared left margin, no floating island, 24px desktop / 16px phone padding, 12px gaps.
3. Spacing and type scales as tables with px values.
4. Component rules: page header, section header, list row, card, pill/tab, form field, button, empty state, amount/number display (tabular, right aligned), chart use.
5. Data display rules: when rows versus cards versus bars, zero baselines, budget display, chart bans.
6. A build checklist a script or a person can check: measured width of content at 1280 and 390, contrast pair, tabular numbers, empty state present, no gradient island, no centred body text.
7. A review checklist: how to reject a page using only a screenshot.
8. Three worked examples: a category list done right, a transaction row done right, an empty state done right — each with the markup idea in plain words.

## Verify

- Valid frontmatter: `name`, and a one-sentence `description` starting with "Use when".
- Every rule carries either a number or a source link.
- List files created with byte sizes.
- Do not touch app code, templates, decks or tests. No git commands.

## Answer shape

File path and size, the frontmatter lines, the number of checklist items, and one line naming which single rule would have caught the floating-island defect we shipped.
