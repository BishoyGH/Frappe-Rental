# Accessibility audit: screen reader and keyboard (F195, F197)

Audited 2026-12-06 on the staff app, the public booking flow and the customer portal. Method: a static lint of every Vue template (`scripts/a11y_lint.py`, runs in CI), a browser spec (`e2e/quality-a11y.spec.js`) that checks names, landmarks and headings on twelve staff screens and the public booking page, and a keyboard-only booking run. A real screen reader pass (NVDA, VoiceOver) is still advised before a public launch; this audit cannot replace it.

## What was found and fixed

| Area | Finding | Fix |
| --- | --- | --- |
| Landmarks | Sidebar was an unnamed `aside`; no way to jump past it | Sidebar is a named navigation ("Main menu"); a "Skip to content" link is the first Tab stop; `main` has an id |
| Page changes | After a menu click, focus stayed in the menu and the new page was silent | Focus moves to `main` after each navigation; the page title (document title and h1) names the screen |
| Icon buttons | Sort order, previous and next week, remove-row buttons had only a tooltip, which a screen reader does not read | Hidden text label inside the button (`sr-only`), icon hidden from assistive tech |
| Form controls | 35 selects, date and number fields had no label (placeholders do not count for selects) | `aria-label` on each; file inputs and snippet boxes named |
| Clickable rows | Booking, contract and setup list rows, and calendar bars, only worked with a mouse | Rows and bars take focus (Tab) and open with Enter |
| Command palette | Results were list items with no role | Listbox with options and the selected option marked |
| Tour backdrop | Click-only element | Marked presentational; the Skip button remains the keyboard path |

## Keyboard-only booking (F197)

`e2e/quality-a11y.spec.js` books an item with Tab, Shift+Tab, Space, Enter and typing only: dates (typed into the date-time field, the year segment needs an arrow key), extras (Space on the checkbox), details, price check and confirm. It fails if Tab never reaches a control within 60 presses (a keyboard trap or a missing control). Result: the flow completes, no trap. Notes for users: the date-time field moves between its segments with Tab; typing month, day and year in your own language's order works.

## What the lint checks (`python scripts/a11y_lint.py`)

Images without alt; icon-only buttons (`<button>` and frappe-ui `<Button>`) with no text, label or aria-label; click handlers on non-interactive elements without role and tabindex; inputs, selects, textareas and `FormControl` with no label, aria-label or placeholder; links without a target; positive tabindex; autofocus. Known and accepted (`scripts/a11y_baseline.txt`): the scan box on Handovers and the inline cell editor in setup lists take focus on purpose, because the user just asked to type there. New findings fail CI; remove a baseline line when you fix it.

## Not covered yet

- Colour contrast is checked only by eye and by the high-contrast theme (F196); no automated contrast check.
- Charts (dashboard, reports) have no text alternative or data table yet.
- Drag and drop on the calendar has no keyboard way to move a booking; use the booking's own dates instead. Opening a booking from a calendar bar works with Enter.
- Live announcements for toasts exist for Undo (`aria-live`); other success and error messages are inline text without a live region.
- A visible label for the filter fields that use a placeholder as their only text.
