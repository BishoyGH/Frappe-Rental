"""Egypt market presets (F265, F266, F267). Pure data, no Frappe imports.

Each row is one line, ``English name|Arabic name|archetype code|unit`` (unit optional: the archetype default is used).
`parse` turns a block into rows for `industries.INDUSTRIES` and the Arabic overrides for `i18n.PRESETS['ar']`.
Names collide with nothing: rows whose key already exists are skipped when the catalogue is built.
Church and community presets are rentals and subscriptions only: no member records, tithes, attendance or sacraments.
"""

CODES = {
	"gd": "gear_day", "gh": "gear_hour", "vd": "vehicle_day", "vs": "vessel_day", "pd": "pooled_day",
	"bw": "batch_week", "rh": "room_hour", "ve": "venue_day", "sn": "stay_night", "lm": "lease_month",
	"sm": "storage_month", "dk": "desk_day", "sh": "service_hour", "sd": "service_day", "su": "service_use",
	"sb": "subscription_month",
}  # fmt: skip

# archetype -> (unit, customer): both are keys of the Arabic tables
DEFAULT_WORDS = {
	"gear_day": ("Set", "Customer"), "gear_hour": ("Set", "Customer"), "vehicle_day": ("Car", "Customer"),
	"vessel_day": ("Boat", "Customer"), "pooled_day": ("Item", "Customer"), "batch_week": ("Item", "Customer"),
	"room_hour": ("Room", "Customer"), "venue_day": ("Hall", "Customer"), "stay_night": ("Room", "Guest"),
	"lease_month": ("Unit", "Tenant"), "storage_month": ("Space", "Customer"), "desk_day": ("Desk", "Customer"),
	"service_hour": ("Technician", "Client"), "service_day": ("Technician", "Client"),
	"service_use": ("Technician", "Client"), "subscription_month": ("Unit", "Member"),
}  # fmt: skip

# new unit words (English key -> Arabic) merged into AR_UNITS
UNITS = {
	"Class": "فصل",
	"Session": "حصة",
	"Trip": "رحلة",
	"Vehicle": "مركبة",
	"Visit": "زيارة",
	"Plan": "اشتراك",
}

# category -> Arabic (merged into AR_CATEGORIES) and icon (merged into icons.CATEGORY_ICONS)
CATEGORIES = {
	"Tourism": ("السياحة والرحلات", "ship"),
	"Education and Kids": ("التعليم والأطفال", "landmark"),
	"Community": ("الكنيسة والمجتمع", "hand-helping"),
}


def parse(category: str, block: str) -> list[tuple]:
	rows = []
	for line in block.strip().splitlines():
		parts = [p.strip() for p in line.split("|")]
		if len(parts) < 3:
			continue
		en, ar, code = parts[:3]
		unit = parts[3] if len(parts) > 3 and parts[3] else None
		rows.append((en, ar, category, CODES[code], unit))
	return rows


WEDDINGS = """
Wedding Limousine|ليموزين زفاف|vd
Mercedes Wedding Car|مرسيدس زفاف|vd
Hummer and Luxury Car for Weddings|هامر وسيارة فارهة للفرح|vd
Horse Carriage|حنطور وعربة خيل|vd|Vehicle
Welcome Motorbike Escort|دراجة نارية استقبال|vd
Engagement Hall|قاعة خطوبة|ve
Marriage Contract Hall|قاعة كتب كتاب|ve
Birthday Party Hall|قاعة عيد ميلاد|ve
Graduation Party Hall|قاعة حفل تخرج|ve
Henna Night Hall|قاعة حنة|ve
Wedding Night Hotel Room|فندق ليلة الدخلة|sn
Bridal Suite|جناح عرسان|sn
Kosha and Stage Setup|منصة وكوشة|gd
Flower Gate|بوابة ورد|gd
Flowers and Bouquets|ورد وبوكيه|gd
Zaffa Band|فرقة زفة|su
Singer for Weddings|مطرب ومغني|su
Wedding DJ|دي جي|su
Wedding Photographer|مصور فوتوغرافي|su
Wedding Videographer|مصور فيديو|su
Party Drone Filming|درون تصوير حفلات|su
Fireworks and Sparklers|ألعاب نارية وصواريخ|gd
Balloons and Decor|بالونات وديكور|gd
White Tables and Chairs|طاولات وكراسي بيضاء|gd
Covered Chairs and Table Linen|مفارش وكراسي مغطاة|gd
Portable Party Air Conditioners|مكيفات هواء متنقلة للحفلات|gd
Kosha Chairs|كراسي الكوشة|gd
Buffet Arrangement|تنسيق بوفيه|su
Makeup and Hair Stylist|ماكياج ومصففة شعر|su
Bridal Getting-Ready Salon|كوافير وجلسة تجهيز عروس|su
Wedding Hall|قاعة أفراح|ve
Wedding Dress and Suit|فستان زفاف وبدلة|gd|Gown
Wedding Photo and Video Package|تصوير وفيديو أفراح|su
Wedding Band and Zaffa|زفة وفرقة موسيقية|su
Kosha Decor and Flowers|كوشة وديكور ورد|gd
Catering and Buffet per Head|بوفيه وكاترينج وضيافة|su
Garden Villa for Parties|فيلا أو حديقة لحفلات|ve
Party Hall and Event Rooms|قاعة حفلات ومناسبات|ve
Henna Artist|فنانة حنة|su
Bridal Shower Venue|مكان حفل توديع العزوبية|ve
Cake and Sweets Table|ركن تورتة وحلويات|gd
Event Waiters and Staff|عمال ضيافة للحفلات|sh
Event Security Guards|حراسة حفلات|sh
Red Carpet and Stanchions|سجادة حمراء وعواميد|gd
Photo Booth|ركن تصوير فوري|gd
Stage Lighting for Parties|إضاءة ملونة للحفلات|gd
Event Valet Parking|خدمة ركن سيارات للحفلات|su
Mourning Tent|سرادق عزاء|gd|Tent
Condolence Hall|قاعة عزاء|ve
Condolence Chairs|كراسي عزاء|gd|Chair
Quran Reciter|قراء قرآن وتلاوة|su
Funeral Transport Car|سيارة نقل جنازة|vd
Temporary Mortuary Fridge|ثلاجة موتى مؤقتة|gd
Mats and Loudspeakers for Condolences|مفارش ومكبرات صوت|gd
Fortieth-Day Memorial Setup|تجهيزات الأربعين|gd
Condolence Coffee and Dates Service|ضيافة قهوة وتمر للعزاء|su
Memorial Meal Catering|وجبات ضيافة للعزاء|su
"""

