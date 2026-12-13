---
title: "التحقق من التوافر وإنشاء حجز"
sidebar:
  order: 3
---

## اعرف ما هو متاح (Rentals > Availability)

استخدمها عندما يسأل العميل: «هل عندكم كاميرا من 14 إلى 16؟».

1. افتح **Availability**.
2. حدد **From** و **To**. اختر **Type** و **Location** لتضييق البحث، و **Qty** لعدد الوحدات.
3. اضغط **Search**. تظهر الوحدات الحرة وسعرها لهذه التواريخ.

![Type و From و To و Location و Qty و Search.](/Frappe-Rental/figures/avail-dates.en.png)

![الوحدات الحرة وسعرها.](/Frappe-Rental/figures/avail-results.en.png)

إذا لم يوجد شيء متاح، غيّر التواريخ أو احذف الـ Location، أو افتح [Calendar](/Frappe-Rental/ar/manual/05-calendar-board/) لترى من يحجز الـ Unit.

## أنشئ حجزًا (Rentals > Bookings)

1. افتح **Bookings** واضغط **Create** (أعلى اليمين). القائمة تعرض كل حجز مع ID والعميل والـ Item والتواريخ والحالة والإجمالي؛ والمرشحات فوقها تبحث بالـ ID أو العميل، والحالة، والنوع، والموقع، والمصدر، والتواريخ.

   ![قائمة Bookings. زر Create في أعلى اليمين.](/Frappe-Rental/figures/book-create-btn.en.png)

2. **Customer**: اكتب بضعة أحرف واختر العميل.

   ![اختر العميل.](/Frappe-Rental/figures/book-new-customer.en.png)

3. **Item type** و **From / To**. حقلا *Location* و *Quote in another currency* اختياريان.

   ![Item type والتواريخ.](/Frappe-Rental/figures/book-new-dates.en.png)

4. تحت **Items** اكتب اسم الـ Item في الخانة الأولى واخترْه. اترك **Unit (optional)** فارغة: النظام يعيّن Unit حرة. الخانتان التاليتان للكمية وتسمية مجموعة اختيارية. **Add item** تضيف صفًا آخر.

   ![اختر الـ Item واترك Unit فارغة.](/Frappe-Rental/figures/book-new-item.en.png)

5. تعرض لوحة **Price** على اليمين السعر والضرائب و**Total** بمجرد إدخال العميل والتواريخ والـ Item. لا أحد يكتب السعر.

   ![حجز مكتمل وسعره على اليمين.](/Frappe-Rental/figures/book-new-filled.en.png)

6. اضغط **Save draft** لحفظه دون حجز الـ Unit، أو **Save and hold** لحجزها بينما يقرر العميل.

### Draft أم Hold؟

| | Draft | Hold |
|---|---|---|
| يحجز الـ Unit | لا | نعم، حتى ينتهي الـ Hold |
| يناسب | ملاحظة ستكملها لاحقًا | عميل ما زال يقرر |

للـ Hold وقت انتهاء على الحجز (**Hold expires**). عند مروره تصبح الـ Unit حرة من جديد.

## العمل على حجز

تعرض صفحة الحجز الحالة بجوار الرقم. الأزرار في الأعلى تتغير حسب الحالة.

![حجز في حالة Hold: Release hold و Confirm.](/Frappe-Rental/figures/bd-hold.en.png)

| الحالة | الأزرار |
|---|---|
| Hold | Print, Book again, Save as template, Split or merge, **Release hold**, **Confirm** |
| Confirmed | Print, Book again, Save as template, **Cancel**, **Create invoice** |

- **Confirm** يحوّل الـ Hold إلى حجز نهائي وينشئ Sales Order في ERPNext.
- **Release hold** يحرر الـ Unit ويوقف الحجز.
- **Cancel** يوقف حجزًا مؤكدًا. يعرض التطبيق ما سيُردّ وما سيُحتجز حسب سياسة الإلغاء قبل أن توافق.
- **Book again** يفتح حجزًا جديدًا بنفس العميل والـ Items لتواريخ جديدة.
- **Save as template** يحفظ قائمة الـ Items لإعادة استخدامها.

### التبويبات

| التبويب | ما يعرضه |
|---|---|
| Overview | العميل والتواريخ والـ Items، واللوحة اليمنى: **Summary** و **Deposit** و **Linked** و **Activity** |
| Items | البنود والـ Units والكميات |
| Billing | الفواتير والمدفوعات |
| Deposit & damage | الـ Deposit المحتجز والأضرار عند الاستلام |
| Payment plan | الأقساط |
| Changes | كل تعديل |
| Payers | من يدفع، عند تقسيم الفاتورة بين أكثر من شخص |
| Parts | قطع الغيار المستخدمة |
| Messages | ملاحظات ورسائل للعميل |
| Files, Documents | المرفقات ومستندات العميل |
| Handover | سجلات التسليم والاستلام |

![تبويبات حجز مؤكد.](/Frappe-Rental/figures/bd-tabs.en.png)

## Quotes

**Rentals > Quotes** يحتوي العروض التي ترسلها قبل وجود حجز. يمكن للعميل قبول العرض عبر رابط عام، فيُنشأ الحجز.

## تأكد بنفسك

- قائمة Bookings تعرض الحجز الجديد بحالة *Draft* أو *Hold*.
- يعرض Calendar شريطًا ملونًا له على الـ Unit.
