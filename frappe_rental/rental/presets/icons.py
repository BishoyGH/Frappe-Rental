"""Icons for preset categories and archetypes (F264). Pure data, no Frappe imports.

Names are Lucide icon names bundled with the app (`frontend/src/lib/presetIcons.js` maps each to a component), so no
external service is needed. A preset may override with an ``icon`` option; otherwise its category icon is used, then
its archetype icon, then ``package``.
"""

DEFAULT_ICON = "package"

CATEGORY_ICONS = {
	"Accommodation": "bed-double",
	"Agriculture": "tractor",
	"Construction": "hard-hat",
	"Events": "party-popper",
	"Fashion": "shirt",
	"Home": "house",
	"Logistics": "truck",
	"Marine and Air": "ship",
	"Media and Tech": "camera",
	"Medical": "stethoscope",
	"Property": "building-2",
	"Services": "wrench",
	"Spaces": "door-open",
	"Sports and Outdoor": "trophy",
	"Vehicles": "car",
	"Tourism": "ship",
	"Education and Kids": "landmark",
	"Community": "hand-helping",
}

ARCHETYPE_ICONS = {
	"gear_day": "package",
	"gear_hour": "clock",
	"vehicle_day": "car",
	"vessel_day": "ship",
	"pooled_day": "layers",
	"batch_week": "calendar-range",
	"room_hour": "door-open",
	"venue_day": "landmark",
	"stay_night": "bed-double",
	"lease_month": "key-round",
	"storage_month": "warehouse",
	"desk_day": "armchair",
	"service_hour": "user-round-cog",
	"service_day": "briefcase",
	"service_use": "hand-helping",
	"subscription_month": "repeat",
}


def icon_for(category: str, archetype: str, override: str | None = None) -> str:
	return override or CATEGORY_ICONS.get(category) or ARCHETYPE_ICONS.get(archetype) or DEFAULT_ICON
