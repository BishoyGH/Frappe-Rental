# Industry presets

The engine is generic: a **Rental Type** sets the behaviour (Resource or Service, time unit from
Minute to Year or per Use, identification by None, Asset, Serial, Batch or Pooled, deposit, contract,
hold, check-in, return inspection, housekeeping, metering) and its custom fields carry the attributes.

## Gap audit (what was missing and is now fixed)
- Rental Type time units lacked Minute, Year and Use, although the pricing engine supports them. Added.
- Meter units were limited to Hours, Km, Pages, kWh. Added Miles, Litres, Units, GB, Cycles.
- A handover checklist existed but was never filled in. A type now has a **Handover Checklist**
  (Check-out, Return or Both) that is copied onto each new handover.
- No place for industry wording. A type has `terminology` (JSON: unit, customer, period) plus
  `industry` and `category`. The SPA does not use the wording yet; it is stored for the UI to adopt.

## Catalogue
`frappe_rental/rental/presets/industries.py` holds 16 archetypes, a shared clause library, a field
vocabulary (one type per fieldname) and 158 industries in 15 categories: vehicles, marine and air,
construction, logistics, events, fashion, media and tech, medical, sports and outdoor, spaces,
accommodation, property, home, agriculture and services.

Each install creates the Rental Type, a percent deposit rule, a terms template from the clause
library, custom fields and the checklist. It never changes a type that already exists.

## Use
- Staff app: Setup, Industries (search, filter by category, install selected).
- Desk: Rental Type list, **Industry Presets**.
- Bench: `bench --site <site> rental-install-industries [--category Vehicles] [keys...]`
- API: `frappe_rental.api.setup.industry_catalogue`, `install_industries`.

## Adding an industry
Add one `_i(...)` row, reusing field keys from `FIELDS`. `tests/test_industry_presets.py` checks the
row resolves and that every preset installs.
