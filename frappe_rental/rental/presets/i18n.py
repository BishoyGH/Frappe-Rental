"""Per-language preset data (F263, F268). Pure data, no Frappe imports.

`LANGUAGES` maps a language code to its tables. A preset installs in a language by taking its words from
these tables: category names, field labels, checklist lines, clause title and body, unit and customer words.
Anything missing falls back to the English text, so a new language can be added one table at a time.
`PRESETS` holds per-preset overrides (name, words, deposit, extra clauses) keyed by the preset key; the 20
entries for Arabic are the Egypt variants of existing presets (F268).
"""

AR_CATEGORIES = {
	"Accommodation": "الإقامة",
	"Agriculture": "الزراعة",
	"Construction": "المقاولات والبناء",
	"Events": "المناسبات والأفراح",
	"Fashion": "الأزياء",
	"Home": "المنزل",
	"Logistics": "النقل والتخزين",
	"Marine and Air": "البحر والجو",
	"Media and Tech": "الإعلام والتقنية",
	"Medical": "الأجهزة الطبية",
	"Property": "العقارات",
	"Services": "الخدمات",
	"Spaces": "القاعات والأماكن",
	"Sports and Outdoor": "الرياضة والرحلات",
	"Vehicles": "السيارات والمركبات",
}

AR_CUSTOMERS = {
	"Customer": "العميل",
	"Client": "العميل",
	"Advertiser": "المعلن",
	"Artist": "الفنان",
	"Band": "الفرقة",
	"Camper": "المخيّم",
	"Collector": "الهاوي",
	"Couple": "العروسان",
	"Driver": "السائق",
	"Farmer": "المزارع",
	"Grower": "المزارع",
	"Guest": "الضيف",
	"Lessee": "المستأجر",
	"Maker": "الصنايعي",
	"Member": "العضو",
	"Mother": "الأم",
	"Organiser": "المنظم",
	"Parent": "ولي الأمر",
	"Patient": "المريض",
	"Player": "اللاعب",
	"Resident": "المقيم",
	"Rider": "الراكب",
	"Seller": "البائع",
	"Student": "الطالب",
	"Stylist": "المصفف",
	"Team": "الفريق",
	"Tenant": "المستأجر",
	"Vendor": "التاجر",
}

