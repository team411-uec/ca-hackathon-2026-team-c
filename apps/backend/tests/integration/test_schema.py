"""DB スキーマが docs/er.md と一致するか（issue #10 の完了条件）。"""

import psycopg
import pytest

pytestmark = pytest.mark.integration

EXPECTED_TABLES = {
    "users",
    "user_preferences",
    "teas",
    "tea_field_sources",
    "tea_edits",
    "user_tea_notes",
    "tea_images",
    "tea_feature_vectors",
    "inventory_lots",
    "brew_logs",
    "brew_log_lots",
    "ratings",
    "tips",
    "ai_usage",
    "recommendation_cache",
    "stock_alerts",
}


@pytest.mark.usefixtures("database_url")
def test_all_er_tables_exist(database_url: str) -> None:
    with psycopg.connect(database_url) as connection:
        rows = connection.execute(
            "select table_name from information_schema.tables where table_schema = 'public'"
        ).fetchall()

    assert {row[0] for row in rows} >= EXPECTED_TABLES


@pytest.mark.usefixtures("database_url")
def test_pgvector_extension_is_enabled(database_url: str) -> None:
    with psycopg.connect(database_url) as connection:
        rows = connection.execute(
            "select extname from pg_extension where extname = 'vector'"
        ).fetchall()

    assert len(rows) == 1


@pytest.mark.usefixtures("database_url")
def test_tea_images_embedding_is_a_768_dimensional_vector(database_url: str) -> None:
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            "select atttypmod from pg_attribute"
            " join pg_class on pg_attribute.attrelid = pg_class.oid"
            " where pg_class.relname = 'tea_images' and pg_attribute.attname = 'embedding'"
        ).fetchone()

    assert row is not None
    assert row[0] == 768


@pytest.mark.usefixtures("database_url")
def test_users_has_is_admin_column(database_url: str) -> None:
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            "select data_type from information_schema.columns"
            " where table_name = 'users' and column_name = 'is_admin'"
        ).fetchone()

    assert row == ("boolean",)
