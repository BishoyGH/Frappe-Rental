// Desk buttons call the same whitelisted methods as the staff app (A021).
frappe.ui.form.on("Rental Booking", {
	refresh(frm) {
		if (frm.is_new()) return;
		const call = (method, label) =>
			frappe.call({ method: `frappe_rental.api.booking.${method}`, args: { name: frm.doc.name }, freeze: true, freeze_message: label })
				.then(() => frm.reload_doc());
		if (frm.doc.docstatus === 0) {
			frm.add_custom_button(__("Hold"), () => call("create_hold", __("Holding...")), __("Rental"));
			frm.add_custom_button(__("Confirm"), () => call("confirm", __("Confirming...")), __("Rental"));
		}
		if (frm.doc.docstatus === 1) {
			frm.add_custom_button(__("Create Invoice"), () => call("make_invoice", __("Invoicing...")), __("Rental"));
		}
	},
});
