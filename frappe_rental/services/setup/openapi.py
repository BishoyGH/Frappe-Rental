"""OpenAPI 3.1 description and TypeScript client for ``api.v1`` (F149).

``build()`` turns the operations registered by ``api_gateway.endpoint`` into an OpenAPI document, so the spec
cannot drift from the code: parameters come from each function's signature, responses from the ``returns``
schema written next to it. ``write_files`` regenerates the two committed artefacts, ``docs/openapi.json`` and
``clients/typescript/rental-api.ts``; a test fails when they are out of date.

Run from the app folder: ``python scripts/gen_openapi.py`` (``--check`` only compares).
"""

import inspect
import json
import pathlib
import types

from frappe_rental import __version__

PREFIX = "/api/method/frappe_rental.api.v1."
DATETIME = r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(\.\d+)?$"
DATE = r"^\d{4}-\d{2}-\d{2}$"
SIMPLE = {
	"string": {"type": "string"},
	"integer": {"type": "integer"},
	"number": {"type": "number"},
	"boolean": {"type": "boolean"},
	"datetime": {"type": "string", "pattern": DATETIME, "description": "YYYY-MM-DD HH:MM:SS"},
	"date": {"type": "string", "pattern": DATE, "description": "YYYY-MM-DD"},
}
ROOT = pathlib.Path(__file__).resolve().parents[3]
SPEC_PATH = ROOT / "docs" / "openapi.json"
CLIENT_PATH = ROOT / "clients" / "typescript" / "rental-api.ts"


def _nullable(sch: dict) -> dict:
	out = dict(sch)
	out["type"] = [out["type"], "null"] if isinstance(out["type"], str) else out["type"] + ["null"]
	return out


def _leaf(spec) -> tuple[dict, bool]:
	"""A type name like ``string?`` or a ready schema. Returns (schema, required)."""
	if isinstance(spec, dict):
		return spec, True
	optional = spec.endswith("?")
	sch = dict(SIMPLE[spec.rstrip("?")])
	return (_nullable(sch) if optional else sch), not optional


def schema(**props) -> dict:
	"""Object schema. ``name="string"`` is required, ``name="string?"`` may be null and absent."""
	properties, required = {}, []
	for key, spec in props.items():
		properties[key], req = _leaf(spec)
		if req:
			required.append(key)
	out = {"type": "object", "properties": properties}
	if required:
		out["required"] = required
	return out


def array(item) -> dict:
	return {"type": "array", "items": _leaf(item)[0]}


def _annotation(ann) -> dict:
	if isinstance(ann, types.UnionType):
		parts = [a for a in ann.__args__ if a is not type(None)]
		schemas = [_annotation(a) for a in parts]
		return schemas[0] if len(schemas) == 1 else {"anyOf": schemas}
	return {str: {"type": "string"}, int: {"type": "integer"}, float: {"type": "number"}}.get(
		ann, {"type": "boolean"} if ann is bool else {"type": "array", "items": {}} if ann is list else {}
	)


def _operation(op: dict) -> dict:
	method = op["methods"][0].lower()
	sig = op["signature"]
	params, body, required = [], {}, []
	for name, p in sig.parameters.items():
		if name == "idempotency_key":
			continue
		sch = op["params"].get(name) or _annotation(p.annotation)
		is_required = p.default is inspect.Parameter.empty
		if method == "get":
			params.append({"name": name, "in": "query", "required": is_required, "schema": sch})
		else:
			body[name] = sch
			if is_required:
				required.append(name)
	if "idempotency_key" in sig.parameters:
		params.append(
			{
				"name": "Idempotency-Key",
				"in": "header",
				"required": False,
				"description": "Repeat a create call safely: the same key returns the first answer for 24 hours.",
				"schema": {"type": "string", "maxLength": 200},
			}
		)
	out = {
		"operationId": op["name"],
		"summary": op["summary"],
		"description": op["description"],
		"tags": [op["tag"]],
		"security": [{"ApiKey": []}],
		"x-scope": op["scope"],
		"parameters": params,
		"responses": {
			"200": {
				"description": "OK",
				"content": {
					"application/json": {
						"schema": {
							"type": "object",
							"properties": {"message": op["returns"]},
							"required": ["message"],
						}
					}
				},
			},
			"401": {"$ref": "#/components/responses/Unauthorized"},
			"403": {"$ref": "#/components/responses/Forbidden"},
			"429": {"$ref": "#/components/responses/TooManyRequests"},
		},
	}
	if method != "get":
		out["requestBody"] = {
			"required": True,
			"content": {
				"application/json": {
					"schema": {"type": "object", "properties": body, "required": required},
				}
			},
		}
	return out


