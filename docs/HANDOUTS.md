# Handouts

Plan for the PDF tutorial handouts (F306 to F320 in `TASKS.md`).

- Levels: 1 Beginner, 2 Everyday, 3 Power, 4 Expert. A level builds on the one before.
- Niches: copier and printer rental, security companies, churches; each has levels 1 to 3.
- Every handout is dense and complete: glossary, numbered steps with screenshots, demo data tables, worked examples, tips, check-yourself boxes, checklist.
- Theme: Midnight (dark slate `#0f172a`, `#334155`, sky blue `#0ea5e9`). Tokens live in one file so a theme can be added later.
- Demo companies: Nile Shield Security (guards), a copier dealer, a church community. Demo numbers only.
- Built from HTML with Playwright to PDF; screenshots come from the live app by script; English and Arabic (right to left).
- Samples reviewed by Bishoy on 2026-12-07 (copier Level 1, security Level 2 in four themes).

## Rules (Bishoy, 2026-12-07, after the Level 1 drafts)

- Every screenshot shows the **English UI**, in the English and the Arabic handouts. Only the text around the figures is Arabic.
- **Quality over page count.** Page counts are not a target: a 142-page draft with many near-empty pages was rejected. Every page is well filled (real explanation, worked example with demo data, larger screenshots with numbered marks, mistakes, check-yourself). Pages flow on; a chapter does not end with a mostly blank page.
- Levels 1 to 4 of the general handout stay the biggest and most complete; niche handouts (copiers and printers, security, churches, levels 1 to 3) cover their niche with a complete walkthrough of every screen and task.
- Every handout is delivered as **both PDF and Markdown**, in English and Arabic (`build_handouts.js` writes both; Markdown links to `figures/<id>.en.png` next to it).
- Arabic handouts keep the app's technical words in English (Booking, Unit, Rate card, Hold, Invoice and so on), as the screens show them. `docs/handouts/lib/tech.js` does this when building; add new terms there.
