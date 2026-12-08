from frappe_rental.services.setup.setup import create_defaults


def after_migrate():
	"""Runs on every migrate: the same steps, but the costly custom field sync only when its definitions changed."""
	after_install(only_if_changed=True)


def after_install(only_if_changed: bool = False):
	from frappe_rental.services.machines import machines
	from frappe_rental.services.operations import desk_cards, events
	from frappe_rental.services.setup import custom_fields, native_perms, onboarding, print_layouts

	custom_fields.install(only_if_changed=only_if_changed)
	create_defaults()
	native_perms.install()
	events.install_notifications()
	print_layouts.install()
	onboarding.sync()
	machines.install_catalogue()
	desk_cards.sync()


def company_after_insert(doc, method=None):
	"""Create rental accounts and warehouse for companies created after install."""
	from frappe_rental.services.setup.setup import create_company_defaults

	create_company_defaults(doc.name)


def setup_wizard_complete(args=None):
	"""Frappe calls this with the wizard args once setup completes; create anything skipped on a bare site."""
	create_defaults()
