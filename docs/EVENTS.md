# Rental events (T31)

Business events are recorded as **Rental Event Log** rows. The unique `event_key` makes each event fire once.

| Event | Fired when | Reference |
|---|---|---|
| `booking_held` | a draft is held (once per hold) | Rental Booking |
| `booking_confirmed` | a booking is submitted | Rental Booking |
| `booking_cancelled` | a hold is released or a confirmed booking cancelled | Rental Booking |
| `hold_expiring` | a hold expires within 15 minutes (scheduler, every 5 min) | Rental Booking |
| `invoice_created` | the booking's Sales Invoice is submitted | Sales Invoice |
| `deposit_requested`, `deposit_received` | deposits (T25) | Rental Deposit |
| `handover_done`, `returned` | handover and return (T27) | Rental Handover |
| `overdue` | hourly overdue check (T27) | Rental Booking |
| `waitlist_available` | units freed by a cancel or an expired hold (T52) | Rental Waitlist Entry |
| `contract_signature_requested`, `contract_signature_reminder`, `contract_signed` | e-signature (T41); the reminder fires every 3 days while unsigned | Rental Contract |
| `damage_reported` | a damage report is created (T38) | Rental Damage Report |
| `sla_breached` | a service visit misses its response or resolution deadline, once per visit (T38) | Rental Contract |
| `housekeeping_overdue` | a turnaround task passes its due time and the unit is blocked (T38) | Rental Housekeeping Task |
| `unit_document_expiring` | a unit's warranty, service contract, insurance or registration date is within 30 days or past, once per date (F223, F229) | Rental Unit |
| `pre_arrival` | daily: the day before a confirmed booking starts (F116) | Rental Booking |
| `review_requested` | daily: one day after a booking is returned (F115) | Rental Booking |
| `contract_notice`, `contract_renewed`, `contract_ended` | renewal job (T44): notice period starts, auto-renewal, end without renewal | Rental Contract |
| `contract_milestone` | daily job (F235): a contract milestone is due within its reminder window | Rental Contract |
| `approval_requested`, `approval_decided` | a refund, discount or write-off approval is asked for or decided (F175) | Rental Approval Request |
| `time_request_made`, `time_request_decided` | a customer asks for early check-in or late check-out; staff decide (F005) | Rental Time Request |
| `renewal_requested`, `renewal_decided` | a customer asks to renew a contract from the portal; staff decide (F331) | Rental Renewal Request |
| `booking_message_received` | a customer writes on a booking thread (F080) | Rental Booking Message |

## Outgoing webhooks (F146, F147)

Add endpoints in the staff app under Webhooks (or Desk > Rental Webhook). Each event above creates one **Rental Webhook Delivery** per endpoint whose event list matches (an empty list means all). The body is `{"id", "event", "created", "data"}`; `data` is the event payload. Headers: `X-Rental-Event`, `X-Rental-Delivery` (stable across retries: deduplicate on it), `X-Rental-Timestamp` and `X-Rental-Signature` = `sha256=` + HMAC-SHA256 of `<timestamp>.<raw body>` with the endpoint secret. Reject timestamps older than five minutes. A non-2xx answer marks the delivery Failed; staff can retry it, and the hourly job retries up to five times.

## Staff alerts

Seven events alert staff in the app: `unit_document_expiring`, `damage_reported`, `sla_breached`, `housekeeping_overdue`, `overdue`, `contract_signed` and `contract_notice`. Each creates a Notification Log entry (the bell in the desk and the My alerts list under Settings in the staff app) for every enabled system user with a chosen role. Out of the box managers get them all, agents get overdue returns and housekeeping, and admins get damage and SLA breaches. Email is off by default.

Change who is alerted in Settings > Notifications (staff app) or in Rental Settings > Alert rules (event, role, in-app, email). Saving rules needs write access to Rental Settings. An empty table means the defaults. An alert that fails to send is logged and never blocks the action that raised the event.

## Hooking in

You have three options:

- **Python:** add `rental_event_handlers = ["my_app.module.handler"]` to your app's `hooks.py`. Each handler is called as `handler(event, log)`.
- **Notifications:** six email templates ship **disabled**: confirmed, hold expiring, overdue, invoice, deposit due and waitlist available. Enable them in Notification. Each one is a Notification on Rental Event Log, with event `New` and condition `doc.event == "<event>"`. It goes to the customer's email.
- **Webhooks:** create a Frappe Webhook on `Rental Event Log` with doc event `after_insert`. The request body can use `doc.payload`, which is the JSON below.

## Payload

The payload is stable and new keys are only ever added.

```json
{
  "event": "booking_confirmed",
  "doctype": "Rental Booking",
  "name": "RB-2026-00012",
  "customer": "Sara Mahmoud",
  "status": "Confirmed",
  "at": "2026-11-26 15:40:00",
  "from_datetime": "2026-12-01 14:00:00",
  "to_datetime": "2026-12-31 12:00:00",
  "rental_type": "Apartment",
  "currency": "EGP",
  "grand_total": 20520.0,
  "deposit_required": 16000.0,
  "hold_expires_on": null,
  "items": [{"rental_item": "RI-00001", "rental_unit": "RU-00004", "qty": 1}]
}
```

For `invoice_created`, the payload carries `grand_total`, `currency`, `due_date` and `rental_booking`.

For `waitlist_available`, the payload carries `rental_item`, `rental_unit`, `from_datetime`, `to_datetime` and `qty` of the waitlist entry.
