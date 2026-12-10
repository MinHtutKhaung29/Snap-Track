# Lane L: author the deck-craft skill

Repo: C:/Users/minht/OneDrive/Desktop/snapandtrack

Owner's instruction: learn how to make a good PowerPoint for academic demos, then turn it into skill file(s) for this agent, so the next deck starts good instead of being repaired later.

Read first: C:/Users/minht/.pi/agent/skills/writing-skills/SKILL.md (the authoring rules, including frontmatter, naming, and how to prove a skill fires).

## Sources you must fold in

- `docs/lanes/research-task-no-code-collect-reliable-p.md` results (in the session artifacts): 16:9 geometry, type sizes 36-44 / 24-28 / 18 floor, 45-90 characters per line, 1 large screenshot beats several small ones, two-level chart typography, 6x6 rule is folklore, assertion-evidence pattern ~19 words per slide.
- `docs/lanes/research-task-no-code-find-out-what-make.md` results: the AI-deck tells — equal rounded card grids, purple-indigo gradients and glow shadows, decorative emoji and sparkle pills, blurred blobs and glassmorphism, centred everything, fake clickable pills and fake avatars — each with its counter-rule.
- The advisor's brief for this project (session artifact, 24 lines): a specific user decision instead of a generic goal, a defensible design choice, progress tagged 動作確認済み / 実装済み・未検証 / 未実装, one end-to-end demo with the expected result stated first, a credible finish line naming the biggest unresolved issue and its next test.

## Deliverable

One skill, `C:/Users/minht/.pi/agent/skills/deck-craft/SKILL.md`, that a future agent can follow to build a deck that does not read as AI slop. Keep it operational, not an essay:

1. When to use it.
2. The hard visual rules with numbers (geometry, type, line length, margins, colour, contrast, chart labelling, screenshot treatment).
3. The banned-pattern list with the counter-rule beside each.
4. The Japanese academic deck shape: section order for a 中間発表, cover fields, how to phrase progress and problems honestly.
5. A build checklist a script can check: no line over N characters, no text outside margins, every claim carries a status word, every screenshot is a real capture, no emoji.
6. A review checklist for the human-facing pass: what to look at on the slide images, and what makes you reject your own slide.
7. Two worked examples: one good slide description and one bad slide rewritten.

If the material genuinely needs a second skill (for example a review-only skill), add `deck-review/SKILL.md` beside it and say why it is separate.

## Verify

- Every skill file starts with valid frontmatter: `name` and a `description` that states when to use it, in one sentence.
- Run the writing-skills verification steps and paste them.
- List the files you created with byte sizes.
- Do not touch app code, the deck, or tests. No git commands.

## Answer shape

Files created with sizes, the frontmatter lines, the checklist items count, and one line on which single rule would have caught the worst defect in the deck we have today.
