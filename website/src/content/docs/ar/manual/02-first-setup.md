---
title: "اليوم الأول: التثبيت والإعداد"
sidebar:
  order: 2
---

في نهاية هذه الصفحة سيكون لديك Item بوحداته وسعره وعميل، جاهزين للحجز.

## 1. التثبيت

يحتاج Frappe Rental إلى **ERPNext على نفس الموقع**. يعمل على Frappe و ERPNext بالإصدارين v15 و v16 بنفس الأوامر.

```
bench get-app https://github.com/BishoyGH/Frappe-Rental
bench --site <your-site> install-app frappe_rental
```

افتح `https://<your-site>/rental` وسجّل الدخول بمستخدم ERPNext. يحتاج المستخدم إلى Role خاص بالتأجير: راجع [الإعدادات والأدوار والإدارة](/Frappe-Rental/ar/manual/10-admin/).

## 2. اتبع قائمة Getting started

افتح **Getting started** (أعلى القائمة الجانبية). فيها سبع خطوات، وتُعلَّم كل خطوة عند إنجازها:

1. Create a Rental Type
2. Create a Rate Card
3. Create a Rental Item
4. Add Rental Units
5. Create your first Booking
6. Set up a Staff Alert
7. Create a Contract

![قائمة الإعداد وأزرار البدء السريع.](/Frappe-Rental/figures/getting-started.en.png)

### اختصار: البدء السريع حسب نوع النشاط

أسفل القائمة يوجد **Quick start by business type**. يثبّت أنواع Items جاهزة مع Item تجريبي لكل نوع. اضغط زرًا مثل *Equipment and tools* أو *Photo and video studio*. يمكن الضغط مرتين دون ضرر. للقائمة الكاملة (158 نشاطًا) راجع **Setup > Industries** و **Setup > Template gallery**.

إذا استخدمت البدء السريع فتجاوز الخطوات 3 إلى 6 أدناه، ثم غيّر الأسماء والأسعار التجريبية إلى بياناتك.

## 3. أنشئ الـ Item type (من Setup > Item types)

يحمل الـ Item type القواعد. في Nile Rentals نوع الكاميرا له **Kind** = *Resource* و **Billing unit** = *Day*؛ فعّل *Deposit* و *Handover* إن أردتهما.

![نموذج Item type: قواعد الحجز وما يحتاجه النوع.](/Frappe-Rental/figures/items-new.en.png)

مربعات **Needs** تفعّل خصائص لهذا النوع: *Hold before confirm, Deposit, Contract, Handover, Return inspection*.

## 4. أنشئ الـ Rate card (من Pricing > Rate cards)

اضغط **New**. اكتب **Name** و **Currency**، ثم اضغط **Add rate** وأدخل *Unit* = Day و *Rate* = 600. باقي الأعمدة (*From units, To units, Valid from, Season, Customer group*) للخصومات والمواسم؛ اتركها فارغة الآن.

## 5. أضف الـ Item (من Catalog > Items)

اضغط **New**. في النموذج ستة حقول.

![Name و Item type و Location و Rate card و Capacity و Show on website.](/Frappe-Rental/figures/items-new-fields.en.png)

| الحقل | اكتب |
|---|---|
| Name | Canon R6 camera kit |
| Item type | Camera |
| Location | اختياري: مكان حفظه |
| Rate card | الكارت من الخطوة 4 |
| Capacity (people) | للغرف والقاعات فقط |
| Show on website | فعّله لنشره في الكتالوج العام |

اضغط **Save** (أعلى اليمين).

## 6. أضف الـ Units (من Catalog > Units)

اضغط **New** مرة لكل قطعة حقيقية.

| الحقل | اكتب |
|---|---|
| Name | CAM-01 |
| Item | Canon R6 camera kit |
| Status | اتركه كما هو |
| Barcode, NFC tag, Serial No | اختياري: للعثور على الـ Unit عند التسليم |
| Quantity (pooled) | عند تأجير مجموعة، مثل 200 كرسي، كـ Unit واحدة |

كرّر لـ CAM-02 و CAM-03. للتأكد: قائمة **Units** تعرض ثلاثة صفوف تحت الـ Item.

![قائمة Units.](/Frappe-Rental/figures/units-list.en.png)

## 7. أضف عميلًا (من Catalog > Customers)

ابحث أولًا: مربع البحث في القائمة يجد العملاء الموجودين، فلا تنشئ نسخة مكررة. اضغط **New**، واملأ **Name** و **Type** (Individual أو Company) و **Group** و **Territory**، ثم **Save**. العملاء هم Customers عاديون في ERPNext.

## تأكد بنفسك

- قائمة Items تعرض الـ Item مع الـ Rate card.
- قائمة Units تعرض كل Unit بحالة *Available*.
- قائمة Getting started تُظهر الخطوات 1 إلى 4 منجزة.

التالي: [أنشئ حجزًا](/Frappe-Rental/ar/manual/03-bookings/).