AR_UNITS = {
	"Item": "قطعة",
	"Act": "فقرة",
	"Aid": "جهاز مساعد",
	"Escort": "مرافقة",
	"Patrol": "دورية",
	"Apartment": "شقة",
	"Appliance": "جهاز",
	"Artist": "فنان",
	"Artwork": "لوحة",
	"Bay": "مكان",
	"Bed": "سرير",
	"Billboard": "لوحة إعلانات",
	"Board": "لوح",
	"Boat": "مركب",
	"Booth": "كشك",
	"Cabin": "كابينة",
	"Camera": "كاميرا",
	"Camper": "كرفان",
	"Car": "سيارة",
	"Cart": "عربة",
	"Cell": "خانة",
	"Chair": "كرسي",
	"Chef": "شيف",
	"Cleaner": "عامل نظافة",
	"Cleaning crew": "طاقم نظافة",
	"Coach": "مدرب",
	"Compressor": "كمبروسر",
	"Concentrator": "جهاز أكسجين",
	"Console": "جهاز ألعاب",
	"Container": "حاوية",
	"Costume": "بدلة",
	"Court": "ملعب",
	"Crane": "ونش",
	"Desk": "مكتب",
	"Device": "جهاز",
	"Dispenser": "كولدير",
	"Drone": "درون",
	"E-bike": "دراجة كهربائية",
	"E-scooter": "سكوتر كهربائي",
	"Field": "أرض",
	"Forklift": "رافعة شوكية",
	"Garage": "جراج",
	"Generator": "مولد",
	"Gown": "فستان",
	"Guard": "حارس",
	"Hall": "قاعة",
	"Harvester": "حصادة",
	"Headset": "نظارة",
	"Hive": "خلية",
	"Home": "بيت",
	"Horse": "حصان",
	"House": "بيت",
	"Inflatable": "نفخة",
	"Instrument": "آلة",
	"Interpreter": "مترجم",
	"Jet ski": "جيت سكي",
	"Kart": "كارتينج",
	"Kit": "طقم",
	"Kitchen": "مطبخ",
	"Ladder": "سلم",
	"Lane": "حارة",
	"Laptop": "لابتوب",
	"Lens": "عدسة",
	"Light": "إضاءة",
	"Locker": "خزنة",
	"Lot": "لوت",
	"Machine": "ماكينة",
	"Mixer": "خلاطة",
	"Motorcycle": "موتوسيكل",
	"Office": "مكتب",
	"Operator": "مشغّل",
	"Outfit": "طقم ملابس",
	"Package": "باقة",
	"Pallet": "طبلية",
	"Panel": "لوح",
	"Piece": "قطعة",
	"Pitch": "ملعب",
	"Planner": "منظم",
	"Plant": "نبتة",
	"Platform": "منصة",
	"Plot": "قطعة أرض",
	"Pool": "حمام سباحة",
	"Projector": "بروجكتور",
	"Pump": "طلمبة",
	"Room": "غرفة",
	"Scooter": "سكوتر",
	"Set": "طقم",
	"Shop": "محل",
	"Sitter": "جليسة",
	"Space": "مساحة",
	"Stage": "مسرح",
	"Stall": "كشك",
	"Studio": "استوديو",
	"Suit": "بدلة",
	"Suite": "جناح",
	"System": "سيستم",
	"Technician": "فني",
	"Tent": "خيمة",
	"Terminal": "جهاز",
	"Therapist": "أخصائي",
	"Title": "عنوان",
	"Tool": "عدة",
	"Tower": "برج",
	"Toy": "لعبة",
	"Tradesperson": "صنايعي",
	"Trailer": "مقطورة",
	"Trainer": "مدرب",
	"Truck": "عربية نقل",
	"Tutor": "مدرس",
	"Unit": "وحدة",
	"Van": "ميكروباص",
	"Venue": "قاعة",
	"Videographer": "مصور فيديو",
	"Wall": "شاشة",
}

AR_FIELDS = {
	"brand": "الماركة",
	"model": "الموديل",
	"year": "سنة الصنع",
	"color": "اللون",
	"size": "المقاس",
	"material": "الخامة",
	"weight_kg": "الوزن (كجم)",
	"capacity": "السعة",
	"max_load_kg": "أقصى حمولة (كجم)",
	"power_w": "القدرة (وات)",
	"voltage": "الجهد",
	"battery_wh": "البطارية (وات/ساعة)",
	"fuel_type": "نوع الوقود",
	"transmission": "ناقل الحركة",
	"seats": "عدد المقاعد",
	"engine_cc": "المحرك (سي سي)",
	"plate_number": "رقم اللوحة",
	"length_m": "الطول (متر)",
	"height_m": "الارتفاع (متر)",
	"area_sqm": "المساحة (م²)",
	"bedrooms": "عدد الغرف",
	"bathrooms": "عدد الحمامات",
	"floor": "الدور",
	"max_guests": "أقصى عدد ضيوف",
	"furnished": "مفروش",
	"pets_allowed": "يسمح بالحيوانات الأليفة",
	"parking_spaces": "أماكن الانتظار",
	"resolution": "الدقة",
	"lens_mount": "تركيب العدسة",
	"screen_size_in": "حجم الشاشة (بوصة)",
	"storage_gb": "التخزين (جيجا)",
	"operating_system": "نظام التشغيل",
	"certification": "الشهادة",
	"requires_license": "يحتاج رخصة",
	"minimum_age": "أقل سن",
	"operator_included": "شامل المشغّل",
	"speciality": "التخصص",
	"experience_years": "سنوات الخبرة",
	"languages": "اللغات",
	"indoor": "مغطى",
	"surface": "الأرضية",
	"temperature_c": "الحرارة (درجة)",
	"sterile": "معقم",
	"condition_grade": "الحالة",
	"bed_type": "نوع السرير",
}

