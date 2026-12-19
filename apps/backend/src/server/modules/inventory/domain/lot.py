"""在庫（inventory_lots）の型と、追加・変更・残り杯数の純粋な関数。"""

from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from server.modules.inventory.domain.remaining import (
    calculate_remaining_cups,
    calculate_remaining_grams,
)


@dataclass(frozen=True)
class Lot:
    """ユーザーの在庫1件。茶葉の名前と形態を一緒に持つ。

    リーフは g の項目（total_g・remaining_g・grams_per_cup）、
    ティーバッグは個数の項目（total_count・remaining_count）を使い、使わない側は None。
    """

    id: UUID
    tea_id: UUID
    tea_name: str
    form: str
    total_g: Decimal | None
    remaining_g: Decimal | None
    grams_per_cup: Decimal | None
    total_count: int | None
    remaining_count: int | None
    container: str | None
    purchased_on: date | None
    opened_on: date | None
    finished: bool
    created_at: datetime


@dataclass(frozen=True)
class NewLot:
    """これから保存する在庫。ID・作成日時・茶葉の名前と形態は保存時に決まる。"""

    tea_id: UUID
    total_g: Decimal | None
    remaining_g: Decimal | None
    grams_per_cup: Decimal | None
    total_count: int | None
    remaining_count: int | None
    container: str | None
    purchased_on: date | None
    opened_on: date | None


@dataclass(frozen=True)
class NewLotRequest:
    """在庫の追加（POST /lots）で受け取る値。

    リーフは total_g・remaining_ratio・grams_per_cup、ティーバッグは count を送る。
    """

    tea_id: UUID
    count: int | None = None
    total_g: Decimal | None = None
    remaining_ratio: Decimal | None = None
    grams_per_cup: Decimal | None = None
    container: str | None = None
    purchased_on: date | None = None
    opened_on: date | None = None


@dataclass(frozen=True)
class LotPatch:
    """在庫の変更（PATCH /lots/{lot_id}）で受け取る値。

    None の項目は変えない。保存容器・開封日は clear_container・clear_opened_on が
    True なら未設定（None）に戻す。
    """

    count: int | None = None
    remaining_ratio: Decimal | None = None
    grams_per_cup: Decimal | None = None
    container: str | None = None
    opened_on: date | None = None
    finished: bool | None = None
    clear_container: bool = False
    clear_opened_on: bool = False


class InvalidLotInput(ValueError):
    """在庫の入力が茶葉の形態と合わない、または必要な値が欠けている。"""


class LotNotFound(Exception):
    """在庫が存在しないか、他人の在庫である。"""


class TeaNotFound(Exception):
    """茶葉が存在しないか、他人専用の茶葉である。"""


def remaining_cups_of(lot: Lot) -> int | None:
    """在庫の残り杯数を求める。

    Parameters
    ----------
    lot : Lot
        対象の在庫。

    Returns
    -------
    int | None
        リーフの残量を1杯分の使用量で割った杯数（端数切り捨て）。
        ティーバッグ、または1杯分の使用量が未設定のリーフは None。
    """
    if lot.form != "leaf" or lot.remaining_g is None or lot.grams_per_cup is None:
        return None
    return calculate_remaining_cups(lot.remaining_g, lot.grams_per_cup)


def _remaining_grams(total_g: Decimal, ratio: Decimal) -> Decimal:
    """全体量と残りの割合から残量(g)を求め、範囲外なら InvalidLotInput にする。"""
    try:
        return calculate_remaining_grams(total_g, ratio)
    except ValueError as error:
        raise InvalidLotInput(str(error)) from error


