frappe.listview_settings["Rental Type"] = {
	onload(listview) {
		listview.page.add_inner_button(__("Import Starter Setup"), () => {
			frappe.call({
				method: "frappe_rental.services.setup.starters.get_starters",
				callback: (r) => {
					const d = new frappe.ui.Dialog({
						title: __("Import Starter Setup"),
						fields: [
							{
								fieldname: "starter",
								fieldtype: "Select",
								label: __("Starter"),
								reqd: 1,
								options: (r.message || []).map((s) => ({ value: s.name, label: s.title })),
							},
						],
						primary_action_label: __("Import"),
						primary_action(values) {
							frappe.call({
								method: "frappe_rental.services.setup.starters.import_starter",
								args: { name: values.starter },
								freeze: true,
								callback: (res) => {
									d.hide();
									frappe.show_alert({
										message: __("Created: {0}", [(res.message || []).join(", ") || "-"]),
										indicator: "green",
									});
									listview.refresh();
								},
							});
						},
					});
					d.show();
				},
			});
		});
	},
};
