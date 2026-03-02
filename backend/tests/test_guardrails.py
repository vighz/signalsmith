"""Tests for SQL guardrails - no DB or API key required."""
import pytest

from app.services.nl2sql.guardrails import (
    validate_sql,
    ensure_limit,
    sanitize_sql,
    extract_tables,
    SQLValidationError,
    MAX_ROW_LIMIT,
)


class TestValidateSQL:
    def test_valid_select_passes(self):
        sql = "SELECT ticker, close FROM prices WHERE date = '2025-01-01'"
        is_valid, error = validate_sql(sql)
        assert is_valid is True
        assert error is None

    def test_empty_sql_fails(self):
        is_valid, error = validate_sql("")
        assert is_valid is False
        assert error is not None

    def test_non_select_fails(self):
        for stmt in ["INSERT INTO prices VALUES (1)", "UPDATE prices SET close=1", "DELETE FROM prices"]:
            is_valid, error = validate_sql(stmt)
            assert is_valid is False, f"Expected {stmt!r} to fail"

    def test_drop_table_fails(self):
        is_valid, error = validate_sql("DROP TABLE prices")
        assert is_valid is False

    def test_union_injection_fails(self):
        sql = "SELECT * FROM prices UNION SELECT * FROM pg_shadow"
        is_valid, error = validate_sql(sql)
        assert is_valid is False

    def test_sql_comment_injection_fails(self):
        sql = "SELECT * FROM prices -- bypass"
        is_valid, error = validate_sql(sql)
        assert is_valid is False

    def test_unknown_table_fails(self):
        sql = "SELECT * FROM users"
        is_valid, error = validate_sql(sql)
        assert is_valid is False
        assert "users" in error

    def test_allowed_tables_pass(self):
        for table in ["prices", "news_articles"]:
            sql = f"SELECT * FROM {table} LIMIT 10"
            is_valid, error = validate_sql(sql)
            assert is_valid is True, f"Expected {table} to pass, got: {error}"

    def test_multiple_statements_fails(self):
        sql = "SELECT 1; DROP TABLE prices"
        is_valid, error = validate_sql(sql)
        assert is_valid is False


class TestEnsureLimit:
    def test_adds_limit_when_missing(self):
        sql = "SELECT * FROM prices"
        result = ensure_limit(sql)
        assert f"LIMIT {MAX_ROW_LIMIT}" in result

    def test_keeps_existing_limit_within_max(self):
        sql = "SELECT * FROM prices LIMIT 10"
        result = ensure_limit(sql)
        assert "LIMIT 10" in result

    def test_reduces_oversized_limit(self):
        sql = "SELECT * FROM prices LIMIT 5000"
        result = ensure_limit(sql)
        assert f"LIMIT {MAX_ROW_LIMIT}" in result
        assert "LIMIT 5000" not in result

    def test_strips_trailing_semicolon(self):
        sql = "SELECT * FROM prices;"
        result = ensure_limit(sql)
        assert not result.strip().endswith(";")


class TestSanitizeSQL:
    def test_sanitize_valid_sql(self):
        sql = "SELECT ticker, close FROM prices"
        result = sanitize_sql(sql)
        assert result.startswith("SELECT")
        assert f"LIMIT {MAX_ROW_LIMIT}" in result

    def test_sanitize_raises_on_invalid(self):
        with pytest.raises(SQLValidationError):
            sanitize_sql("DROP TABLE prices")

    def test_sanitize_raises_on_update(self):
        with pytest.raises(SQLValidationError):
            sanitize_sql("UPDATE prices SET close = 0")


class TestExtractTables:
    def test_extracts_from_clause(self):
        sql = "SELECT * FROM prices"
        tables = extract_tables(sql)
        assert "prices" in tables

    def test_extracts_join_tables(self):
        sql = "SELECT * FROM prices JOIN news_articles ON prices.ticker = news_articles.id"
        tables = extract_tables(sql)
        assert "prices" in tables
        assert "news_articles" in tables

    def test_handles_subquery(self):
        sql = "SELECT * FROM prices WHERE date = (SELECT MAX(date) FROM prices)"
        tables = extract_tables(sql)
        assert "prices" in tables