def build_new_lot(form: str, request: NewLotRequest) -> NewLot:
    """茶葉の形態に合わせて、追加の入力から保存する在庫を作る。

    Parameters
    ----------
    form : str
        茶葉の形態（"leaf" か "teabag"）。
    request : NewLotRequest
        追加の入力。

    Returns
    -------
    NewLot
        リーフは「全体量 × 残りの割合」を残量(g)にしたもの、
        ティーバッグは個数を全体と残りの両方にしたもの。

    Raises
    ------
    InvalidLotInput
        形態に必要な値が欠けている、形態と合わない値がある、または値が範囲外の場合。
    """
    leaf_fields = (request.total_g, request.remaining_ratio, request.grams_per_cup)
    if form == "leaf":
        if request.count is not None:
            raise InvalidLotInput("リーフの茶葉には個数を指定できません")
        total_g, ratio, grams_per_cup = leaf_fields
        if total_g is None or ratio is None or grams_per_cup is None:
            raise InvalidLotInput("リーフは全体量・残りの割合・1杯分の使用量が必要です")
        if total_g <= 0 or grams_per_cup <= 0:
            raise InvalidLotInput("全体量と1杯分の使用量は0より大きい値にしてください")
        return NewLot(
            tea_id=request.tea_id,
            total_g=total_g,
            remaining_g=_remaining_grams(total_g, ratio),
            grams_per_cup=grams_per_cup,
            total_count=None,
            remaining_count=None,
            container=request.container,
            purchased_on=request.purchased_on,
            opened_on=request.opened_on,
        )
    if form == "teabag":
        if any(value is not None for value in leaf_fields):
            raise InvalidLotInput("ティーバッグの茶葉には g の項目を指定できません")
        if request.count is None:
            raise InvalidLotInput("ティーバッグは個数が必要です")
        if request.count < 1:
            raise InvalidLotInput("個数は1以上にしてください")
        return NewLot(
            tea_id=request.tea_id,
            total_g=None,
            remaining_g=None,
            grams_per_cup=None,
            total_count=request.count,
            remaining_count=request.count,
            container=request.container,
            purchased_on=request.purchased_on,
            opened_on=request.opened_on,
        )
    raise InvalidLotInput(f"未知の形態です: {form}")


def apply_lot_patch(lot: Lot, patch: LotPatch) -> Lot:
    """在庫に変更を当てた結果を返す。送っていない項目（None）はそのまま残す。

    Parameters
    ----------
    lot : Lot
        変更前の在庫。
    patch : LotPatch
        変更の入力。

    Returns
    -------
    Lot
        変更後の在庫。リーフの残りの割合は「全体量 × 割合」の残量(g)に直す。
        保存容器・開封日は、消す指定があれば None にする。
        ティーバッグの個数が全体の個数を超えたら、全体の個数も同じ値に増やす。

    Raises
    ------
    InvalidLotInput
        在庫の形態と合わない値がある、値が範囲外、または finished に False を送った場合。
    """
    if patch.finished is False:
        raise InvalidLotInput("飲み切りの取り消しはできません")
    updated = lot
    if lot.form == "leaf":
        if patch.count is not None:
            raise InvalidLotInput("リーフの在庫には個数を指定できません")
        if patch.remaining_ratio is not None:
            if lot.total_g is None:
                raise InvalidLotInput("全体量のないリーフの在庫です")
            updated = replace(
                updated, remaining_g=_remaining_grams(lot.total_g, patch.remaining_ratio)
            )
        if patch.grams_per_cup is not None:
            if patch.grams_per_cup <= 0:
                raise InvalidLotInput("1杯分の使用量は0より大きい値にしてください")
            updated = replace(updated, grams_per_cup=patch.grams_per_cup)
    else:
        if patch.remaining_ratio is not None or patch.grams_per_cup is not None:
            raise InvalidLotInput("ティーバッグの在庫には残りの割合・1杯分の使用量を指定できません")
        if patch.count is not None:
            if patch.count < 0:
                raise InvalidLotInput("個数は0以上にしてください")
            total_count = max(lot.total_count or 0, patch.count)
            updated = replace(updated, remaining_count=patch.count, total_count=total_count)
    if patch.clear_container:
        updated = replace(updated, container=None)
    elif patch.container is not None:
        updated = replace(updated, container=patch.container)
    if patch.clear_opened_on:
        updated = replace(updated, opened_on=None)
    elif patch.opened_on is not None:
        updated = replace(updated, opened_on=patch.opened_on)
    if patch.finished:
        updated = replace(updated, finished=True)
    return updated