AR_CHECKS = {
	"Access card or code issued": "تسليم كارت أو كود الدخول",
	"Access code or lock issued": "تسليم كود أو قفل الدخول",
	"Accessories and cables present": "الملحقات والكابلات موجودة",
	"Accessories and wig counted": "عدّ الملحقات والباروكة",
	"Accessories present": "الملحقات موجودة",
	"Battery charge level noted": "تسجيل مستوى شحن البطارية",
	"Blower and anchors included": "المنفاخ والمثبتات مرفقة",
	"Booking details confirmed": "تأكيد بيانات الحجز",
	"Briefing given": "شرح طريقة الاستخدام",
	"Calibration certificate included": "شهادة المعايرة مرفقة",
	"Cleaned and reset": "تم التنظيف والتجهيز",
	"Cleaned and sanitised": "تم التنظيف والتعقيم",
	"Condition of each lot noted": "تسجيل حالة كل لوت",
	"Condition photographed": "تصوير الحالة",
	"Condition photographed room by room": "تصوير حالة كل غرفة",
	"Cosmetic condition photographed": "تصوير الشكل الخارجي",
	"Customer trained on use": "تدريب العميل على الاستخدام",
	"Damaged or missing pieces noted": "تسجيل القطع التالفة أو الناقصة",
	"Delivery and set-up completed": "تم التوصيل والتركيب",
	"Delivery or collection signed": "توقيع التسليم أو الاستلام",
	"Desk left tidy": "المكتب نظيف ومرتب",
	"Driving licence verified": "التأكد من رخصة القيادة",
	"Dry cleaning booked": "حجز الغسيل الجاف",
	"Equipment working": "المعدات تعمل",
	"Exterior and interior photographed": "تصوير السيارة من الخارج والداخل",
	"Filter checked and flow tested": "فحص الفلتر وتجربة التدفق",
	"Fuel and engine hours recorded": "تسجيل الوقود وساعات المحرك",
	"Furniture and fittings counted": "عدّ الأثاث والتجهيزات",
	"Hull and equipment photographed": "تصوير البدن والمعدات",
	"ID checked and guest registered": "مراجعة البطاقة وتسجيل الضيف",
	"Inventory list signed": "توقيع قائمة الجرد",
	"Item matches the booking": "القطعة مطابقة للحجز",
	"Keys and documents handed over": "تسليم المفاتيح والأوراق",
	"Keys handed over": "تسليم المفاتيح",
	"Keys or access codes given": "تسليم المفاتيح أو أكواد الدخول",
	"Memory card formatted": "تفريغ كارت الذاكرة",
	"Meter readings recorded": "تسجيل قراءات العدادات",
	"Minibar and extras recorded": "تسجيل الميني بار والإضافات",
	"Odometer and fuel level recorded": "تسجيل العداد ومستوى البنزين",
	"Operator licence or skipper confirmed": "التأكد من رخصة المشغّل أو الريّس",
	"Prohibited goods declaration signed": "توقيع إقرار الممنوعات",
	"Quantity and batch counted back": "عدّ الكمية والدفعة عند الإرجاع",
	"Quantity and batch counted out": "عدّ الكمية والدفعة عند التسليم",
	"Quantity counted back": "عدّ الكمية عند الإرجاع",
	"Quantity counted out": "عدّ الكمية عند التسليم",
	"Regulator tested": "تجربة منظم الهواء",
	"Room condition photographed": "تصوير حالة الغرفة",
	"Room layout as booked": "ترتيب الغرفة حسب الحجز",
	"Room left clean and tidy": "الغرفة نظيفة ومرتبة",
	"Ropes and harnesses inspected": "فحص الحبال وأحزمة الأمان",
	"Safety equipment counted": "عدّ معدات السلامة",
	"Sanitised before check-out": "تعقيم قبل التسليم",
	"Scope of work confirmed": "تأكيد نطاق العمل",
	"Space inspected and empty": "المكان تم فحصه وهو فاضي",
	"Tank pressure checked": "فحص ضغط الأنبوبة",
	"Tyres, lights and spare checked": "فحص الكاوتش والأنوار والاستبن",
	"Utilities and meters read": "قراءة العدادات والمرافق",
	"Venue left clean, nothing damaged": "القاعة نظيفة ولا يوجد تلف",
	"Walk-through with the client": "معاينة المكان مع العميل",
	"Work signed off": "اعتماد العمل",
	"Working order": "يعمل بحالة جيدة",
}

