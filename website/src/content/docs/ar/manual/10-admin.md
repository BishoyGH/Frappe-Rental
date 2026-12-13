---
title: "الإعدادات والأدوار والإدارة"
sidebar:
  order: 10
---

## Settings (أسفل القائمة الجانبية)

صفحة **Settings** من ثلاثة أجزاء: **Notifications** (أي حدث ينبّه أي Role، داخل التطبيق أو بالبريد أو كلاهما؛ **Add rule** و **Remove** و **Save**)، و **Alert escalation** (تصعيد التنبيهات غير المقروءة بعد N ساعة، 0 = إيقاف)، و **Branding** (اسم العلامة ولون التمييز والشعار). الإعدادات المحاسبية (الشركة والقائمة السعرية الافتراضية، انتهاء الـ Hold، فترة السماح ونسبة غرامة التأخير، حسابات التأجير الخمسة) في **Rental Settings** في Desk الخاص بـ ERPNext.

## الأدوار

| Role | المستخدم المعتاد | ما يفعله |
|---|---|---|
| Rental Admin | المالك، تقنية المعلومات | كل شيء، مع الإعدادات والأدوار والقوالب والاستيراد |
| Rental Manager | مدير العمليات | Items و Units و Rate cards والعقود ولوحات المتابعة والموافقات؛ ينقل Draft و Hold على Calendar |
| Rental Agent | الاستقبال | Availability والحجوزات والتسليم والاستلام والـ Deposits والإلغاءات |
| Rental Accountant | الحسابات | يراجع الفواتير و Credit Notes؛ الفواتير المرحّلة لا تُعدَّل أبدًا |
| Rental Provider | مصوّر، فني، مرشد | يرى جدوله، ويسجل وقته، وينهي الزيارات |
| Rental Customer | العميل | البوابة: يحجز ويدفع ويوقّع العقود ويطلب زيارات |

## إعداد الشركة

- **Setup > Item types** و **Setup > Industries**: قواعد كل نوع تأجير، و158 نشاطًا جاهزًا. ثبّتها من الـ staff app، أو من Desk (قائمة Rental Type، *Industry Presets*)، أو بالأمر `bench --site <site> rental-install-industries`.
- **Setup > Import data**: استيراد Items و Units وعملاء من CSV، مع تجربة جافة أولًا.
- **Setup > Email templates**: صياغة رسائل العملاء.
- **Setup > Booking widget**: الصق مقتطفًا في موقعك لعرض نموذج حجز.
- **Setup > Webhooks** و **API access**: اربط أنظمة أخرى؛ راجع [الـ API](/Frappe-Rental/ar/manual/11-api/).
- **Setup > Notification log** و **Archive** و **System status**: ما أُرسل، والسجلات القديمة، وفحوص الصحة.

تأكد أن الـ scheduler يعمل: `bench --site <site> enable-scheduler`. هو الذي ينهي الـ Holds، ويرصد التأخر في الاستلام، وينشئ الفواتير المستحقة، ويرسل التذكيرات.

## الحسابات

كل شيء يُرحَّل عبر مستندات ERPNext القياسية؛ لا يوجد دفتر تأجير منفصل.

- تأكيد الحجز ينشئ **Sales Order**. الفواتير تتبع خطة الفوترة وتصبح **Sales Invoices**. التغييرات لا تعدّل فاتورة مرحّلة؛ التقصير أو الإلغاء يصدر **Credit Note**.
- **Deposits** تتحرك بقيد يومية: تحصيل (من البنك إلى *Customer Deposits (Rental)*)، أو خصم على فاتورة، أو ردّ، أو مصادرة إلى *Deposit Forfeiture Income*.
- الرسوم الإضافية (غرامات التأخير، الأضرار، التوصيل، الاستخدام الزائد، ساعات الـ Timesheet) تنتظر كأحداث فوترة وتنضم للفاتورة التالية.
- لكل موقع Cost Center، وتحمل الفواتير بُعد *Rental Item Type*، فتأتي الأرباح لكل فرع ولكل نوع من التقارير القياسية.
- **Billing and cash > Deferred revenue** تعرض الدخل المعترف به على مدى تواريخ الخدمة للفترات المفوترة مقدمًا.

## الترقية

خذ نسخة احتياطية، حدّث التطبيق، ثم شغّل `bench migrate`. يدعم Frappe Rental الإصدارين v15 و v16 بنفس الكود؛ راجع [Frappe v15 and v16](https://github.com/BishoyGH/Frappe-Rental/blob/main/website/src/content/docs/reference/compatibility.md).