TOURISM = """
Chalet|شاليه|sn
Seaside Villa|فيلا ساحلية|sn
North Coast Chalet|شاليه ساحل شمالي|sn
Red Sea Furnished Apartment|شقة مفروشة العين السخنة والغردقة وشرم|sn|Apartment
Hotel Studio|استوديو فندقي|sn
Hotel Room|غرفة فندقية|sn
Guesthouse|بنسيون|sn
Eco Lodge|نزل بيئي|sn
Desert Camp|مخيم صحراوي وكامب|sn|Tent
Bedouin Tent|خيمة بدوية|sn|Tent
Nubian Guest House|بيت ضيافة نوبي|sn
Nile Boat Overnight|مركب نيلي ليلة|vs
Houseboat Night|عوامة ليلة|sn
Felucca by the Hour|فلوكة بالساعة|vs
Private Yacht|يخت خاص|vs
Diving Trip|رحلة غوص|su|Trip
Snorkelling Trip|رحلة سنوركلينج|su|Trip
Glass Boat Trip|رحلة قارب زجاجي|su|Trip
Fishing Trip|رحلة صيد|su|Trip
Jet Ski Trip|رحلة جيت سكي|su|Trip
Parasailing|باراسيلينج|su|Trip
Banana Boat|بنانا بوت|su|Trip
Kite Surf Gear|كايت سيرف|gd|Set
Wind Surf Gear|ويند سيرف|gd|Set
Luxor Hot Air Balloon Ride|رحلة بالون طيار الأقصر|su|Trip
Jeep Desert Safari|رحلة سفاري جيب|su|Trip
Quad Bike Trip|رحلة كواد|su|Trip
Camel Ride|رحلة جمال|su|Trip
Pyramids Horse Ride|رحلة خيول الأهرام|su|Trip
Paragliding Flight|رحلة طيران شراعي|su|Trip
Balloon Flight|رحلة منطاد|su|Trip
Tourist Car with Driver|جولة سياحية بسواق|vd
Tour Guide|مرشد سياحي|sd
Tourist Translator|مترجم سياحي|sd
Caravan Rental|تأجير كرفان|vd|Vehicle
Beach Camp Rental|تأجير كامب شاطئ|gd
Umbrella and Sunbed|مظلة وشازلونج|gd
Tourist Bicycles|تأجير دراجات سياحية|gd
Boat Mooring|مرسى ورسو قوارب|sm
Nubian Apartment|شقة نوبية|sn|Apartment
Tourism Conference Hall|قاعة مؤتمر سياحية|ve
Furnished Apartment in Cities and Long Stay|شقة مفروشة قصيرة وطويلة الأجل في المدن|lm|Apartment
Shared Student Housing|سكن طلبة وسكن مشترك|lm|Bed
Nile Boat and Felucca|مركب نيلي وفلوكة وعوامة|vs
Diving and Snorkelling Packages|رحلة غوص وسنوركلينج بالباقة|su|Trip
Safari and Mountain Trip|رحلة سفاري وجبل|su|Trip
Beach Gear and Kite Equipment|معدات شاطئ وكايت|gd
Camel Horse and Tour|جمل وخيل وجولة|su
Tourist Minibus with Driver|ميني باص سياحي بسواق|vd|Vehicle
Desert Glamping Tent|خيمة جلامبينج صحراوية|sn|Tent
Dahabiya Nile Cruise|دهبية نيلية|vs
Sunset Felucca Dinner|عشاء فلوكة وقت الغروب|su|Trip
Sound and Light Show Group|حجز مجموعة عرض الصوت والضوء|su|Trip
Souvenir Stall at Resort|كشك هدايا في منتجع|dk|Stall
"""

