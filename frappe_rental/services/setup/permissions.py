"""Role permission matrix (T09). The single source of truth for desk permissions on our doctypes.

Letters: r=read, w=write, c=create, d=delete, s=submit, x=cancel (submittable doctypes only). Customer and Provider are portal roles and get no desk
rights on master data yet; their portal access arrives with the portal tasks.
"""

PERMS = {"r": "read", "w": "write", "c": "create", "d": "delete", "s": "submit", "x": "cancel"}

MATRIX = {
	"Rental Contract": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
	"Rental Clause": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Terms Template": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Waitlist Entry": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwcd",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
	"Rental Damage Report": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "rw",
	},
	"Rental Handover": {
		"Rental Admin": "rwcdsx",
		"Rental Manager": "rwcsx",
		"Rental Agent": "rwcs",
		"Rental Accountant": "r",
	},
	"Rental Deposit": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "rwc",
	},
	"Rental Billable Event": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwcd",
		"Rental Agent": "rwc",
		"Rental Accountant": "rwc",
	},
	"Rental Event Log": {
		"Rental Admin": "r",
		"Rental Manager": "r",
		"Rental Accountant": "r",
		"System Manager": "rd",
	},
	"Rental Price Change": {
		"Rental Admin": "r",
		"Rental Manager": "r",
		"Rental Accountant": "r",
		"System Manager": "rd",
	},
	"Rental Block": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwcd",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
	"Rental Availability Cache": {
		"Rental Admin": "r",
		"Rental Manager": "r",
		"Rental Agent": "r",
		"Rental Accountant": "r",
		"System Manager": "rwcd",
	},
	"Rental Booking": {
		"Rental Admin": "rwcdsx",
		"Rental Manager": "rwcsx",
		"Rental Agent": "rwcs",
		"Rental Accountant": "r",
	},
	"Rental Dashboard Layout": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwcd",
	},
	"Rental Season": {
		"Rental Admin": "rwcd",
		"Rental Manager": "r",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Rate Card": {
		"Rental Admin": "rwcd",
		"Rental Manager": "r",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Charge": {
		"Rental Admin": "rwcd",
		"Rental Manager": "r",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Deposit Rule": {
		"Rental Admin": "rwcd",
		"Rental Manager": "r",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Discount Rule": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Check In": {
		"Rental Admin": "rwc",
		"Rental Manager": "rwc",
		"Rental Agent": "rw",
		"Rental Accountant": "r",
	},
	"Rental Customer Document": {
		"Rental Admin": "rwc",
		"Rental Manager": "rwc",
		"Rental Agent": "rw",
		"Rental Accountant": "r",
	},
	"Rental Renewal Request": {
		"Rental Admin": "rwc",
		"Rental Manager": "rwc",
		"Rental Agent": "rw",
		"Rental Accountant": "r",
	},
	"Rental Amendment Request": {
		"Rental Admin": "rwc",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
	"Rental Clause Version": {
		"Rental Admin": "rwc",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
	"Rental Occupancy Rule": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Rate Agreement": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Tax Rule": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Package": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Approval Request": {
		"Rental Admin": "rwc",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
	"Rental Cash Session": {
		"Rental Admin": "rwc",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
	"Rental Stay Change": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Booking Message": {
		"Rental Admin": "rwc",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
	"Rental Booking Archive": {
		"Rental Admin": "r",
		"Rental Manager": "r",
	},
	"Rental Automation Rule": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Booking Template": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
	"Rental Cancellation Policy": {
		"Rental Admin": "rwcd",
		"Rental Manager": "r",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Item": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
		"Rental Provider": "r",
	},
	"Rental Location": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Type": {
		"Rental Admin": "rwcd",
		"Rental Manager": "r",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Unit": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "rw",
		"Rental Accountant": "r",
		"Rental Provider": "r",
	},
	"Rental Settings": {
		"System Manager": "rwc",
		"Rental Admin": "rwc",
		"Rental Manager": "r",
		"Rental Accountant": "r",
	},
	"Rental Credit Entry": {
		"Rental Admin": "rwc",
		"Rental Manager": "rwc",
		"Rental Agent": "r",
		"Rental Accountant": "r",
	},
	"Rental Payment Plan": {
		"Rental Admin": "rwcd",
		"Rental Manager": "rwc",
		"Rental Agent": "rwc",
		"Rental Accountant": "r",
	},
}