def _error(description: str) -> dict:
	return {
		"description": description,
		"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}},
	}


def build() -> dict:
	from frappe_rental.api import v1  # noqa: F401  registers the operations
	from frappe_rental.services.setup.api_gateway import REGISTRY
	from frappe_rental.services.setup.api_keys import HEADER, SCOPES

	paths = {}
	for name in sorted(REGISTRY):
		op = REGISTRY[name]
		paths[PREFIX + name] = {op["methods"][0].lower(): _operation(op)}
	paths[PREFIX + "openapi_spec"] = {
		"get": {
			"operationId": "openapi_spec",
			"summary": "This document",
			"tags": ["Account"],
			"security": [],
			"responses": {
				"200": {
					"description": "OK",
					"content": {
						"application/json": {
							"schema": {
								"type": "object",
								"properties": {"message": {"type": "object"}},
								"required": ["message"],
							}
						}
					},
				}
			},
		}
	}
	return {
		"openapi": "3.1.0",
		"info": {
			"title": "Frappe Rental API",
			"version": __version__,
			"description": "Check availability, read bookings and create them from another system. "
			"Every call needs an API key made in Rental > API access, sent in the X-Rental-Api-Key header. "
			"Scopes: " + "; ".join(f"{k} ({v})" for k, v in SCOPES.items()) + ".",
		},
		"servers": [{"url": "/"}],
		"security": [{"ApiKey": []}],
		"paths": paths,
		"components": {
			"securitySchemes": {"ApiKey": {"type": "apiKey", "in": "header", "name": HEADER}},
			"schemas": {
				"Error": {
					"type": "object",
					"properties": {"exc_type": {"type": "string"}, "_server_messages": {"type": "string"}},
				}
			},
			"responses": {
				"Unauthorized": _error("Missing, wrong, switched off or expired key"),
				"Forbidden": _error("The key lacks the scope, or its user lacks the permission"),
				"TooManyRequests": _error("The key's per-minute limit is used up"),
			},
		},
	}


# TypeScript client ------------------------------------------------------------------------------------------


def ts_type(sch: dict, indent: str = "") -> str:
	if "anyOf" in sch:
		return " | ".join(ts_type(s, indent) for s in sch["anyOf"])
	kind = sch.get("type")
	if isinstance(kind, list):
		return " | ".join(ts_type({**sch, "type": k}, indent) for k in kind)
	if kind == "string":
		return "string"
	if kind in ("integer", "number"):
		return "number"
	if kind == "boolean":
		return "boolean"
	if kind == "null":
		return "null"
	if kind == "array":
		inner = ts_type(sch.get("items") or {}, indent)
		return f"Array<{inner}>" if "|" in inner else f"{inner}[]"
	if kind == "object":
		props = sch.get("properties") or {}
		if not props:
			return "Record<string, unknown>"
		req = set(sch.get("required", []))
		lines = [
			f"{indent}  {k}{'' if k in req else '?'}: {ts_type(v, indent + '  ')}" for k, v in props.items()
		]
		return "{\n" + ";\n".join(lines) + f";\n{indent}}}"
	return "unknown"


def _pascal(name: str) -> str:
	return "".join(p.capitalize() for p in name.split("_"))