TRANSPORT = """
Private Sedan|سيارة ملاكي|vd
Economy Car|سيارة اقتصادية|vd
Family Car Seven Seats|سيارة عائلية 7 راكب|vd
Prestige Car|سيارة فاخرة|vd
Wedding Car|سيارة زفة|vd
Car with Driver Monthly for Companies|سيارة شركات شهري|lm|Car
Minibus Hire|ميكروباص|vd|Van
Mini Coach for Trips|ميني باص رحلات|vd|Coach
Tourist Coach|أتوبيس سياحي|vd|Coach
School Bus|أتوبيس مدرسة|lm|Coach
Staff Bus|أتوبيس موظفين|lm|Coach
Tuk-Tuk|توك توك|vd|Vehicle
Quarter Truck|ربع نقل|vd|Truck
Half Truck|نصف نقل|vd|Truck
Jumbo Truck|جامبو|vd|Truck
Trailer Truck|تريلا|vd|Truck
Flatbed Tow Truck|سطحة|gh|Truck
Recovery Crane Truck|ونش سيارات|gh|Truck
Motorcycle|دراجة بخارية|vd|Motorcycle
Electric Scooter Hire|سكوتر كهربائي|vd|E-scooter
Pedal Bicycle|دراجة هوائية|vd
Tricycle|دراجة ثلاثية عجلات|vd
Electric Car|سيارة كهربائية|vd
Station Wagon for Cargo|ستيشن شحن|vd
Refrigerated Truck|شاحنة مبردة|vd|Truck
Private Ambulance Car|سيارة إسعاف خاصة|vd
Furniture Moving Truck|سيارة نقل أثاث|vd|Truck
Goods Transport Truck|سيارة نقل بضائع|vd|Truck
Delivery Bicycle|دراجة دليفري|lm|Item
Delivery Motorbike|موتوسيكل دليفري|lm|Motorcycle
Monthly Garage|جراج شهري|sm|Garage
Hourly Garage|جراج ساعة|gh|Garage
Gate Parking Spot|ركنة بوابة|sm|Bay
Driving School Car|سيارة تعليم قيادة|vd
Film Shoot Car|سيارة تصوير فيلم|vd
Classic Car for Filming|سيارة قديمة كلاسيك للتصوير|vd
Mobile Caravan|كرفان متنقل|vd|Vehicle
Trailer Hire|مقطورة|vd|Trailer
Tractor Unit|جرار نقل|vd|Truck
Skid-Steer Loader|بوبكات|vd|Machine
Golf Cart|عربة جولف|vd|Cart
Cargo Boat|قارب نقل|vs|Boat
Heavy Transport and Furniture Moving|نقل ثقيل ونقل أثاث|vd|Truck
Tow Truck by the Hour|ونش وسطحة بالساعة|gh|Truck
Company Car Contract|عقد سيارات شركة|lm|Car
Storage Warehouse|مخزن ومساحة تخزين|sm|Space
Airport Transfer|توصيل مطار|su|Trip
Ride to Work Subscription|اشتراك مواصلات عمل|sb|Plan
Driver by the Day|سائق باليوم|sd|Technician
"""

HOUSING = """
Daily Furnished Apartment|شقة مفروشة يومي|sn|Apartment
Monthly Furnished Apartment|شقة مفروشة شهري|lm|Apartment
Student Apartment|شقة طلاب|lm|Apartment
Bed in Shared Housing|سرير في سكن مشترك|lm|Bed
Room in Apartment|غرفة في شقة|lm|Room
Residential Studio|استوديو سكني|lm|Studio
Country House|بيت ريفي|sn|House
Seasonal Chalet|شاليه موسمي|lm|Unit
Seasonal Villa|فيلا موسمية|lm|House
Floor in a Villa|دور في فيلا|lm|Unit
Commercial Shop|محل تجاري|lm|Shop
Kiosk|كشك|lm|Stall
Administrative Office|مكتب إداري|lm|Office
Co-working Space|مساحة عمل مشتركة|dk|Desk
Virtual Office|مكتب افتراضي|sb|Office
Meeting Room|قاعة اجتماعات|rh|Room
Training Room|غرفة تدريب|rh|Room
Cold Store|مخزن مبرد|sm|Space
Rooftop|سطح|lm|Space
Advertising Billboard Space|لوحة إعلانات إيجار إعلان|lm|Billboard
Exhibition Space|مساحة معرض|dk|Space
Seasonal Bazaar Shop|محل بازار موسمي|dk|Shop
Mall Corner|ركن في مول|lm|Space
Market Stand|منصة بيع في سوق|dk|Stall
Seasonal Farmland|أرض زراعية بالموسم|lm|Plot
Building Land|أرض بناء|lm|Plot
Basement Space|قبو|sm|Space
Photo Room|غرفة تصوير|rh|Room
Furnished Flat with Owner Share|شقة مفروشة بنسبة للمالك|lm|Apartment
Garage Parking Subscription|اشتراك ركنة جراج|sb|Bay
"""

