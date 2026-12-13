---
title: "Project status"
---


Last updated 2026-12-07. The per-batch history that used to live here is in git history and `CHANGELOG.md`; the backlog is `website/src/content/docs/reference/tasks.md`.

## Where the project is
- All planned features are built and merged to `main`: tasks T00 to T60 and features F001 to F338 (booking and availability engine, pricing, billing and invoicing, deposits, contracts, portal, staff app, timesheets, meters, security guarding, cleaning, printers and copiers, report packs, 158 industry presets plus about 536 Egypt and community presets).
- Features that needed an outside provider or key were dropped by decision and are not part of the product.
- Open work: the audit batch A005 to A027 (safety, extend native ERPNext, module split, Desk fit, code structure) and the optional T54b (Postgres). Phase 0 (A001 to A004, docs cleanup) is done.
- PDF handouts were dropped; the video walkthrough scripts in `docs/guide/walkthroughs/` stay.

## Where to read about a subsystem
| Subject | File |
|---|---|
| Decisions and why | `website/src/content/docs/reference/decisions.md` |
| Invoicing and billing schedule | `website/src/content/docs/reference/invoicing.md` |
| Contracts | `website/src/content/docs/reference/contracts.md` |
| v15 and v16 rules | `website/src/content/docs/reference/compatibility.md` |
| Printers, copiers, machines | `website/src/content/docs/reference/machines.md` |
| Metering, guarding, cleaning, report packs | `website/src/content/docs/reference/niche_packs.md` |
| Security and the release pen-test checklist | `website/src/content/docs/reference/security.md` |
| Dev setup, releasing, working loop, gotchas | `website/src/content/docs/reference/dev.md` |
| Events | `website/src/content/docs/reference/events.md` |
| Arabic and i18n | `docs/I18N.md` |
| Data model and API reference | `website/src/content/docs/reference/plan.md` |
| Industry presets | `website/src/content/docs/reference/presets.md` |

## Things to know
- Run tests locally first: `scripts/cloud-bench.sh test 16|15 --module ...`, then `lint`. CI on v15 and v16 is the authority.
- Docs-only and markdown-only changes do not trigger CI.
- The Rental module is one module today; the audit plan splits it (A019).
- Deferred small items: payroll hours in the guarding billing report, a report-pack chooser in Settings.
