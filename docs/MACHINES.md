# Printers, copiers and invoicing choices (F297 to F305)

How to set up a copier lease, step by step, and how each choice changes the invoices.

## 1. Brands, models and parts (Machines page)
- **Brands and models**: loaded once on install (Kyocera, Xerox, Canon, HP, Ricoh, Sharp, Konica Minolta, Brother, Epson, Toshiba, Lexmark, Samsung, OKI, Pantum and more). Add your own brand or model there. Picking a model on a machine fills its print type.
- **Spare parts**: toners by colour, drum, fuser, rollers, transfer belt, waste box, maintenance kit. Map each to the ERPNext stock Item you really keep, or press Make Item. Mapped parts are used on visits and tasks (`machines.parts_for_unit` lists the ones that fit a machine's print type, brand and model).
- **Invoice line text**: see section 4.

## 2. The machine
A Rental Unit has `print_type` (Mono or Colour), `brand` and `model_name`, and one meter of kind Pages (F269). A contract can hold both kinds.

## 3. The contract
- Each allocation row has its own **rent** (`rate_override`), **allowance** (`included_allowance`) and **over-use rate** (`overage_rate`). Blank means the contract's own value. A colour machine can have 500 free pages at 0.50 a page, a mono machine 2,000 at 0.10, on one contract.
- When any row has its own allowance or rate, over-use is priced per machine (tiers apply to rows without their own rate, the minimum charge applies per machine) and one over-use charge is queued for each machine. The charge carries the machine, so invoice lines name it.
- **Invoice layout** (contract field):
  - Standard: as before.
  - Per machine: one rent invoice and one over-use invoice for each machine (60 machines, 60 + 60). A booking with several machines is split by line.
  - Rent and over copies separate: one rent invoice for the whole contract, one over-use invoice, a row per machine.
  - Combined: one invoice with the rent rows and the over-use rows. If no rent is left to bill, over-use goes out on its own.
- **Timing**: rent is in advance or in arrears (billing plan `timing`); over-use is billed only after its period ends (the charge is dated the last day of the period).
- Over-use is never on the Sales Order. The order carries the rent lines; over-use lives on the invoice.
- Pooled allowances (scope Pooled, no per-machine terms) give one contract-level charge; a Per machine layout then has no machine to split it by.

## 4. Items and text
- **Items**: `rent_item` and `overage_item` on the contract, else on the Rental Type, else the Item of the rental item (rent) or the event type (over-use).
- **Text**: a template with placeholders in curly braces, looked up on the contract, then the Rental Type, then Rental Settings. Empty keeps the built-in text.
  - Rent line: `{unit} {item} {brand} {model} {serial} {print_type} {contract} {customer} {site} {booking} {qty} {period_from} {period_to} {period} {amount}`
  - Over-use line: the same without booking and quantity, plus `{start_reading} {end_reading} {used} {allowance} {extra} {rate} {meter_unit}`
  - An unknown name is kept as typed so the mistake is visible; the Machines page warns while you type.

## 5. Renewal
The Renewal tab on the contract shows the next term and, for each machine, the current and proposed rent, allowance and over-use rate. Rent follows the indexation percent; allowance and rates stay unless edited. `contract.renew_now` accepts `prices` ({allocation row: {field: value}, "contract": {...}}). The new contract gets a comment naming what was set.

## Limits
- Per machine rent invoices follow the bookings of the contract; the over-use machine split needs per-unit scope or per-machine terms.
- A customer-wide invoice batch (F049) still holds rows until its batch day; the layout applies when they go out.
