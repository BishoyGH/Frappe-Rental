// Native list for Rental Unit: one colour per status, so the list reads like the old catalogue.
frappe.listview_settings["Rental Unit"] = {
	add_fields: ["status", "location", "rental_item"],
	get_indicator(doc) {
		const colours = {
			Available: "green",
			Occupied: "blue",
			Turnaround: "orange",
			Maintenance: "yellow",
			Blocked: "red",
			Retired: "gray",
		};
		return [__(doc.status), colours[doc.status] || "gray", `status,=,${doc.status}`];
	},
};
