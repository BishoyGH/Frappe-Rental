// Native list for Rental Order: status colours, the columns that matter, and a shortcut to the booking screen.
frappe.listview_settings["Rental Order"] = {
	add_fields: ["status", "customer_name", "rental_type", "start_datetime", "end_datetime", "grand_total"],
	get_indicator(doc) {
		const colours = {
			Draft: "gray",
			Hold: "orange",
			Confirmed: "blue",
			Active: "green",
			Completed: "light-blue",
			Cancelled: "red",
		};
		return [__(doc.status), colours[doc.status] || "gray", `status,=,${doc.status}`];
	},
	onload(listview) {
		listview.page.add_inner_button(__("New booking"), () => {
			window.location.href = "/rental/book";
		});
	},
};