EDUCATION = """
Nursery|حضانة|sb|Plan
Private Tutoring Centre|مركز دروس خصوصية|sb|Plan
Group Lessons Centre|سنتر مجموعات|sb|Plan
Lecture Hall|قاعة محاضرات|rh|Room
Classroom by the Hour|فصل دراسي بالساعة|rh|Class
Computer Lab|معمل حاسب|rh|Room
Language Lab|معمل لغات|rh|Room
Robotics Workshop|ورشة روبوتيكس|rh|Room
Drawing Workshop|ورشة رسم|rh|Room
Music Workshop|ورشة موسيقى|rh|Room
Musical Instrument Hire|آلة موسيقية بالإيجار|gd|Instrument
Practice Piano|بيانو للتدريب|gh|Instrument
Band Rehearsal Room|غرفة بروفة فرقة|rh|Room
Recording Studio|استوديو تسجيل|rh|Studio
Podcast Studio|استوديو بودكاست|rh|Studio
Dance Studio|استوديو رقص|rh|Studio
Ballet Studio|استوديو باليه|rh|Studio
Swimming Academy|أكاديمية سباحة|sb|Plan
Football Academy|أكاديمية كرة قدم|sb|Plan
Gymnastics Academy|أكاديمية جمباز|sb|Plan
School Playground|ملعب مدرسي|rh|Court
Five-a-side Football Pitch|ملعب خماسي|rh|Pitch
Basketball Court|ملعب باسكت|rh|Court
Padel Court|ملعب بادل|rh|Court
Tennis Court|ملعب تنس|rh|Court
Kids Pool|مسبح أطفال|rh|Pool
Kids Play Area by the Hour|ملاهي أطفال بالساعة|rh|Room
Bouncy Castles|ألعاب نفخ|gd|Inflatable
Small Amusement Park|مدينة ملاهي صغيرة|gd|Set
Baby Strollers and Gear|عربات وعدة أطفال|bw|Item
Activity Centre for Children|مركز أنشطة أطفال|sb|Plan
Training Courses Hall|قاعة تدريب وكورسات|rh|Room
Private Tutor|مدرس خصوصي|sh|Tutor
Exam Prep Room|غرفة مراجعة امتحانات|rh|Room
Study Cafe Seat|كافيه للمذاكرة بالساعة|rh|Desk
Children Birthday Party Room|غرفة أعياد ميلاد أطفال|rh|Room
School Trip Bus|رحلة مدرسية بالأتوبيس|su|Trip
School Uniform Rental|إيجار زي مدرسي|gd|Outfit
Graduation Gowns|روب تخرج|gd|Gown
"""

HEALTH = """
Wheelchair|كرسي متحرك|bw|Aid
Medical Bed|سرير طبي|bw|Bed
Air Mattress|مرتبة هوائية|bw|Item
Oxygen Cylinder|أنبوبة أكسجين|bw|Item
Oxygen Concentrator Device|جهاز أكسجين|bw|Concentrator
Ventilator|جهاز تنفس|bw|Device
Walker|ووكر|bw|Aid
Crutches|عكاز|bw|Aid
Nebulizer|جهاز نيبولايزر|bw|Device
Glucose Meter|جهاز قياس سكر|bw|Device
Blood Pressure Monitor|جهاز ضغط|bw|Device
Physiotherapy Device|جهاز علاج طبيعي|bw|Device
Home Hospital Bed|سرير مستشفى منزلي|bw|Bed
Home Nurse|ممرضة منزلية|sh|Technician
Elderly Care|رعاية مسنين|sh|Technician
Babysitter|جليسة أطفال|sh|Sitter
Home Physiotherapy Visit|علاج طبيعي منزلي|su|Therapist
Clinic by the Hour|عيادة بالساعة|rh|Room
Consultation Room for Rent|غرفة كشف بالإيجار|rh|Room
Daily Operating Room|غرفة عمليات يومية|rh|Room
Mobile X-Ray Machine|جهاز أشعة متنقل|gd|Device
Ambulance|سيارة إسعاف|vd
Lab Test Booking|معمل تحاليل حجز|su|Visit
Dental Chair by the Hour|كرسي أسنان بالساعة|rh|Chair
Cosmetic Laser Device|جهاز ليزر تجميل|gh|Device
Home Medical Equipment Set|معدات طبية منزلية|bw|Kit
Night Nurse Shift|ممرضة وردية ليلية|sh|Technician
Medical Transport Car|سيارة نقل مرضى|vd
Home Care Subscription|اشتراك رعاية منزلية|sb|Plan
"""

