frappe.query_reports["Rental Report Pack"] = {
	filters: [
		{
			fieldname: "report_key",
			label: __("Report"),
			fieldtype: "Autocomplete",
			reqd: 1,
			get_data: () =>
				frappe
					.xcall("frappe_rental.rental.report.rental_report_pack.rental_report_pack.report_options")
					.then((rows) => rows.map((r) => ({ value: r.value, description: r.label }))),
		},
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -29) },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today() },
	],
};
