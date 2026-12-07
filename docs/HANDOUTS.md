# Handouts

Plan for the tutorial handouts (Markdown with screenshots; PDF dropped 2026-12-07) (F306 to F320 in `TASKS.md`).

- Levels: 1 Beginner, 2 Everyday, 3 Power, 4 Expert. A level builds on the one before.
- Niches: copier and printer rental, security companies, churches; each has levels 1 to 3.
- Every handout is dense and complete: glossary, numbered steps with screenshots, demo data tables, worked examples, tips, check-yourself boxes, checklist.
- Demo companies: Nile Shield Security (guards), a copier dealer, a church community. Demo numbers only.
- Built from content files to Markdown by `scripts/build_handouts.js`; screenshots come from the live app by script; English and Arabic (right to left).
- Samples reviewed by Bishoy on 2026-12-07 (copier Level 1, security Level 2 in four themes).

## Rules (Bishoy, 2026-12-07, after the Level 1 drafts)

- Every screenshot shows the **English UI**, in the English and the Arabic handouts. Only the text around the figures is Arabic.
- **Quality over page count.** Page counts are not a target: a 142-page draft with many near-empty pages was rejected. Every page is well filled (real explanation, worked example with demo data, larger screenshots with numbered marks, mistakes, check-yourself). Pages flow on; a chapter does not end with a mostly blank page.
- Levels 1 to 4 of the general handout stay the biggest and most complete; niche handouts (copiers and printers, security, churches, levels 1 to 3) cover their niche with a complete walkthrough of every screen and task.
- Every handout is delivered as **Markdown** (English and Arabic) with its figures. **PDF was dropped** (Bishoy, 2026-12-07); levels 2 to 4 and the niche handouts are on hold until he decides.
- Arabic handouts keep the app's technical words in English (Booking, Unit, Rate card, Hold, Invoice and so on), as the screens show them. `docs/handouts/lib/tech.js` does this when building; add new terms there.