HOME = """
Refrigerator|ثلاجة|lm|Appliance
Washing Machine|غسالة|lm|Appliance
Cooker|بوتجاز|lm|Appliance
Portable Air Conditioner|تكييف متنقل|gd|Appliance
Water Heater|سخان|lm|Appliance
Television|تلفزيون|lm|Appliance
Full Flat Furniture|عفش شقة كامل|lm|Set
Mattresses and Beds|مراتب وسراير|lm|Bed
Home Furnishings|مفروشات|lm|Set
Dining Sets|أطقم سفرة|gd|Set
Carpet Cleaning Machine|ماكينة تنظيف سجاد|gd|Machine
Steam Cleaning Machine|ماكينة تنظيف بالبخار|gd|Machine
Cleaning Equipment|معدات تنظيف|gd|Kit
Cleaning Crew|عمال نظافة|sh|Cleaner
Plumber Visit Contract|سباك عقد زيارات|su|Visit
Electrician Visit Contract|كهربائي عقد زيارات|su|Visit
Carpenter|نجار|sd|Tradesperson
Painter|دهان|sd|Tradesperson
AC Technician Maintenance Contract|فني تكييف عقد صيانة|su|Visit
Lift Maintenance|صيانة مصاعد|su|Visit
Garden Maintenance|صيانة حدائق|su|Visit
Pest Control|مكافحة حشرات|su|Visit
Furniture Moving Crew|نقل أثاث بعمال|sd|Technician
Packing Service|تغليف|su
Furniture Storage|تخزين أثاث|sm|Space
Laundry Service|مغسلة|su
Ironing Service|كي|su
Carpet Washing|تنظيف سجاد|su
Water Tank Cleaning|تنظيف خزانات|su|Visit
Guarding Service|حراسة|sh|Guard
Security Service|أمن|sh|Guard
CCTV Cameras for Lease|تصوير مراقبة|lm|Camera
Internet Subscription|إنترنت واشتراك|sb|Plan
Bottled Water Subscription|اشتراك مياه معبأة|sb|Plan
Gas Cylinder Subscription|اشتراك غاز|sb|Plan
Appliances and Furniture Rental|أجهزة منزلية وعفش للإيجار|lm|Set
Laundry and Linen|مغسلة وتنظيف ومفروشات|su
Home Cleaning Visit|زيارة تنظيف منزل|su|Visit
Sofa Cleaning|تنظيف كنب|su|Visit
"""

CONSTRUCTION = """
Scaffolding Sets|سقالات|gd|Set
Wood and Steel Formwork|شدات خشب وحديد|gd|Set
Concrete Mixer Machine|خلاطة خرسانة|gd|Mixer
Concrete Vibrator|هزاز خرسانة|gd|Machine
Concrete Pump|مضخة خرسانة|gd|Pump
Wheel Loader|لودر|gd|Machine
Excavator|حفار|gd|Machine
Bulldozer|بلدوزر|gd|Machine
Tower Crane|ونش برجي|gd|Crane
Mobile Crane|ونش متحرك|gd|Crane
Forklift Truck|رافعة شوكية|gd|Forklift
Power Generator|مولد كهرباء|gd|Generator
Air Compressor|كمبروسر|gd|Compressor
Demolition Hammer|مثقاب هدم|gd|Tool
Electric Drill|مثقاب كهربائي|gd|Tool
Angle Grinder|صاروخ|gd|Tool
Welding Machine|ماكينة لحام|gd|Machine
Mobile Scaffold Tower|سقالة متنقلة|gd|Tower
Electric Ladder Lift|سلم كهربائي|gd|Ladder
Ordinary Ladder|سلم عادي|gd|Ladder
Painting Equipment|معدات دهان|gd|Kit
Tiling Equipment|معدات سيراميك|gd|Kit
Marble Cutting Machine|ماكينة قص رخام|gd|Machine
Finishing Equipment|معدات تشطيب|gd|Kit
Gypsum Board Tools|معدات جبس بورد|gd|Kit
Site Floodlight|كشاف إنارة موقع|gd|Light
Site Caravan|كرفان موقع|lm|Container
Portable Toilet|حمام متنقل|lm|Unit
Shipping Container|حاوية شحن|lm|Container
Office Container|حاوية مكتب|lm|Container
Water Tank|خزان مياه|lm|Unit
Water Pump|طلمبة مياه|gd|Pump
Submersible Pump|طلمبة غاطسة|gd|Pump
Well Drilling Equipment|معدات حفر آبار|gd|Machine
Surveying Equipment and Theodolite|معدات مساحة وتيودوليت|gd|Device
Survey Drone|درون مساحة|gd|Drone
Document Copier|ماكينة تصوير مستندات|lm|Machine
Lathe Workshop|ورشة خراطة|dk|Space
Carpentry Workshop|ورشة نجارة|dk|Space
Blacksmith Workshop|ورشة حدادة|dk|Space
Mechanic Tool Set|عدة ميكانيكي|gd|Kit
Car Lift|رافعة سيارات|gd|Machine
Weighing Equipment|معدات وزن|gd|Device
Weighbridge|ميزان بسكول|gd|Device
Packing Equipment|معدات تغليف|gd|Machine
Subcontractor and Maintenance Contract|مقاول باطن وعقد صيانة دورية|su|Visit
Trade Workshop and Tools|ورشة ومعدات صنايعية|dk|Space
Rebar Cutting and Bending Machine|ماكينة قص وتشكيل حديد|gd|Machine
Plastering Machine|ماكينة محارة|gd|Machine
Pressure Washer|غسالة ضغط عالي|gd|Machine
"""

