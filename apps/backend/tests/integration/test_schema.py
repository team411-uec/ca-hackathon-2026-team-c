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


def test_all_er_tables_exist(database_url: str) -> None:
    with psycopg.connect(database_url) as connection:
        rows = connection.execute(
            "select table_name from information_schema.tables where table_schema = 'public'"
        ).fetchall()

    assert {row[0] for row in rows} >= EXPECTED_TABLES


def test_pgvector_extension_is_enabled(database_url: str) -> None:
    with psycopg.connect(database_url) as connection:
        rows = connection.execute(
            "select extname from pg_extension where extname = 'vector'"
        ).fetchall()

    assert len(rows) == 1


def test_tea_images_embedding_is_a_768_dimensional_vector(database_url: str) -> None:
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            "select atttypmod from pg_attribute"
            " join pg_class on pg_attribute.attrelid = pg_class.oid"
            " where pg_class.relname = 'tea_images' and pg_attribute.attname = 'embedding'"
        ).fetchone()

    assert row is not None
    assert row[0] == 768


def test_users_has_is_admin_column(database_url: str) -> None:
    with psycopg.connect(database_url) as connection:
        row = connection.execute(
            "select data_type from information_schema.columns"
            " where table_name = 'users' and column_name = 'is_admin'"
        ).fetchone()

    assert row == ("boolean",)


# teas.form は 'teabag' か 'leaf' 以外を拒否する
def test_teas_rejects_invalid_form(database_url: str) -> None:
    with (
        psycopg.connect(database_url) as connection,
        pytest.raises(psycopg.errors.CheckViolation),
    ):
        connection.execute("insert into teas (name, form) values ('t', 'powder')")


# teas.jan_code は 8 桁か 13 桁の数字以外を拒否する
def test_teas_rejects_invalid_jan_code(database_url: str) -> None:
    with (
        psycopg.connect(database_url) as connection,
        pytest.raises(psycopg.errors.CheckViolation),
    ):
        connection.execute("insert into teas (name, form, jan_code) values ('t', 'leaf', '123')")


# teas.rarity は 1〜3 以外を拒否する
def test_teas_rejects_rarity_out_of_range(database_url: str) -> None:
    with (
        psycopg.connect(database_url) as connection,
        pytest.raises(psycopg.errors.CheckViolation),
    ):
        connection.execute("insert into teas (name, form, rarity) values ('t', 'leaf', 99)")


# teas.body（コク）は 1〜3 以外を拒否する（issue #113）
def test_teas_rejects_body_out_of_range(database_url: str) -> None:
    with (
        psycopg.connect(database_url) as connection,
        pytest.raises(psycopg.errors.CheckViolation),
    ):
        connection.execute("insert into teas (name, form, body) values ('t', 'leaf', 0)")


# teas.astringency（渋み）は 1〜3 以外を拒否する（issue #113）
def test_teas_rejects_astringency_out_of_range(database_url: str) -> None:
    with (
        psycopg.connect(database_url) as connection,
        pytest.raises(psycopg.errors.CheckViolation),
    ):
        connection.execute("insert into teas (name, form, astringency) values ('t', 'leaf', 4)")


# teas.sweetness（甘み）は 1〜3 以外を拒否する（issue #113）
def test_teas_rejects_sweetness_out_of_range(database_url: str) -> None:
    with (
        psycopg.connect(database_url) as connection,
        pytest.raises(psycopg.errors.CheckViolation),
    ):
        connection.execute("insert into teas (name, form, sweetness) values ('t', 'leaf', -1)")


# teas.body・astringency・sweetness は NULL を受け付ける（issue #113の完了条件）
def test_teas_allows_null_body_astringency_sweetness(database_url: str) -> None:
    with psycopg.connect(database_url) as connection:
        connection.execute(
            "insert into teas (name, form, body, astringency, sweetness)"
            " values ('t', 'leaf', NULL, NULL, NULL)"
        )
        connection.rollback()
