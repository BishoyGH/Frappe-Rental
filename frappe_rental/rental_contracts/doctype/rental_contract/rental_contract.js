// Desk buttons call the same whitelisted methods as the staff app (A021).
frappe.ui.form.on("Rental Contract", {
	refresh(frm) {
		if (frm.is_new()) return;
		const call = (method, label) =>
			frappe.call({ method: `frappe_rental.api.contract.${method}`, args: { name: frm.doc.name }, freeze: true, freeze_message: label })
				.then(() => frm.reload_doc());
		if (frm.doc.status === "Awaiting Signature" && frm.doc.signed_on) {
			frm.add_custom_button(__("Countersign"), () => call("countersign", __("Countersigning...")), __("Rental"));
		}
		if (["Active", "Ending", "Suspended"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Invoice Due Charges"), () => call("invoice_due", __("Invoicing...")), __("Rental"));
		}
	},
});