AGRICULTURE = """
Farm Tractor|جرار زراعي|gd|Machine
Combine Harvester|حاصدة|gd|Harvester
Seed Drill|آلة بذر|gd|Machine
Pesticide Sprayer|رشاشة مبيدات|gd|Machine
Drip Irrigation Machine|ماكينة ري بالتنقيط|gd|Machine
Pivot Irrigation Machine|ماكينة ري محوري|gd|Machine
Irrigation Pump|طلمبة ري|gd|Pump
Seasonal Greenhouse|صوبة زراعية بالموسم|lm|Unit
Poultry Farm by the Season|مزرعة دواجن بالموسم|lm|Unit
Animal Barn|حظيرة|lm|Unit
Grain Store|مخزن حبوب|sm|Space
Vegetable Cold Store|ثلاجة خضر|sm|Space
Fruit Cold Store|ثلاجة فاكهة|sm|Space
Vegetable Transport Truck|سيارة نقل خضار|vd|Truck
Oil Press|معصرة|gd|Machine
Flour Mill|مطحن|gd|Machine
Traditional Oven|فرن بلدي|gd|Machine
Oven for Rent|فرن بالإيجار|gh|Machine
Cloud Kitchen|مطبخ سحابي|dk|Kitchen
Shared Kitchen|مطبخ مشترك|rh|Kitchen
Food Truck|عربة طعام فود ترك|vd|Vehicle
Food Kiosk|كشك أكل|lm|Stall
Coffee Machine|ماكينة قهوة|gd|Machine
Ice Cream Machine|ماكينة آيس كريم|gd|Machine
Catering Equipment|معدات كاترينج|gd|Kit
Buffet Equipment|معدات بوفيه|gd|Kit
Restaurant Chairs|كراسي مطعم|gd|Chair
Deep Freezer|ديب فريزر|lm|Appliance
Display Fridge|ثلاجة عرض|lm|Appliance
Juice Machine|ماكينة عصير|gd|Machine
Popcorn and Cotton Candy Cart|عربة فشار وغزل بنات|gd|Cart
Bakery Equipment|معدات مخبز|gd|Machine
Small Factory Equipment|معدات مصنع صغير|gd|Machine
Beehive by the Season|خلية نحل بالموسم|lm|Hive
Agricultural Land by the Season|موسم مزرعة وأرض زراعية|lm|Plot
Seasonal Farm Workers|عمال زراعة موسميين|sd|Technician
Cold Storage Fridge Room|مخزن تبريد وثلاجة|sm|Space
Date Palm Harvest Crew|عمال جني تمور|sd|Technician
Fish Farm Pond by the Season|بركة سمك بالموسم|lm|Unit
"""

MEDIA = """
Photography Camera|كاميرا فوتوغرافية|gd|Camera
Camera Lenses|عدسات|gd|Lens
Video Camera|كاميرا فيديو|gd|Camera
Cinema Camera|سينما كاميرا|gd|Camera
Studio Lighting|إضاءة استوديو|gd|Light
Stand and Tripod|ستاند وتراي بود|gd|Kit
Microphone|مايكروفون|gd|Kit
Studio Headphones|سماعات استوديو|gd|Headset
Desktop Computer|كمبيوتر|lm|Device
Laptop for Rent|لابتوب|gd|Laptop
Display Screen|شاشة عرض|gd|Device
Projector for Rent|بروجكتور|gd|Projector
Event LED Screen|شاشة LED مناسبات|gd|Panel
Sound System for Events|ساوند سيستم|gd|System
Loudspeaker|مكبر صوت|gd|System
Audio Mixer|ميكسر|gd|Mixer
Stage and Platform|ستيج ومنصة|gd|Stage
Conference Chairs|كراسي مؤتمرات|gd|Chair
Printer|طابعة|lm|Machine
Photocopier|ماكينة تصوير|lm|Machine
Cloud Server|خادم سحابي|sb|Plan
Children Photo Studio|استوديو تصوير أطفال|rh|Studio
Product Photo Studio|استوديو تصوير منتجات|rh|Studio
Podcast Room|غرفة بودكاست|rh|Room
Editing Suite|غرفة مونتاج|rh|Room
Filming Location|لوكيشن تصوير|ve
Production Vehicle|سيارة إنتاج تصوير|vd
Film Costumes|ملابس وأزياء تصوير|gd|Costume
Film Set Decor|ديكور سينمائي|gd|Set
Interactive Screen|شاشة تفاعلية|gd|Device
Photo Studio and Co-working|استوديو تصوير ومساحة عمل مشتركة|rh|Studio
"""

