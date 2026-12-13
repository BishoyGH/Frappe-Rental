---
title: "الـ API وأداة الموقع"
sidebar:
  order: 11
---

كل ما يفعله التطبيق متاح عبر HTTP تحت `frappe_rental.api.*`، بمفاتيح API الخاصة بـ ERPNext. أنشئ مفتاحًا من **Setup > API access**.

```
curl -X POST https://<site>/api/method/frappe_rental.api.availability.search \
  -H "Authorization: token <api_key>:<api_secret>" \
  -H "Content-Type: application/json" \
  -d '{"from_datetime": "2026-12-14 09:00:00", "to_datetime": "2026-12-16 09:00:00"}'
```

- الدوال تتحقق من صلاحيات المستخدم صاحب المفتاح، وتتحقق من كل مدخل.
- دوال الإنشاء تقبل `idempotency_key`؛ تكرار الطلب يعيد النتيجة الأولى.
- **Setup > Webhooks** ترسل الأحداث (تأكيد حجز، إتمام تسليم، إنشاء فاتورة) إلى رابطك.
- **Setup > Booking widget** يعطيك مقتطفًا لموقعك، ويسرد المواقع المسموح لها بعرضه.

القائمة الكاملة للدوال في [ملف OpenAPI](https://github.com/BishoyGH/Frappe-Rental/blob/main/docs/openapi.json).
