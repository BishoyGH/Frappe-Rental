// "Hand over" submits the form, which runs the same service as the staff app (A021).
frappe.ui.form.on("Rental Handover", {
	refresh(frm) {
		if (frm.doc.docstatus !== 0 || frm.is_new()) return;
		frm.add_custom_button(__("Hand over"), () => frm.savesubmit(), __("Rental"));
	},
});
