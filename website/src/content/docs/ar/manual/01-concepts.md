---
title: "الأفكار الأساسية"
sidebar:
  order: 1
---

اقرأ هذه الصفحة مرة واحدة. كل الصفحات التالية تستخدم هذه المصطلحات.

## ماذا يفعل Frappe Rental

يتيح لك Frappe Rental **تأجير أي شيء له فترة زمنية**: كاميرا ليومين، شقة لسنة، مصوّر لبضع ساعات، أو ماكينة تصوير بعقد شهري. يعمل فوق ERPNext، فيتحول كل Booking إلى Sales Order، وكل فاتورة إلى Sales Invoice.

## ما الذي تؤجّره

| المصطلح | المعنى ببساطة | مثال |
|---|---|---|
| **Item type** | قواعد نوع معين من التأجير: وحدة الفوترة، الفواصل الزمنية، التأمين، سياسة الإلغاء. | Camera: بالـ Day، يتطلب Deposit |
| **Item** | ما يراه العميل ويحجزه. | Canon R6 camera kit |
| **Unit** | قطعة حقيقية واحدة تملكها، أو مزوّد خدمة واحد. | CAM-01 و CAM-02 و CAM-03 |
| **Rate card** | قائمة الأسعار: سعر الساعة واليوم والأسبوع والشهر، مع المواسم والخصومات. | 600 جنيه لليوم |

الـ **Item** الواحد له عدة **Units**. العميل يحجز الـ Item والنظام يختار Unit متاحة. لا أحد يكتب السعر: الـ Rate card تحسبه.

## الناس والتعهدات

| المصطلح | المعنى ببساطة |
|---|---|
| **Customer** | عميل ERPNext. سجل واحد يخدم التأجير والفواتير وكشوف الحساب. |
| **Booking** | حجز Unit أو أكثر لفترة زمنية. يمر بالحالات *Draft, Hold, Confirmed, Checked out, Returned, Closed* (أو *Cancelled*). |
| **Contract** | اتفاق أطول يشمل عدة حجوزات، وخطة فوترة، وحصص استخدام، وتجديدات. |

## كيف يسير التأجير

1. **تحقق** مما هو متاح في هذه التواريخ (Availability أو Calendar).
2. **احجز**: احفظ مسودة، أو احجز الـ Unit مؤقتًا (Hold).
3. **أكّد** الحجز (Confirm). تصبح الـ Unit محجوزة وينشأ Sales Order.
4. **سلّم** الـ Unit، ثم **استلمها** وافحصها.
5. **أصدر الفاتورة** وحصّل الدفع. يُحتجز الـ Deposit ثم يُفرج عنه.

## أين توجد الأشياء

للتطبيق شاشته الخاصة على **/rental** (الـ *staff app*) للعمل اليومي، وتبقى واجهة **Desk** المعتادة في ERPNext للحسابات والسجلات الكاملة. القائمة الجانبية في الـ staff app مقسمة إلى مجموعات:

| المجموعة | ما بداخلها |
|---|---|
| (أعلى) | Dashboard, Getting started |
| Rentals | Today board, Bookings, Calendar, Availability, Quotes, Handovers, Overbooked, Blocks, Mobile today, My jobs |
| Contracts | Contracts, Bulk contracts, Amendment approvals, Clause library, Contract profit, Review queue, Unit expiry, Document verification |
| Billing and cash | Billing calendar, Cash drawer, Write off, Deferred revenue, Overdue risk, Provider payouts, Gift cards, Approvals, Accounting export |
| Catalog | Items, Units, Customers, Reviews, Customer issues, Spare parts, Machines, Meters |
| Pricing | Rate cards, Rate rules, Pricing rules, Demand pricing, Seasons, Bulk price, Price changes, Price simulator, Price vs demand |
| Staff and services | Time entry, Time requests, Guarding, Cleaning, Staff load, Housekeeping |
| Reports | Business reports, Report builder, Margin per unit, Scheduled reports, Activity feed, Audit trail |
| Setup | Item types, Template gallery, Industries, Booking widget, Email templates, Import data, Webhooks, API access, Notification log, Archive, System status |
| (أسفل) | Help, Settings |

اضغط على عنوان المجموعة لفتحها أو إغلاقها. المجموعة التي تحوي الصفحة الحالية تبقى مفتوحة دائمًا.

![القائمة الجانبية وكل مجموعاتها مفتوحة.](/Frappe-Rental/figures/side-top.en.png)

## الشركة المثال

كل الدروس تستخدم **Nile Rentals**، شركة صغيرة في القاهرة. الأسماء والأسعار من الخيال، فيمكنك تكرار كل خطوة على موقع تجريبي.

| Item | Units | السعر |
|---|---|---|
| Canon R6 camera kit | CAM-01, CAM-02, CAM-03 | 600 لليوم |
| Epson projector | PRJ-01, PRJ-02 | 250 لليوم |

العملاء: Sara Mahmoud (مصورة أفراح)، Nile Studios (استوديو أفلام)، Omar Khaled (منظم فعاليات)، Mona Adel (معلمة).

> اللقطات مأخوذة من موقع تجريبي عملته USD. موقعك يعرض عملتك.
