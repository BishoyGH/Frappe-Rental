---
title: "API and website widget"
sidebar:
  order: 11
---

Everything the app does is available over HTTP under `frappe_rental.api.*`, using ERPNext API keys. Create a key in **Setup > API access**.

```
curl -X POST https://<site>/api/method/frappe_rental.api.availability.search \
  -H "Authorization: token <api_key>:<api_secret>" \
  -H "Content-Type: application/json" \
  -d '{"from_datetime": "2026-12-14 09:00:00", "to_datetime": "2026-12-16 09:00:00"}'
```

- Methods check permissions for the user behind the key, and validate every input.
- Creating calls accept an `idempotency_key`; repeating the call returns the first result.
- **Setup > Webhooks** posts events (booking confirmed, handover done, invoice created) to your URL.
- **Setup > Booking widget** gives a snippet for your own website, and lists the websites allowed to show it.

The complete list of methods is in the [OpenAPI file](https://github.com/BishoyGH/Frappe-Rental/blob/main/docs/openapi.json).
