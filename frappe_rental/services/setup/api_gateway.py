"""Gateway for the public REST API ``frappe_rental.api.v1`` (F148, F149).

``endpoint`` wraps a v1 function: it reads the ``X-Rental-Api-Key`` header, checks the key and its scope
(``api_keys.authenticate``), runs the call as the key's user, and records the operation in ``REGISTRY`` so the
OpenAPI document (``services/setup/openapi.py``) is built from the same code that serves the call. The wrapped
functions are still plain whitelisted methods with ``allow_guest=True``: the key is the credential.
"""

import functools
import inspect

import frappe

from frappe_rental.services.setup import api_keys

REGISTRY: dict[str, dict] = {}


def endpoint(
	scope: str | None, returns: dict, methods: list[str], params: dict | None = None, tag: str = "Rental"
):
	"""Decorator for v1 functions. Put it under ``@frappe.whitelist`` and ``@rate_limit``."""

	if scope is not None and scope not in api_keys.SCOPES:
		raise ValueError(f"Unknown scope {scope}")

	def decorate(fn):
		@functools.wraps(fn)
		def wrapper(*args, **kwargs):
			ident = api_keys.authenticate(frappe.get_request_header(api_keys.HEADER), scope)
			frappe.set_user(ident["user"])
			frappe.local.rental_api_key = ident["name"]
			return fn(*args, **kwargs)

		doc = inspect.getdoc(fn) or fn.__name__
		REGISTRY[fn.__name__] = {
			"name": fn.__name__,
			"scope": scope,
			"returns": returns,
			"methods": list(methods),
			"params": params or {},
			"tag": tag,
			"summary": doc.splitlines()[0],
			"description": doc,
			"signature": inspect.signature(fn),
		}
		return wrapper

	return decorate