AR_CLAUSES = {
	"use": (
		"الاستخدام",
		"يلتزم المستأجر باستخدام الشيء المؤجَّر أو المكان بعناية وفي الغرض المخصص له فقط، ولا يجوز له تأجيره من الباطن أو إعارته.",
	),
	"damage": (
		"التلف والفقد",
		"يتحمل المستأجر مسؤولية فقد أو تلف الشيء أثناء وجوده في عهدته بخلاف الاستهلاك العادي، ويجوز خصم تكلفة الإصلاح أو الاستبدال من العربون.",
	),
	"late": (
		"التأخر في الإرجاع",
		"يُحتسب مقابل تأخير عن كل فترة بدأت إذا تم الإرجاع بعد الموعد المتفق عليه ومهلة السماح.",
	),
	"liability": (
		"المسؤولية",
		"لا يتحمل المالك مسؤولية الإصابة أو الخسارة الناتجة عن سوء الاستخدام، ويلتزم المستأجر بتعليمات السلامة.",
	),
	"insurance": (
		"التأمين",
		"يقر المستأجر بوجود تأمين ساري أو يقبل التغطية التأمينية والمبلغ الذي يتحمله بنفسه كما هو مبين في الحجز.",
	),
	"fines": (
		"المخالفات والرسوم",
		"يتحمل المستأجر المخالفات والرسوم والغرامات خلال فترة الإيجار مع مصاريف إدارية.",
	),
	"site": (
		"الموقع والاستخدام الآمن",
		"يتحمل المستأجر مسؤولية الاستخدام الآمن والقانوني في الموقع، والتركيب بواسطة أشخاص مؤهلين، وتسهيل الوصول للموقع وقت الاستلام.",
	),
	"cancel": (
		"الإلغاء",
		"يخضع الإلغاء لسياسة الإلغاء المذكورة في الحجز، ويُحاسب عدم الحضور بالكامل.",
	),
	"noise": (
		"الضوضاء والسلوك",
		"يلتزم المستأجر بالحفاظ على الهدوء والسلوك وفق القواعد المحلية وحد السعة، ويترك المكان كما وجده.",
	),
	"house": (
		"قواعد المكان",
		"يلتزم الضيوف بقواعد المكان ومواعيد الهدوء ويحترمون ممتلكات الآخرين ويبلغون عن أي مشكلة فورًا.",
	),
	"payment": (
		"الدفع",
		"يُفوتر الإيجار مقدمًا عن كل فترة ويستحق في تاريخ الفاتورة، ويُحتفظ بالعربون حتى نهاية المدة.",
	),
	"maintenance": (
		"الصيانة",
		"يبلغ المستأجر عن الأعطال فورًا، ويصلح المالك الأعطال العادية، ويتحمل المستأجر تكلفة التلف الناتج عن سوء الاستخدام.",
	),
	"termination": (
		"إنهاء العقد",
		"يجوز لأي طرف إنهاء الاتفاق بمراعاة مدة الإخطار المذكورة في العقد، وتُسلَّم الأشياء بحالة جيدة.",
	),
	"prohibited": (
		"الممنوعات",
		"يُمنع تخزين أي مواد خطرة أو غير قانونية أو قابلة للتلف أو للاشتعال.",
	),
	"service": (
		"شروط الخدمة",
		"يقدم مقدم الخدمة الخدمة المتفق عليها في الموعد المحجوز، وأي تغيير يحتاج موافقته، وتُحاسب الخامات كإضافات.",
	),
}

from frappe_rental.rental.presets import egypt as _egypt  # noqa: E402

AR_CATEGORIES.update({k: v[0] for k, v in _egypt.CATEGORIES.items()})
AR_UNITS.update(_egypt.UNITS)