SPORTS = """
Gym Hall|صالة جيم|sb|Plan
CrossFit Box|كروس فت|sb|Plan
Yoga Class|يوجا|sb|Plan
Pilates Class|بيلاتس|sb|Plan
Boxing Gym|ملاكمة|sb|Plan
Karate Club|كاراتيه|sb|Plan
Swimming Club|سباحة|sb|Plan
Diving Club|غوص|sb|Plan
Horse Riding Club|نادي ركوب خيل|sb|Plan
Shooting Range|رماية|rh|Lane
Billiards Table|بلياردو|rh|Item
Bowling Lane|بولينج|rh|Lane
Table Tennis|تنس طاولة|rh|Item
Seven-a-side Pitch|سباعي|rh|Pitch
Full Size Pitch|ملعب كبير|rh|Pitch
Indoor Court|ملعب مغطى|rh|Court
Stadium|استاد|ve|Venue
Karting Track|حلبة كارتينج|rh|Kart
Racing Track|حلبة سباق|rh|Venue
Climbing Gym|تسلق|rh|Room
Climbing Wall|جدار تسلق|rh|Wall
Camping Equipment|معدات تخييم|gd|Kit
Fishing Equipment|معدات صيد|gd|Kit
Diving Equipment Set|معدات غوص طقم|gd|Kit
Swimming Equipment|معدات سباحة|gd|Kit
Sport Bicycles|دراجات رياضية|gd|Item
Sport Scooters|سكوتر رياضي|gd|Scooter
Golf Equipment|معدات جولف|gd|Kit
Sports Club and Academy|صالة جيم وأكاديمية رياضية|sb|Plan
Swimming Pool and Club|حمام سباحة ونادي|sb|Plan
"""

