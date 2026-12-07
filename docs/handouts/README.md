# Handout tooling (F306 to F308)

```
scripts/cloud-bench.sh handouts 16        # clean Nile Rentals site on :8000 (frontend built, own database)
node scripts/handout_shots.js             # figures -> docs/handouts/figures/<id>.<en|ar>.png  (--lang, --only id,id)
node scripts/build_handouts.js            # PDFs -> build/handouts/frappe-rental-<id>-<en|ar>.pdf  (--only level1, --out dir)
scripts/cloud-bench.sh handouts-stop 16
```

- `figures.json`: id, route, caption `[en, ar]`, optional `steps`, `marks`, `clip`, `size`. Routes may use `{booking:Customer}`; dates use `{+14d 10:00}`.
- `content/<id>.js`: one file per handout. Texts are a string or `[english, arabic]`. Block types: p, h, ul, steps, fig, tip, warn, check, note, example, table, checklist, two, gloss.
- `theme/midnight.json`: the only theme; colours, gradients and fonts. Headings use a gradient band (gradient text prints flat in PDF).
- `fonts/`: Inter and Cairo (OFL), so Arabic prints the same everywhere. Needs `pdftotext` (poppler) for the contents page numbers.
- Demo data: `frappe_rental/tests/handout_demo.py` (Nile Rentals). Arabic figures switch the Administrator to Arabic for the run and back.
- Known: the sidebar labels are not translated in the Arabic UI, so Arabic figures show them in English.