def build_client(spec: dict | None = None) -> str:
	spec = spec or build()
	out = [
		"// Generated from docs/openapi.json by scripts/gen_openapi.py. Do not edit by hand.",
		f"// Frappe Rental API {spec['info']['version']}",
		"",
		"export class RentalApiError extends Error {",
		"  constructor(public status: number, public body: unknown) {",
		"    super(`Rental API answered ${status}`)",
		"  }",
		"}",
		"",
	]
	methods = []
	for item in spec["paths"].values():
		for verb, op in item.items():
			name = op["operationId"]
			resp = op["responses"]["200"]["content"]["application/json"]["schema"]["properties"]["message"]
			out.append(f"export type {_pascal(name)}Result = {ts_type(resp)}")
			query = [p for p in op.get("parameters", []) if p["in"] == "query"]
			body = (op.get("requestBody") or {}).get("content", {}).get("application/json", {}).get("schema")
			fields = []
			for p in query:
				fields.append(f"  {p['name']}{'' if p['required'] else '?'}: {ts_type(p['schema'], '  ')}")
			if body:
				req = set(body.get("required", []))
				for k, v in body["properties"].items():
					fields.append(f"  {k}{'' if k in req else '?'}: {ts_type(v, '  ')}")
			has_idem = any(p["name"] == "Idempotency-Key" for p in op.get("parameters", []))
			if has_idem:
				fields.append("  idempotencyKey?: string")
			args_name = f"{_pascal(name)}Args"
			needs_args = any(not f.split(":")[0].strip().endswith("?") for f in fields)
			if fields:
				out.append(f"export interface {args_name} {{\n" + ";\n".join(fields) + ";\n}")
			out.append("")
			arg = "" if not fields else f"args: {args_name}" if needs_args else f"args: {args_name} = {{}}"
			scope = op.get("x-scope") or "any valid key"
			methods.append(
				f"  /** {op['summary']} (scope: {scope}) */\n"
				f"  {name}({arg}): Promise<{_pascal(name)}Result> {{\n"
				f"    return this.call('{verb.upper()}', '{name}', {'args' if fields else '{}'})\n  }}"
			)
	out += [
		"export class RentalApi {",
		"  constructor(private baseUrl: string, private apiKey?: string, private fetchImpl: typeof fetch = fetch) {}",
		"",
		"  private async call<T>(verb: 'GET' | 'POST', method: string, args: Record<string, unknown>): Promise<T> {",
		f"    const url = new URL(`${{this.baseUrl.replace(/\\/$/, '')}}{PREFIX}${{method}}`)",
		"    const headers: Record<string, string> = { Accept: 'application/json' }",
		f"    if (this.apiKey) headers['{spec['components']['securitySchemes']['ApiKey']['name']}'] = this.apiKey",
		"    const { idempotencyKey, ...rest } = args as Record<string, unknown> & { idempotencyKey?: string }",
		"    if (idempotencyKey) headers['Idempotency-Key'] = idempotencyKey",
		"    let body: string | undefined",
		"    if (verb === 'GET') {",
		"      for (const [k, v] of Object.entries(rest)) if (v !== undefined && v !== null) url.searchParams.set(k, String(v))",
		"    } else {",
		"      headers['Content-Type'] = 'application/json'",
		"      body = JSON.stringify(rest)",
		"    }",
		"    const res = await this.fetchImpl(url.toString(), { method: verb, headers, body })",
		"    const json = await res.json().catch(() => null)",
		"    if (!res.ok) throw new RentalApiError(res.status, json)",
		"    return (json as { message: T }).message",
		"  }",
		"",
		"\n\n".join(methods),
		"}",
		"",
	]
	return "\n".join(out)


def render() -> tuple[str, str]:
	spec = build()
	return json.dumps(spec, indent=2, ensure_ascii=False) + "\n", build_client(spec)


def write_files(check: bool = False) -> bool:
	"""Write (or with ``check`` only compare) the committed files. Returns True when they are current."""
	spec_text, client_text = render()
	current = True
	for path, text in ((SPEC_PATH, spec_text), (CLIENT_PATH, client_text)):
		if not path.exists() or path.read_text() != text:
			current = False
			if not check:
				path.parent.mkdir(parents=True, exist_ok=True)
				path.write_text(text)
	return current
