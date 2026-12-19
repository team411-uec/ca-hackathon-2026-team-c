"""淹れる API（#39）の統合テストで使う、DB にテスト用の行を作って片付ける道具。

ローカルの Supabase は全 worktree で共有しているので、ユーザー・茶葉は毎回新しい ID で作り、
テストの終わりに消す。API はリクエストごとに commit するので、ロールバックでは片付かない。
"""

import asyncio
from collections.abc import Generator
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import psycopg
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.main import create_app
from server.shared.auth import get_current_user_id

JST = ZoneInfo("Asia/Tokyo")


def today_jst() -> date:
    """日本時間の今日の日付（開封日に入る値）。"""
    return datetime.now(JST).date()


class BrewDb:
    """テスト用の行を作り、作ったものを覚えておいて最後にまとめて消す。"""

    def __init__(self, connection: psycopg.Connection[Any]) -> None:
        self.connection = connection
        self._user_ids: list[UUID] = []
        self._shared_tea_ids: list[UUID] = []

    def user(self) -> UUID:
        """auth.users と public.users に新しいユーザーを作る。"""
        user_id = uuid4()
        self.connection.execute("INSERT INTO auth.users (id) VALUES (%s)", (user_id,))
        self.connection.execute("INSERT INTO public.users (id) VALUES (%s)", (user_id,))
        self._user_ids.append(user_id)
        return user_id

    def tea(
        self,
        *,
        owner: UUID | None = None,
        form: str = "leaf",
        name: str = "テスト紅茶",
        brew_time_sec: int | None = 180,
        flavor_name: str | None = None,
        origin_country: str | None = None,
        origin_region: str | None = None,
        leaf_g_per_cup: str | None = None,
    ) -> UUID:
        """茶葉を作る。owner が None なら共有の茶葉。"""
        tea_id = uuid4()
        self.connection.execute(
            """
            INSERT INTO teas (id, owner_user_id, name, form, brew_time_sec,
                              flavor_name, origin_country, origin_region, leaf_g_per_cup)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                tea_id,
                owner,
                name,
                form,
                brew_time_sec,
                flavor_name,
                origin_country,
                origin_region,
                None if leaf_g_per_cup is None else Decimal(leaf_g_per_cup),
            ),
        )
        if owner is None:
            self._shared_tea_ids.append(tea_id)
        return tea_id

    def note(self, user_id: UUID, tea_id: UUID, field_name: str, value: str) -> None:
        """自分用メモを1件入れる。"""
        self.connection.execute(
            "INSERT INTO user_tea_notes (user_id, tea_id, field_name, value) "
            "VALUES (%s, %s, %s, %s)",
            (user_id, tea_id, field_name, value),
        )

    def leaf_lot(
        self,
        user_id: UUID,
        tea_id: UUID,
        *,
        remaining_g: str,
        total_g: str = "100",
        grams_per_cup: str | None = "2.5",
        opened_on: date | None = None,
        purchased_on: date | None = None,
        finished: bool = False,
    ) -> UUID:
        """リーフの在庫を作る（量は g）。"""
        lot_id = uuid4()
        self.connection.execute(
            """
            INSERT INTO inventory_lots (id, user_id, tea_id, total_g, remaining_g, grams_per_cup,
                                        opened_on, purchased_on, finished)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                lot_id,
                user_id,
                tea_id,
                Decimal(total_g),
                Decimal(remaining_g),
                None if grams_per_cup is None else Decimal(grams_per_cup),
                opened_on,
                purchased_on,
                finished,
            ),
        )
        return lot_id

    def teabag_lot(
        self,
        user_id: UUID,
        tea_id: UUID,
        *,
        remaining_count: int,
        total_count: int = 10,
        opened_on: date | None = None,
        purchased_on: date | None = None,
        finished: bool = False,
    ) -> UUID:
        """ティーバッグの在庫を作る（量は個数）。"""
        lot_id = uuid4()
        self.connection.execute(
            """
            INSERT INTO inventory_lots (id, user_id, tea_id, total_count, remaining_count,
                                        opened_on, purchased_on, finished)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                lot_id,
                user_id,
                tea_id,
                total_count,
                remaining_count,
                opened_on,
                purchased_on,
                finished,
            ),
        )
        return lot_id

    def lot(self, lot_id: UUID) -> dict[str, Any]:
        """在庫1件の、淹れる・取り消しで変わりうる列を返す。"""
        row = self.connection.execute(
            "SELECT remaining_g, remaining_count, opened_on, finished "
            "FROM inventory_lots WHERE id = %s",
            (lot_id,),
        ).fetchone()
        assert row is not None
        return {
            "remaining_g": row[0],
            "remaining_count": row[1],
            "opened_on": row[2],
            "finished": row[3],
        }

    def set_lot_remaining_count(self, lot_id: UUID, remaining_count: int) -> None:
        """スライダーで残量を直したときと同じように、残り個数を書き換える。"""
        self.connection.execute(
            "UPDATE inventory_lots SET remaining_count = %s WHERE id = %s",
            (remaining_count, lot_id),
        )

    def set_lot_remaining_g(self, lot_id: UUID, remaining_g: str) -> None:
        """スライダーで残量を直したときと同じように、残りの g を書き換える。"""
        self.connection.execute(
            "UPDATE inventory_lots SET remaining_g = %s WHERE id = %s",
            (Decimal(remaining_g), lot_id),
        )

    def delete_lot(self, lot_id: UUID) -> None:
        """在庫を消す（brew_log_lots は on delete cascade で一緒に消える）。"""
        self.connection.execute("DELETE FROM inventory_lots WHERE id = %s", (lot_id,))

    def brews(self, user_id: UUID) -> list[dict[str, Any]]:
        """そのユーザーの淹れた記録を、古い順に返す。"""
        rows = self.connection.execute(
            "SELECT id, tea_id, cups, consumed_g, consumed_count, canceled_at "
            "FROM brew_logs WHERE user_id = %s ORDER BY brewed_at, id",
            (user_id,),
        ).fetchall()
        return [
            {
                "id": row[0],
                "tea_id": row[1],
                "cups": row[2],
                "consumed_g": row[3],
                "consumed_count": row[4],
                "canceled_at": row[5],
            }
            for row in rows
        ]

    def brew_lots(self, brew_id: UUID) -> dict[UUID, tuple[Decimal | None, int | None]]:
        """淹れた記録で減らした在庫ごとの量（g, 個数）を返す。"""
        rows = self.connection.execute(
            "SELECT lot_id, consumed_g, consumed_count FROM brew_log_lots WHERE brew_id = %s",
            (brew_id,),
        ).fetchall()
        return {row[0]: (row[1], row[2]) for row in rows}

    def approved_tips(self) -> dict[UUID, str]:
        """承認済みの tips（id → 本文）。"""
        rows = self.connection.execute("SELECT id, body FROM tips WHERE approved").fetchall()
        return {row[0]: row[1] for row in rows}

    def cleanup(self) -> None:
        """作った行を消す。ユーザーを消せば、本人の在庫・記録・専用の茶葉・メモも消える。"""
        if self._shared_tea_ids:
            self.connection.execute(
                "DELETE FROM teas WHERE id = ANY(%s)", (list(self._shared_tea_ids),)
            )
        if self._user_ids:
            self.connection.execute(
                "DELETE FROM auth.users WHERE id = ANY(%s)", (list(self._user_ids),)
            )


@contextmanager
def open_brew_db(database_url: str) -> Generator[BrewDb]:
    """自動コミットの接続で BrewDb を作り、終わったら片付ける。"""
    with psycopg.connect(database_url, autocommit=True) as connection:
        brew_db = BrewDb(connection)
        try:
            yield brew_db
        finally:
            brew_db.cleanup()


@contextmanager
def open_api(app: FastAPI | None = None) -> Generator[tuple[FastAPI, TestClient]]:
    """本物の組み立て（create_app）と本物の DB で API を動かすクライアントを作る。

    認証だけは、`as_user` で差し替えたユーザー ID を返すようにする。
    サーバー側の例外は 500 として受け取る（トランザクションのテストで使う）。
    """
    test_app = create_app() if app is None else app
    with TestClient(
        test_app,
        backend_options={"loop_factory": asyncio.SelectorEventLoop},
        raise_server_exceptions=False,
    ) as client:
        yield test_app, client


def as_user(app: FastAPI, user_id: UUID) -> None:
    """以降のリクエストを、そのユーザーでログインしている扱いにする。"""
    app.dependency_overrides[get_current_user_id] = lambda: user_id