LANGUAGES = {
	"ar": {
		"categories": AR_CATEGORIES,
		"customers": AR_CUSTOMERS,
		"units": AR_UNITS,
		"fields": AR_FIELDS,
		"checks": AR_CHECKS,
		"clauses": AR_CLAUSES,
		"deposit_rule": "عربون {0}%",
		"terms_suffix": "شروط {0}",
	}
}

# Egypt variants of existing presets (F268): Arabic name, local words, deposit and extra local clauses.
# extra_clauses are (title, category, body) rows added to the terms after the shared clauses.
PRESETS = {
	"ar": {
		"car_rental": {
			"name": "إيجار سيارات",
			"unit": "سيارة",
			"customer": "العميل",
			"deposit": 25,
			"extra_clauses": [
				(
					"المخالفات المرورية",
					"Liability",
					"يتحمل المستأجر مخالفات المرور والرادار وغرامات الكباري والطرق خلال فترة الإيجار، وتُخصم من العربون مع مصاريف إدارية.",
				)
			],
		},
		"car_with_driver": {
			"name": "سيارة بسواق",
			"unit": "سيارة",
			"customer": "العميل",
			"extra_clauses": [
				(
					"السائق والخط",
					"Use",
					"يلتزم السائق بخط السير المتفق عليه، وأي توقف أو انتظار إضافي يُحاسب بالساعة، والبنزين والطرق على حسب الاتفاق.",
				)
			],
		},
		"recurring_site_cleaning": {
			"name": "نظافة دورية للمواقع",
			"unit": "طاقم نظافة",
			"customer": "العميل",
			"extra_clauses": [
				(
					"جدول الزيارات والمواد",
					"Use",
					"تُنفَّذ الزيارات في المواعيد المتفق عليها وفق قائمة المهام الخاصة بالموقع، وتوفر الشركة العمال والمواد والماكينات إلا إذا نص العقد على غير ذلك.",
				),
				(
					"جودة الخدمة والشكاوى",
					"Liability",
					"يحق للعميل تقييم كل زيارة، وتعالج الشركة الشكاوى وتعيد التنظيف دون مقابل إذا تبين وجود تقصير، وتُحتسب الزيارات الإضافية والتنظيف العميق بسعر مستقل.",
				),
			],
		},
		"deep_cleaning_service": {
			"name": "نظافة عميقة",
			"unit": "طاقم نظافة",
			"customer": "العميل",
			"extra_clauses": [
				(
					"جدول الزيارات والمواد",
					"Use",
					"تُنفَّذ الزيارات في المواعيد المتفق عليها وفق قائمة المهام الخاصة بالموقع، وتوفر الشركة العمال والمواد والماكينات إلا إذا نص العقد على غير ذلك.",
				),
				(
					"جودة الخدمة والشكاوى",
					"Liability",
					"يحق للعميل تقييم كل زيارة، وتعالج الشركة الشكاوى وتعيد التنظيف دون مقابل إذا تبين وجود تقصير، وتُحتسب الزيارات الإضافية والتنظيف العميق بسعر مستقل.",
				),
			],
		},
		"post_construction_cleaning": {
			"name": "نظافة ما بعد التشطيب",
			"unit": "طاقم نظافة",
			"customer": "العميل",
			"extra_clauses": [
				(
					"جدول الزيارات والمواد",
					"Use",
					"تُنفَّذ الزيارات في المواعيد المتفق عليها وفق قائمة المهام الخاصة بالموقع، وتوفر الشركة العمال والمواد والماكينات إلا إذا نص العقد على غير ذلك.",
				),
				(
					"جودة الخدمة والشكاوى",
					"Liability",
					"يحق للعميل تقييم كل زيارة، وتعالج الشركة الشكاوى وتعيد التنظيف دون مقابل إذا تبين وجود تقصير، وتُحتسب الزيارات الإضافية والتنظيف العميق بسعر مستقل.",
				),
			],
		},
		"fixed_post_guarding": {
			"name": "حراسة منشآت (نقطة ثابتة)",
			"unit": "فرد حراسة",
			"customer": "العميل",
			"extra_clauses": [
				(
					"شروط القائم بأعمال الحراسة",
					"Use",
					"لا يُكلَّف بالحراسة إلا فرد حاصل على ترخيص ساري ودورة تدريبية في نوع العمل المسند إليه وشهادة لياقة طبية سارية، طبقًا لقانون حراسة المنشآت ونقل الأموال رقم 86 لسنة 2015.",
				),
				(
					"البلاغات والبديل",
					"Liability",
					"تلتزم الشركة بإبلاغ العميل بأي حادث في الموقع، وتوفير فرد بديل عند تغيب أي فرد حراسة، ويُحاسب على الورديات غير المغطاة وفق العقد.",
				),
			],
		},
		"mobile_patrol_service": {
			"name": "دوريات حراسة متنقلة",
			"unit": "دورية",
			"customer": "العميل",
			"extra_clauses": [
				(
					"شروط القائم بأعمال الحراسة",
					"Use",
					"لا يُكلَّف بالحراسة إلا فرد حاصل على ترخيص ساري ودورة تدريبية في نوع العمل المسند إليه وشهادة لياقة طبية سارية، طبقًا لقانون حراسة المنشآت ونقل الأموال رقم 86 لسنة 2015.",
				),
				(
					"البلاغات والبديل",
					"Liability",
					"تلتزم الشركة بإبلاغ العميل بأي حادث في الموقع، وتوفير فرد بديل عند تغيب أي فرد حراسة، ويُحاسب على الورديات غير المغطاة وفق العقد.",
				),
			],
		},
		"escort_security": {
			"name": "مرافقة وتأمين",
			"unit": "مرافقة",
			"customer": "العميل",
			"extra_clauses": [
				(
					"شروط القائم بأعمال الحراسة",
					"Use",
					"لا يُكلَّف بالحراسة إلا فرد حاصل على ترخيص ساري ودورة تدريبية في نوع العمل المسند إليه وشهادة لياقة طبية سارية، طبقًا لقانون حراسة المنشآت ونقل الأموال رقم 86 لسنة 2015.",
				),
				(
					"البلاغات والبديل",
					"Liability",
					"تلتزم الشركة بإبلاغ العميل بأي حادث في الموقع، وتوفير فرد بديل عند تغيب أي فرد حراسة، ويُحاسب على الورديات غير المغطاة وفق العقد.",
				),
			],
		},
		"event_security_cover": {
			"name": "تأمين حفلات ومناسبات",
			"unit": "فرد حراسة",
			"customer": "العميل",
			"extra_clauses": [
				(
					"شروط القائم بأعمال الحراسة",
					"Use",
					"لا يُكلَّف بالحراسة إلا فرد حاصل على ترخيص ساري ودورة تدريبية في نوع العمل المسند إليه وشهادة لياقة طبية سارية، طبقًا لقانون حراسة المنشآت ونقل الأموال رقم 86 لسنة 2015.",
				),
				(
					"البلاغات والبديل",
					"Liability",
					"تلتزم الشركة بإبلاغ العميل بأي حادث في الموقع، وتوفير فرد بديل عند تغيب أي فرد حراسة، ويُحاسب على الورديات غير المغطاة وفق العقد.",
				),
			],
		},
		"luxury_and_sports_car": {"name": "سيارات فاخرة وزفة", "unit": "سيارة", "customer": "العميل"},
		"van_rental": {"name": "ميكروباص للإيجار", "unit": "ميكروباص", "customer": "العميل"},
		"truck_rental": {"name": "ربع نقل ونقل ثقيل", "unit": "عربية نقل", "customer": "العميل"},
		"bus_and_coach_hire": {"name": "أتوبيس رحلات", "unit": "أتوبيس", "customer": "المنظم"},
		"boat_rental": {"name": "مراكب ورحلات بحرية", "unit": "مركب", "customer": "العميل"},
		"houseboat_stay": {"name": "عوامة نيلية", "unit": "عوامة", "customer": "الضيف"},
		"diving_gear": {"name": "معدات غوص", "unit": "طقم", "customer": "الغطاس"},
		"scaffolding": {
			"name": "سقالات وشدات",
			"unit": "طقم",
			"customer": "المقاول",
			"extra_clauses": [
				(
					"الاستلام من المخزن",
					"Use",
					"يتم الاستلام والإرجاع من المخزن بعدّ القطع، وأي قطعة ناقصة تُحاسب بسعر الاستبدال.",
				)
			],
		},
		"concrete_mixer": {"name": "خلاطة خرسانة", "unit": "خلاطة", "customer": "المقاول"},
		"generator_rental": {"name": "مولد كهرباء", "unit": "مولد", "customer": "العميل"},
		"party_tent_and_marquee": {"name": "سرادق وخيم أفراح وعزاء", "unit": "سرادق", "customer": "العميل"},
		"tables_and_chairs": {"name": "كراسي وترابيزات", "unit": "طقم", "customer": "العميل"},
		"sound_system_and_pa": {"name": "ساوند وإضاءة", "unit": "ساوند", "customer": "العميل"},
		"wedding_gowns": {
			"name": "فساتين زفاف",
			"unit": "فستان",
			"customer": "العروس",
			"deposit": 50,
			"extra_clauses": [
				(
					"التعديل والغسيل",
					"Use",
					"لا يجوز تعديل الفستان أو قصه، والغسيل الجاف على المحل، وأي بقع أو قطع تُحاسب بحسب الحالة.",
				)
			],
		},
		"event_venue_and_banquet_hall": {
			"name": "قاعة أفراح ومناسبات",
			"unit": "قاعة",
			"customer": "العميل",
			"deposit": 30,
		},
		"wedding_venue": {
			"name": "قاعة أفراح",
			"unit": "قاعة",
			"customer": "العروسان",
			"deposit": 30,
			"extra_clauses": [
				(
					"مواعيد الحفل",
					"Use",
					"ينتهي الحفل في الموعد المتفق عليه، وأي تأخير يُحاسب بالساعة، والموسيقى بالتراخيص المطلوبة.",
				)
			],
		},
		"vacation_rental_home": {"name": "شاليه ساحلي", "unit": "شاليه", "customer": "الضيف"},
		"serviced_apartment": {"name": "شقة مفروشة", "unit": "شقة", "customer": "الضيف"},
		"student_housing": {"name": "سكن طلبة", "unit": "سرير", "customer": "الطالب"},
		"parking_space": {"name": "جراج وركنة شهرية", "unit": "ركنة", "customer": "العميل"},
		"warehouse_space": {"name": "مخزن ومساحة تخزين", "unit": "مخزن", "customer": "العميل"},
		"tractor_and_farm_machinery": {"name": "جرار ومعدات زراعية", "unit": "جرار", "customer": "المزارع"},
		"irrigation_equipment": {"name": "ماكينة ري وطلمبة", "unit": "طلمبة", "customer": "المزارع"},
		"farm_land_lease": {"name": "أرض زراعية بالموسم", "unit": "فدان", "customer": "المزارع"},
		"wheelchair_and_mobility_aids": {
			"name": "كرسي متحرك ومساعدات الحركة",
			"unit": "كرسي",
			"customer": "المريض",
		},
		"oxygen_concentrator": {"name": "جهاز أكسجين", "unit": "جهاز", "customer": "المريض"},
		"baby_equipment": {"name": "عربات وعدة أطفال", "unit": "قطعة", "customer": "الأم"},
		"fitness_equipment": {"name": "أجهزة جيم", "unit": "جهاز", "customer": "العميل"},
		"football_and_multi_sport_pitch": {"name": "ملعب خماسي وبادل", "unit": "ملعب", "customer": "الفريق"},
		"tennis_and_padel_court": {"name": "ملعب بادل وتنس", "unit": "ملعب", "customer": "اللاعب"},
	}
}


def _egypt_presets():
	from frappe_rental.rental.presets import industries as data

	taken = {_egypt.key(r[0]) for r in data.INDUSTRIES if r[0] not in {x[0] for x in _egypt.rows()}}
	for en, ar, _cat, archetype, unit in _egypt.rows(taken):
		dunit, _customer = _egypt.DEFAULT_WORDS[archetype]
		PRESETS["ar"][_egypt.key(en)] = {"name": ar, "unit": AR_UNITS[unit or dunit]}


_egypt_presets()
