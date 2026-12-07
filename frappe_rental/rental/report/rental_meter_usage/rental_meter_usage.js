frappe.query_reports["Rental Meter Usage"] = {
	filters: [
		{ fieldname: "contract", label: __("Contract"), fieldtype: "Link", options: "Rental Contract" },
		{ fieldname: "unit", label: __("Unit"), fieldtype: "Link", options: "Rental Unit" },
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date" },
	],
};
