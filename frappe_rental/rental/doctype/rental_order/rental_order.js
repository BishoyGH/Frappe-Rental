// Buttons that move a Rental Order along. Each one calls a method on the document; the server checks
// permission and the state machine, so the buttons only show what the status allows.
frappe.ui.form.on("Rental Order", {
	refresh(frm) {
		if (frm.is_new()) return;
		const run = (method, args, message) =>
			frm.call({ doc: frm.doc, method, args, freeze: true }).then(() => {
				if (message) frappe.show_alert({ message, indicator: "green" });
				frm.reload_doc();
			});
		const add = (label, method, args, group, message) =>
			frm.add_custom_button(__(label), () => run(method, args, message), group && __(group));

		const status = frm.doc.status;
		if (status === "Draft") add("Hold", "hold", {}, "Actions");
		if (status === "Draft" || status === "Hold") frm.add_custom_button(__("Confirm"), () => {
				// A contract type needs the signature first: record it, then confirm.
				frappe.db.get_value("Rental Type", frm.doc.rental_type, "requires_contract").then((r) => {
					if (r.message.requires_contract && !frm.doc.is_signed) {
						frappe.confirm(__("This order needs the customer's signature. Record it now and confirm?"), () =>
							run("sign", {}).then(() => run("confirm", {}, __("Confirmed")))
						);
					} else run("confirm", {}, __("Confirmed"));
				});
			});
		if (!frm.doc.is_signed && !["Completed", "Cancelled"].includes(status)) add("Record Signature", "sign", {}, "Actions");
		if (["Confirmed", "Active"].includes(status)) {
			add("Complete", "complete", {}, "Actions");
			add("Bill Timesheets", "bill_timesheets", {}, "Actions", __("Timesheet charges queued"));
			if (frm.doc.end_datetime && !frm.doc.renewed_to) {
				frm.add_custom_button(__("Renew"), () => run("renew", {}, __("Renewed")), __("Actions"));
			}
		}
		if (["Hold", "Confirmed", "Active"].includes(status)) {
			frm.add_custom_button(
				__("Cancel Order"),
				() =>
					frm.call({ doc: frm.doc, method: "cancellation_preview" }).then((r) => {
						const o = r.message;
						frappe.confirm(
							__("Cancelling keeps {0} and refunds {1}. Continue?", [format_currency(o.kept), format_currency(o.refund)]),
							() => run("cancel_order", {}, __("Cancelled"))
						);
					}),
				__("Actions")
			);
		}
		if (frm.doc.renewed_to) frm.dashboard.add_comment(__("Renewed as {0}", [frm.doc.renewed_to]), "blue", true);
	},
});
