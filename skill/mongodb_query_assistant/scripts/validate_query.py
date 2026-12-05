"""Standalone, read-only MongoDB aggregation query validator.

This file has no dependencies beyond the Python standard library, so an AI
agent can run it from a temporary file. It is also imported by the
text2query-agent app, so the hosted app and the marketplace skill share the
same safety rules.

A query is accepted only when it is an aggregation command of the form::

    db.<collection>.aggregate([ ... ])

The validator rejects writes and JavaScript execution, caps the number of
returned documents, and returns a normalized command the caller can execute.

Usage::

    python validate_query.py 'db.movies.aggregate([{"$match": {"year": 2000}}])'
    echo 'db.movies.aggregate([...])' | python validate_query.py --json

Exit codes: 0 = accepted (prints the normalized query), 1 = rejected (prints
the reason on stderr, or in a JSON object when ``--json`` is set).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

MAX_QUERY_CHARS = 20_000
MAX_RESULTS = 100
MAX_STAGES = 20

# Stages and operators that write data or execute JavaScript. Everything else
# in an aggregation pipeline is read-only.
BLOCKED_OPERATORS = frozenset(
    {
        "$out",
        "$merge",
        "$where",
        "$function",
        "$accumulator",
        "$eval",
    }
)

_COMMAND_RE = re.compile(
    r"^db\.(?P<collection>[A-Za-z0-9_\-]+)\.aggregate\s*\(\s*(?P<pipeline>\[.*\])\s*\)\s*;?$",
    re.DOTALL,
)


class QueryRejected(ValueError):
    """Raised when a query is unsafe or malformed."""


def _scan(value: Any, path: str) -> None:
    """Reject blocked operators anywhere in a pipeline stage."""
    if isinstance(value, dict):
        for key, child in value.items():
            if key in BLOCKED_OPERATORS:
                raise QueryRejected(
                    f"'{key}' is not allowed: only read-only aggregations are permitted "
                    f"({path})."
                )
            _scan(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _scan(child, f"{path}[{index}]")


def _positive_int(value: Any, label: str, path: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise QueryRejected(f"'{label}' must be a positive integer ({path}).")
    return value


def _cap(value: Any, maximum: int, path: str) -> None:
    """Clamp every $limit and $sample in the pipeline to ``maximum``."""
    if isinstance(value, dict):
        if "$limit" in value:
            value["$limit"] = min(_positive_int(value["$limit"], "$limit", path), maximum)
        if "$sample" in value:
            sample = value["$sample"]
            if not isinstance(sample, dict) or "size" not in sample:
                raise QueryRejected(f"'$sample' must be an object with a 'size' ({path}).")
            sample["size"] = min(
                _positive_int(sample["size"], "$sample.size", path), maximum
            )
        for key, child in value.items():
            _cap(child, maximum, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _cap(child, maximum, f"{path}[{index}]")


def validate_query(query: str, *, max_results: int = MAX_RESULTS) -> str:
    """Validate and normalize a MongoDB aggregation command.

    Args:
        query: The full ``db.<collection>.aggregate([...])`` command.
        max_results: Upper bound for ``$limit`` and ``$sample`` sizes.

    Returns:
        A normalized, read-only command string with a result cap applied.

    Raises:
        QueryRejected: If the query is malformed, writes data, or runs code.
    """
    if not isinstance(query, str):
        raise QueryRejected("Query must be a string.")
    if not isinstance(max_results, int) or isinstance(max_results, bool) or max_results < 1:
        raise QueryRejected("max_results must be a positive integer.")

    query = query.strip()
    if not query:
        raise QueryRejected("Query is empty.")
    if len(query) > MAX_QUERY_CHARS:
        raise QueryRejected(f"Query is too large (limit {MAX_QUERY_CHARS} characters).")

    match = _COMMAND_RE.match(query)
    if match is None:
        raise QueryRejected(
            "Only aggregation commands of the form 'db.<collection>.aggregate([...])' "
            "are allowed."
        )

    collection = match.group("collection")
    try:
        pipeline = json.loads(match.group("pipeline"))
    except json.JSONDecodeError as exc:
        raise QueryRejected(f"Pipeline is not valid JSON: {exc.msg}.") from exc

    if not isinstance(pipeline, list):
        raise QueryRejected("Pipeline must be a JSON array of stages.")
    if len(pipeline) > MAX_STAGES:
        raise QueryRejected(f"Pipeline has too many stages (limit {MAX_STAGES}).")

    for index, stage in enumerate(pipeline):
        if not isinstance(stage, dict) or len(stage) != 1:
            raise QueryRejected(f"Stage {index} must be a single-key object.")
        name = next(iter(stage))
        if not isinstance(name, str) or not name.startswith("$"):
            raise QueryRejected(f"Stage {index} has an invalid operator.")
        _scan(stage, f"stage[{index}]")

    _cap(pipeline, max_results, "pipeline")

    if not any("$limit" in stage for stage in pipeline if isinstance(stage, dict)):
        pipeline.append({"$limit": max_results})

    safe = f"db.{collection}.aggregate({json.dumps(pipeline, separators=(',', ':'))})"
    if len(safe) > MAX_QUERY_CHARS:
        raise QueryRejected("Normalized query is too large.")
    return safe


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate a read-only MongoDB aggregation query.")
    parser.add_argument(
        "query",
        nargs="?",
        help="Aggregation command. When omitted, it is read from stdin.",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=MAX_RESULTS,
        help=f"Maximum documents returned (default: {MAX_RESULTS}).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print a JSON object instead of plain text.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    raw = args.query if args.query is not None else sys.stdin.read()
    try:
        safe = validate_query(raw, max_results=args.max_results)
    except QueryRejected as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}))
        else:
            print(f"REJECTED: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"ok": True, "query": safe}))
    else:
        print(safe)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
