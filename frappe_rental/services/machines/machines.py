"""Printer and copier catalogue: brands, models and spare parts with their ERPNext Items (F297, F303, F304).

* A machine (Rental Unit) is Colour or Mono. The print type decides nothing by itself; a contract prices each
  machine through its allocation (rent, allowance, over-use rate), so a colour machine and a black and white one
  can sit on one contract with different prices.
* ``Rental Brand`` lists the makers (Kyocera, Xerox, Canon...) with their models. The catalogue is loaded once on
  install; add your own brand or model any time. Choosing a model on a machine fills its print type.
* ``Rental Part Preset`` lists the usual parts (toner by colour, drum, fuser...). Each is mapped to an ERPNext Item
  (``map_part``), or an Item is made for it (``create_item``). A mapped part can be used on a visit or a task like any
  stock Item; ``parts_for_unit`` suggests the parts that fit a machine.
"""

import frappe
from frappe import _

BRAND = "Rental Brand"
PART = "Rental Part Preset"

# (brand, Arabic name, [(model, print type)])
BRANDS = [
	(
		"Kyocera",
		"كيوسيرا",
		[
			("TASKalfa 3253ci", "Colour"),
			("TASKalfa 3212i", "Mono"),
			("ECOSYS M2040dn", "Mono"),
			("ECOSYS M5526cdn", "Colour"),
		],
	),
	(
		"Xerox",
		"زيروكس",
		[
			("VersaLink C7025", "Colour"),
			("VersaLink B7030", "Mono"),
			("WorkCentre 3335", "Mono"),
			("AltaLink C8030", "Colour"),
		],
	),
	(
		"Canon",
		"كانون",
		[
			("imageRUNNER 2625i", "Mono"),
			("imageRUNNER ADVANCE C3330i", "Colour"),
			("i-SENSYS MF445dw", "Mono"),
			("imageCLASS MF644Cdw", "Colour"),
		],
	),
	(
		"HP",
		"إتش بي",
		[
			("LaserJet Pro M428fdw", "Mono"),
			("LaserJet Enterprise M507", "Mono"),
			("Color LaserJet Pro M479fdw", "Colour"),
			("Color LaserJet Enterprise M555", "Colour"),
		],
	),
	(
		"Ricoh",
		"ريكو",
		[("IM 2500", "Mono"), ("IM C2500", "Colour"), ("MP 305+", "Mono"), ("MP C3004", "Colour")],
	),
	("Sharp", "شارب", [("MX-3071", "Colour"), ("MX-M3571", "Mono"), ("AR-6020", "Mono")]),
	(
		"Konica Minolta",
		"كونيكا مينولتا",
		[("bizhub C300i", "Colour"), ("bizhub 367", "Mono"), ("bizhub 227", "Mono")],
	),
	("Brother", "برذر", [("HL-L6400DW", "Mono"), ("MFC-L8900CDW", "Colour"), ("DCP-L5500DN", "Mono")]),
	("Epson", "إبسون", [("WorkForce Pro WF-C5790", "Colour"), ("EcoTank L15160", "Colour")]),
	("Toshiba", "توشيبا", [("e-STUDIO 2508A", "Mono"), ("e-STUDIO 3515AC", "Colour")]),
	("Lexmark", "ليكس مارك", [("MS622de", "Mono"), ("CX622ade", "Colour")]),
	("Samsung", "سامسونج", [("Xpress M4070FR", "Mono"), ("Xpress C1860FW", "Colour")]),
	("OKI", "أوكي", [("B432dn", "Mono"), ("C834dnw", "Colour")]),
	("Pantum", "بانتوم", [("M7100DW", "Mono"), ("CM8000DN", "Colour")]),
	("Panasonic", "باناسونيك", []),
	("Develop", "ديفيلوب", []),
]

# (part, Arabic, category, print type, colour)
PARTS = [
	("Black toner", "حبر تونر أسود", "Toner", "Both", "Black"),
	("Cyan toner", "حبر تونر سماوي", "Toner", "Colour", "Cyan"),
	("Magenta toner", "حبر تونر أرجواني", "Toner", "Colour", "Magenta"),
	("Yellow toner", "حبر تونر أصفر", "Toner", "Colour", "Yellow"),
	("Black ink bottle", "زجاجة حبر أسود", "Ink", "Both", "Black"),
	("Drum unit", "وحدة درام", "Drum", "Both", ""),
	("Colour drum unit", "وحدة درام ملونة", "Drum", "Colour", ""),
	("Developer unit", "وحدة ديفيلوبر", "Developer", "Both", ""),
	("Fuser unit", "وحدة فيوزر", "Fuser", "Both", ""),
	("Pick-up roller", "رولر سحب الورق", "Roller", "Both", ""),
	("Separation roller", "رولر فصل", "Roller", "Both", ""),
	("Transfer belt", "سير نقل", "Belt", "Colour", ""),
	("Transfer roller", "رولر نقل", "Roller", "Both", ""),
	("Waste toner container", "علبة مخلفات الحبر", "Waste container", "Both", ""),
	("Maintenance kit", "طقم صيانة", "Maintenance kit", "Both", ""),
]


