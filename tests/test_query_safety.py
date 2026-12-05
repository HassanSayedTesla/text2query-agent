"""Tests for the shared read-only MongoDB query validator."""

import pytest

from skill.mongodb_query_assistant.scripts.validate_query import (
    QueryRejected,
    main,
    validate_query,
)


def test_accepts_read_only_pipeline_and_appends_limit() -> None:
    safe = validate_query('db.movies.aggregate([{"$match": {"year": 2010}}])')

    assert safe.startswith("db.movies.aggregate(")
    assert '"$limit":100' in safe.replace(" ", "")


def test_rejects_write_stages() -> None:
    for stage in ('{"$out": "backup"}', '{"$merge": {"into": "backup"}}'):
        with pytest.raises(QueryRejected):
            validate_query(f"db.movies.aggregate([{stage}])")


def test_rejects_javascript_operators() -> None:
    with pytest.raises(QueryRejected):
        validate_query('db.movies.aggregate([{"$match": {"$where": "1==1"}}])')


def test_rejects_blocked_operator_nested_in_facet() -> None:
    with pytest.raises(QueryRejected):
        validate_query('db.movies.aggregate([{"$facet": {"x": [{"$out": "y"}]}}])')


def test_rejects_non_aggregation_commands() -> None:
    with pytest.raises(QueryRejected):
        validate_query("db.movies.find({})")


def test_rejects_invalid_json() -> None:
    with pytest.raises(QueryRejected):
        validate_query("db.movies.aggregate([{ $match: {} }])")


def test_rejects_empty_query() -> None:
    with pytest.raises(QueryRejected):
        validate_query("   ")


def test_clamps_limit_and_sample() -> None:
    limited = validate_query('db.movies.aggregate([{"$limit": 5000}])', max_results=10)
    sampled = validate_query(
        'db.movies.aggregate([{"$sample": {"size": 5000}}])', max_results=10
    )

    assert '"$limit":10' in limited.replace(" ", "")
    assert '"size":10' in sampled.replace(" ", "")


def test_cli_accepts_and_prints_json(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["db.movies.aggregate([])", "--json"])

    assert exit_code == 0
    assert '"ok": true' in capsys.readouterr().out


def test_cli_rejects_with_nonzero_exit(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(['db.movies.aggregate([{"$out": "x"}])', "--json"])

    assert exit_code == 1
    assert '"ok": false' in capsys.readouterr().out