COMMUNITY = """
Main Church Hall|قاعة الكنيسة الكبرى|ve
Small Meeting Room at Church|قاعة اجتماعات صغيرة|rh|Room
Sunday School Classroom|فصل مدارس الأحد|rh|Class
Church Events Hall for Weddings|قاعة مناسبات زفاف|ve
Church Engagement Hall|قاعة خطوبة كنسية|ve
Church Condolence Hall|قاعة عزاء كنسية|ve
Baptism Reception Hall|قاعة معمودية استقبال|ve
Committee Meeting Room|قاعة اجتماع لجنة|rh|Room
Youth Conference Hall|قاعة مؤتمر شباب|ve
Workshop Hall|قاعة ورش عمل|rh|Room
Choir Rehearsal Hall|قاعة بروفة كورال|rh|Room
Music Hall|قاعة موسيقى|rh|Room
Church Theatre|مسرح الكنيسة|ve|Stage
School Theatre|مسرح مدرسي|ve|Stage
Church Studio|استديو الكنيسة|rh|Studio
Hymn Recording Room|غرفة تسجيل ترانيم|rh|Studio
Church Sound Equipment|معدات صوت للخدمة|gd|System
Church Lighting Equipment|معدات إضاءة للخدمة|gd|Light
Screen and Projector for Service|شاشة عرض وبروجكتور للخدمة|gd|Projector
Church Musical Instruments|آلات موسيقية كنسية|gd|Instrument
Church Piano|بيانو الكنيسة|gh|Instrument
Church Organ|أورج|gh|Instrument
Church Chairs and Tables|كراسي وترابيزات الكنيسة|gd|Set
Church Event Tent|سرادق كنسي|gd|Tent
Shade Canopies|مظلات|gd|Tent
Church Portable Air Conditioners|مكيفات متنقلة للكنيسة|gd|Appliance
Church Generator|مولد كهرباء للكنيسة|gd|Generator
Church Trip Bus|أتوبيس رحلات الكنيسة|vd|Coach
Service Minibus|ميكروباص خدمة|vd|Van
Service Car|سيارة خدمة|vd
Monastery Trip|رحلة دير|su|Trip
Pilgrimage and Holy Sites Trip|رحلة مزارات|su|Trip
Summer Conference Beds|مؤتمر صيفي بالأسرّة|sn|Bed
Retreat House by the Night|بيت خلوة بالليلة|sn|Room
Youth House by the Night|بيت شباب بالليلة|sn|Bed
Summer Camp|معسكر صيفي|sn|Bed
Scout Camp|معسكر كشافة|sn|Tent
Church Playground|ملعب الكنيسة|rh|Pitch
Church Sports Club|نادي رياضي كنسي|sb|Plan
Church Nursery|حضانة كنسية|sb|Plan
Tutoring Centre at Church|مركز تقوية|sb|Plan
Lending Library|مكتبة استعارة|pd|Title
Media Library|مكتبة وسائط|pd|Title
Rare Books Archive Loan|أرشيف كتب نادرة استعارة|pd|Title
Theatre Costumes|ملابس مسرحية|gd|Costume
Choir Robes|ملابس كورال|gd|Costume
Service Robes|ملابس خدمة|gd|Costume
Church Kitchen|مطبخ الكنيسة|rh|Kitchen
Charity Kitchen|مطبخ خيري|rh|Kitchen
Aid Storeroom|مخزن مساعدات|sm|Space
Charity Clinic Room|عيادة كنسية خيرية|rh|Room
Church Student Housing|سكن طلبة كنسي|lm|Bed
Expatriate Housing|سكن مغتربين|lm|Bed
Church Book Fair Space|معرض كتب كنسي|dk|Stall
Souvenir Shop Kiosk|محل تذكارات إيجار كشك|lm|Stall
Club Membership|عضوية نادي|sb|Plan
Church Gym Membership|عضوية جيم كنسي|sb|Plan
Nursery Subscription|اشتراك حضانة|sb|Plan
Transport Subscription|اشتراك مواصلات|sb|Plan
Monthly Trips Subscription|اشتراك رحلات شهرية|sb|Plan
Meals Subscription|اشتراك إعاشة|sb|Plan
Church Hall and Occasions|قاعة الكنيسة ومناسبات|ve
Sunday School Meeting Hall|قاعة اجتماعات وفصول مدارس الأحد|rh|Room
Retreat House and Conferences|بيت الخلوة والمؤتمرات|sn|Bed
Church Trips and Monasteries Buses|رحلات وأتوبيسات الكنيسة والأديرة|vd|Coach
Youth Summer Camps|مخيمات صيفية وخدمة شباب|sn|Bed
Church Sound and Projector Loan|معدات صوت وبروجكتور للاستعارة|gd|System
Church Library and Hymn Loans|مكتبة الكنيسة واستعارة كتب وترانيم|pd|Title
Church Costumes and Props|ملابس وأدوات الكنيسة|gd|Costume
Elderly Care Bus|أتوبيس ضيافة ورعاية كبار السن|vd|Coach
Baptism Wedding and Funeral Service Slots|حجز خدمات تعميد وإكليل وجناز|su|Visit
Charity Association Donations Store|جمعية خيرية ومخزن تبرعات|sm|Space
Social Club Hall Contract|عقد بر وقاعة نادي اجتماعي|lm|Hall
Social Club|نادي اجتماعي|sb|Plan
Cultural Club|نادي ثقافي|sb|Plan
Community Association|جمعية أهلية|sb|Plan
Youth Centre|مركز شباب|rh|Room
Public Library|مكتبة عامة|pd|Title
Museum Hall|متحف قاعة|ve|Hall
Art Exhibition Hall|قاعة معرض فني|ve|Hall
Small Cinema Hall|قاعة سينما صغيرة|ve|Hall
Independent Theatre|مسرح مستقل|ve|Stage
Art Studio|ستوديو فن|rh|Studio
Handicraft Workshop|ورشة حرف يدوية|rh|Room
Pottery Workshop|ورشة فخار|rh|Room
Woodwork Workshop|ورشة خشب|rh|Room
Artists Space|مساحة فنانين|dk|Desk
Folk Dance Studio|استوديو رقص شعبي|rh|Studio
University Lecture Hall|قاعة محاضرات جامعة|rh|Room
Computer Centre|سنتر حاسب آلي|rh|Room
Cultural Cafe|مقهى ثقافي|dk|Space
Learning Space|مساحة للتعلم|dk|Desk
Clothing Bank|بنك ملابس|pd|Piece
Tool Bank|بنك أدوات|pd|Tool
Tool Library|مكتبة أدوات|pd|Tool
"""


BLOCKS = (
	("Events", WEDDINGS),
	("Tourism", TOURISM),
	("Vehicles", TRANSPORT),
	("Property", HOUSING),
	("Education and Kids", EDUCATION),
	("Medical", HEALTH),
	("Home", HOME),
	("Construction", CONSTRUCTION),
	("Agriculture", AGRICULTURE),
	("Media and Tech", MEDIA),
	("Sports and Outdoor", SPORTS),
	("Community", COMMUNITY),
)
# the three data batches: F265 first five blocks, F266 the next seven minus community, F267 community
BATCHES = {"F265": BLOCKS[:4], "F266": BLOCKS[4:11], "F267": BLOCKS[11:]}


def key(name: str) -> str:
	return name.lower().replace(" ", "_").replace("-", "_")


def rows(taken=()) -> list[tuple]:
	"""All Egypt rows, first occurrence wins; names already in `taken` (preset keys) are skipped."""
	seen, out = set(taken), []
	for _batch, blocks in BATCHES.items():
		for category, block in blocks:
			for row in parse(category, block):
				if key(row[0]) not in seen:
					seen.add(key(row[0]))
					out.append(row)
	return out