def install_catalogue(force: bool = False) -> dict:
	"""Load the brands, models and parts that are missing. Never changes or removes what is there."""
	added = {"brands": 0, "parts": 0}
	if not force and frappe.db.exists(BRAND, {"is_preset": 1}):
		return added
	for name, ar, models in BRANDS:
		if frappe.db.exists(BRAND, name):
			continue
		frappe.get_doc(
			{
				"doctype": BRAND,
				"brand_name": name,
				"brand_name_ar": ar,
				"is_preset": 1,
				"models": [{"model_name": m, "print_type": t} for m, t in models],
			}
		).insert(ignore_permissions=True)  # catalogue loaded by the installer
		added["brands"] += 1
	for name, ar, category, print_type, colour in PARTS:
		if frappe.db.exists(PART, name):
			continue
		frappe.get_doc(
			{
				"doctype": PART,
				"part_name": name,
				"part_name_ar": ar,
				"category": category,
				"print_type": print_type,
				"colour_channel": colour,
				"is_preset": 1,
			}
		).insert(ignore_permissions=True)  # catalogue loaded by the installer
		added["parts"] += 1
	return added


def brands() -> list[dict]:
	out = frappe.get_all(
		BRAND, fields=["name", "brand_name", "brand_name_ar", "category", "is_preset"], order_by="brand_name"
	)
	for b in out:
		b["models"] = frappe.get_all(
			"Rental Brand Model",
			filters={"parent": b.name, "parenttype": BRAND},
			fields=["model_name", "print_type"],
			order_by="idx",
		)
	return out


def add_brand(brand_name: str, brand_name_ar: str | None = None, models: list | None = None) -> str:
	"""A brand of your own (permission checked), with optional models [{model_name, print_type}]."""
	brand_name = (brand_name or "").strip()
	if not brand_name:
		frappe.throw(_("Enter the brand name"))
	if frappe.db.exists(BRAND, brand_name):
		frappe.throw(_("Brand {0} exists already").format(brand_name))
	doc = frappe.get_doc(
		{
			"doctype": BRAND,
			"brand_name": brand_name,
			"brand_name_ar": brand_name_ar,
			"models": [
				{"model_name": (m.get("model_name") or "").strip(), "print_type": m.get("print_type") or None}
				for m in (models or [])
				if (m.get("model_name") or "").strip()
			],
		}
	)
	doc.insert()
	return doc.name


def add_model(brand: str, model_name: str, print_type: str | None = None) -> None:
	doc = frappe.get_doc(BRAND, brand)
	model_name = (model_name or "").strip()
	if not model_name:
		frappe.throw(_("Enter the model name"))
	if any(m.model_name.lower() == model_name.lower() for m in doc.models):
		frappe.throw(_("{0} has {1} already").format(brand, model_name))
	doc.append("models", {"model_name": model_name, "print_type": print_type or None})
	doc.save()


def fill_unit_from_model(unit) -> None:
	"""Rental Unit validate: a model of the brand fills the print type, and an unknown print type stays empty."""
	if unit.get("print_type") or not (unit.get("brand") and unit.get("model_name")):
		return
	unit.print_type = (
		frappe.db.get_value(
			"Rental Brand Model",
			{"parent": unit.brand, "parenttype": BRAND, "model_name": unit.model_name},
			"print_type",
		)
		or None
	)


def parts(print_type: str | None = None, mapped: str | None = None) -> list[dict]:
	filters = {}
	if print_type in ("Mono", "Colour"):
		filters["print_type"] = ["in", ["Both", print_type]]
	rows = frappe.get_all(
		PART,
		filters=filters,
		fields=[
			"name",
			"part_name",
			"part_name_ar",
			"category",
			"print_type",
			"colour_channel",
			"brand",
			"model_name",
			"item_code",
		],
		order_by="category, part_name",
	)
	if mapped == "yes":
		rows = [r for r in rows if r.item_code]
	elif mapped == "no":
		rows = [r for r in rows if not r.item_code]
	return rows


def map_part(part: str, item_code: str | None) -> dict:
	"""Point a part at an ERPNext Item (or clear it). The Item must be a stock Item."""
	doc = frappe.get_doc(PART, part)
	if item_code:
		if not frappe.db.exists("Item", item_code):
			frappe.throw(_("Item {0} does not exist").format(item_code))
		if not frappe.db.get_value("Item", item_code, "is_stock_item"):
			frappe.throw(_("{0} is not a stock item").format(item_code))
		frappe.db.set_value("Item", item_code, "rental_spare_part", 1)
	doc.item_code = item_code or None
	doc.save()
	return {"part": part, "item_code": doc.item_code}


def create_item(part: str) -> str:
	"""Make a stock Item for the part and map it. Safe to run twice: a mapped part keeps its Item."""
	from frappe_rental.services.core.rental_item import _item_group, _stock_uom

	doc = frappe.get_doc(PART, part)
	frappe.has_permission(PART, "write", doc, throw=True)
	if doc.item_code:
		return doc.item_code
	code = doc.part_name if not doc.brand else f"{doc.brand} {doc.part_name}"
	if doc.model_name:
		code = f"{code} {doc.model_name}"
	if not frappe.db.exists("Item", code):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": code,
				"item_group": _item_group(),
				"stock_uom": _stock_uom(),
				"is_stock_item": 1,
				"is_sales_item": 1,
				"rental_spare_part": 1,
			}
		).insert(ignore_permissions=True)  # Item made on the request of a permitted user
	doc.item_code = code
	doc.save()
	return code


def parts_for_unit(unit: str) -> list[dict]:
	"""Mapped parts that fit the machine: its print type, and its brand and model when a part names them."""
	facts = frappe.db.get_value("Rental Unit", unit, ["print_type", "brand", "model_name"], as_dict=True)
	if not facts:
		frappe.throw(_("Unit {0} not found").format(unit), frappe.DoesNotExistError)
	out = []
	for p in parts(facts.print_type, mapped="yes"):
		if p.brand and p.brand != facts.brand:
			continue
		if p.model_name and p.model_name != facts.model_name:
			continue
		out.append(p)
	return out
