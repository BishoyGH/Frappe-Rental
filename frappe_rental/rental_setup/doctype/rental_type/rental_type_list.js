frappe.listview_settings["Rental Type"] = {
	onload(listview) {
		listview.page.add_inner_button(__("Install Presets"), () => {
			frappe.call({
				method: "frappe_rental.api.setup.install_presets",
				freeze: true,
				callback: (r) => {
					frappe.show_alert({ message: __("Installed: {0}", [(r.message || []).join(", ") || "-"]), indicator: "green" });
					listview.refresh();
				},
			});
		});
		listview.page.add_inner_button(__("Industry Presets"), () => {
			frappe.call({
				method: "frappe_rental.api.setup.industry_catalogue",
				callback: (r) => {
					const { categories, industries } = r.message;
					const d = new frappe.ui.Dialog({
						title: __("Install industry presets"),
						fields: [
							{ fieldname: "category", fieldtype: "Select", label: __("Category"), options: ["", ...categories].join("\n") },
							{ fieldname: "info", fieldtype: "HTML" },
						],
						primary_action_label: __("Install"),
						primary_action(values) {
							frappe.call({
								method: "frappe_rental.api.setup.install_industries",
								args: { category: values.category || null },
								freeze: true,
								callback: (res) => {
									d.hide();
									frappe.show_alert({ message: __("Installed {0} presets", [(res.message || []).length]), indicator: "green" });
									listview.refresh();
								},
							});
						},
					});
					const count = industries.length;
					d.fields_dict.info.$wrapper.html(
						`<p class="text-muted">${__("{0} industries available. Pick a category, or leave it empty to install all. Existing types are never changed.", [count])}</p>`
					);
					d.show();
				},
			});
		});
	},
};
