"""Mutation testing for the pure service modules (F203).

Changes one operator or constant at a time in a service file, runs the matching tests, and reports the
mutants the tests did not notice (survivors). A surviving mutant means a behaviour no test pins down.

    python scripts/mutation_check.py --target frappe_rental/services/core/pricing.py \\
        --runner "scripts/cloud-bench.sh test 16 --module frappe_rental.tests.test_pricing" \\
        --limit 25 --seed 1 --min-score 70

`--runner` is any command that exits 0 when the tests pass. `--limit` samples that many mutants (seeded, so
a run repeats); `--list` only prints the mutants. The target file is always restored, also on Ctrl-C.
Not part of the pull request checks: the workflow `mutation.yml` runs it monthly and on demand.
Exits 1 when the score (killed / total) is below `--min-score`.
"""

import argparse
import ast
import pathlib
import random
import subprocess
import sys

COMPARE = {
	ast.Lt: ast.LtE,
	ast.LtE: ast.Lt,
	ast.Gt: ast.GtE,
	ast.GtE: ast.Gt,
	ast.Eq: ast.NotEq,
	ast.NotEq: ast.Eq,
}
BINARY = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult}
BOOL = {ast.And: ast.Or, ast.Or: ast.And}


def _docstring_nodes(tree: ast.AST) -> set[int]:
	out = set()
	for node in ast.walk(tree):
		if isinstance(node, ast.Module | ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
			body = node.body
			if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
				out.add(id(body[0].value))
	return out


def sites(tree: ast.AST) -> list[tuple[str, int, int]]:
	"""Every place a mutation can go: (kind, line, index among nodes of that kind in walk order)."""
	skip = _docstring_nodes(tree)
	found = []
	for index, node in enumerate(ast.walk(tree)):
		line = getattr(node, "lineno", 0)
		if isinstance(node, ast.Compare) and type(node.ops[0]) in COMPARE:
			found.append(("compare", line, index))
		elif isinstance(node, ast.BinOp) and type(node.op) in BINARY:
			found.append(("binary", line, index))
		elif isinstance(node, ast.BoolOp):
			found.append(("bool", line, index))
		elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
			found.append(("not", line, index))
		elif (
			isinstance(node, ast.Constant)
			and id(node) not in skip
			and isinstance(node.value, int | float)
			and not isinstance(node.value, bool)
		):
			found.append(("constant", line, index))
	return found


def mutate(source: str, site: tuple[str, int, int]) -> str:
	kind, _line, target = site
	tree = ast.parse(source)
	for index, node in enumerate(ast.walk(tree)):
		if index != target:
			continue
		if kind == "compare":
			node.ops[0] = COMPARE[type(node.ops[0])]()
		elif kind == "binary":
			node.op = BINARY[type(node.op)]()
		elif kind == "bool":
			node.op = BOOL[type(node.op)]()
		elif kind == "not":
			return ast.unparse(_replace(tree, node, node.operand))
		elif kind == "constant":
			node.value = node.value + 1
		return ast.unparse(tree)
	raise ValueError("site not found")


def _replace(tree: ast.AST, old: ast.AST, new: ast.AST) -> ast.AST:
	for parent in ast.walk(tree):
		for field, value in ast.iter_fields(parent):
			if value is old:
				setattr(parent, field, new)
			elif isinstance(value, list):
				for i, item in enumerate(value):
					if item is old:
						value[i] = new
	return tree


def passes(runner: str) -> bool:
	return subprocess.run(runner, shell=True, capture_output=True, text=True).returncode == 0


def main(argv=None) -> int:
	ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
	ap.add_argument("--target", required=True, help="service file to mutate")
	ap.add_argument("--runner", help="command that exits 0 when the tests pass")
	ap.add_argument("--limit", type=int, default=25)
	ap.add_argument("--seed", type=int, default=1)
	ap.add_argument("--min-score", type=float, default=0.0, help="percent of mutants that must be killed")
	ap.add_argument("--list", action="store_true", help="print the mutants and stop")
	args = ap.parse_args(argv)

	path = pathlib.Path(args.target)
	original = path.read_text()
	baseline = ast.unparse(ast.parse(original))
	all_sites = sites(ast.parse(original))
	chosen = sorted(
		random.Random(args.seed).sample(all_sites, min(args.limit, len(all_sites))), key=lambda s: s[1]
	)
	if args.list:
		for kind, line, _ in chosen:
			print(f"{path}:{line} {kind}")
		print(f"{len(chosen)} of {len(all_sites)} mutants")
		return 0
	if not args.runner:
		ap.error("--runner is required unless --list")
	if not passes(args.runner):
		print("The tests fail before any change; fix them first.", file=sys.stderr)
		return 2
	survivors = []
	try:
		for site in chosen:
			mutant = mutate(original, site)
			if mutant == baseline:
				continue
			path.write_text(mutant)
			if passes(args.runner):
				survivors.append(site)
				print(f"SURVIVED {path}:{site[1]} {site[0]}")
			else:
				print(f"killed   {path}:{site[1]} {site[0]}")
	finally:
		path.write_text(original)
	total = len(chosen)
	score = 100.0 * (total - len(survivors)) / total if total else 100.0
	print(f"mutation score {score:.0f}% ({total - len(survivors)} of {total} killed)")
	return 1 if score < args.min_score else 0


if __name__ == "__main__":
	sys.exit(main())
