"""AI を使わない仮のおすすめ（docs/api.md の「仮の版」）。

LLM の並べ替え・理由付け（#53）と似ている度合いの計算（#52）ができるまで、
在庫と条件から決まりで候補を選ぶ。標準ライブラリだけを使う。
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

# 在庫からの候補の最大件数
MAX_IN_STOCK = 2
# 開封からの日数を理由に書く境目
LONG_OPENED_DAYS = 30
# 残り杯数を理由に書く境目
FEW_CUPS = 3

MOOD_LABELS = {
    "refreshing": "すっきり",
    "relaxing": "ほっと",
    "energizing": "シャキッ",
    "leisurely": "のんびり",
    "elegant": "華やか",
    "adventurous": "冒険",
}

# 在庫にない候補の種類（商品名は出さない）。理由と淹れ方を添える
_TYPES = {
    "ダージリン": ("マスカットのような香りで、すっきり飲める", "熱湯で3分"),
    "ディンブラ": ("くせが少なく、ほっとひと息つける", "熱湯で3分"),
    "ウバ": ("きりっとした渋みとメントールのような香りで、目が覚める", "熱湯で3分"),
    "キャンディ": ("渋みが少なくまろやかで、のんびり飲める", "熱湯で3分"),
    "アールグレイ": ("ベルガモットの華やかな香りが楽しめる", "熱湯で3分"),
    "ラプサン・スーチョン": ("松の煙でいぶした、ほかにない香りに出会える", "熱湯で3分"),
    "アッサム": ("コクが強く、ミルクに負けない", "熱湯で4分"),
    "ルフナ": ("甘い香りと濃い水色で、ミルクによく合う", "熱湯で4分"),
    "ニルギリ": ("冷やしても濁りにくく、アイスに向く", "熱湯で3分"),
    "キーマン": ("スモーキーで甘い香りが楽しめる", "熱湯で3分"),
}

_MILK_TYPES = ("アッサム", "ウバ", "ルフナ")
_ICED_TYPES = ("ニルギリ", "アールグレイ", "キャンディ")
_MOOD_TYPES = {
    "refreshing": "ダージリン",
    "relaxing": "ディンブラ",
    "energizing": "ウバ",
    "leisurely": "キャンディ",
    "elegant": "アールグレイ",
    "adventurous": "ラプサン・スーチョン",
}
# 条件がないとき・選んだ種類が在庫にあるときに順に試す種類
_ROTATION = (
    "ダージリン",
    "アッサム",
    "ウバ",
    "アールグレイ",
    "ディンブラ",
    "キャンディ",
    "キーマン",
)


class RecommendationOwnerNotFound(LookupError):
    """public.users にユーザーの行がない（GET /me の前）。"""


class RefreshLimitReached(Exception):
    """その日はもう提案し直している。"""


@dataclass(frozen=True)
class StockedLot:
    """おすすめの入力にする在庫1件。残り杯数が分からなければ None。"""

    tea_id: UUID
    tea_name: str
    opened_on: date | None
    remaining_cups: int | None
    brew_temp_c: int | None
    brew_time_sec: int | None


@dataclass(frozen=True)
class Conditions:
    """提案し直すときにユーザーが選ぶ条件。"""

    mood: str
    temperature: str
    milk: str


@dataclass(frozen=True)
class Suggestion:
    """おすすめの候補1件。在庫にない候補は tea_id が None で、name は種類名。"""

    tea_id: UUID | None
    name: str
    in_stock: bool
    reason: str
    drink: str
    brew: str


@dataclass(frozen=True)
class _StockedTea:
    tea_id: UUID
    name: str
    opened_on: date | None
    remaining_cups: int | None
    brew_temp_c: int | None
    brew_time_sec: int | None


def recommend(
    lots: Sequence[StockedLot], today: date, conditions: Conditions | None = None
) -> list[Suggestion]:
    """在庫からの候補（最大2件）と、在庫にない候補（1件）を返す。

    Parameters
    ----------
    lots : Sequence[StockedLot]
        ユーザーの飲み切っていない在庫。
    today : date
        今日（日本時間）。開封からの日数と、条件がないときの種類の入れ替えに使う。
    conditions : Conditions | None
        提案し直すときの条件。今日のおすすめでは None。

    Returns
    -------
    list[Suggestion]
        在庫からの候補を先に、在庫にない候補を最後に並べたもの。
    """
    teas = _merge_by_tea(lots)
    ranked = sorted(
        (tea for tea in teas if tea.remaining_cups != 0), key=lambda tea: _priority(tea, today)
    )
    drink = _drink(conditions)
    iced = conditions is not None and conditions.temperature == "iced"
    mood = "" if conditions is None else f"「{MOOD_LABELS[conditions.mood]}」したい日に。"

    items = [
        Suggestion(
            tea_id=tea.tea_id,
            name=tea.name,
            in_stock=True,
            reason=mood + _stock_reason(tea, today),
            drink=drink,
            brew=_with_ice(_brew(tea.brew_temp_c, tea.brew_time_sec), iced=iced),
        )
        for tea in ranked[:MAX_IN_STOCK]
    ]
    kind = _pick_type([tea.name for tea in teas], today, conditions)
    feature, brew = _TYPES[kind]
    items.append(
        Suggestion(
            tea_id=None,
            name=kind,
            in_stock=False,
            reason=f"{mood}在庫にない{kind}はいかが。{feature}。",
            drink=drink,
            brew=_with_ice(brew, iced=iced),
        )
    )
    return items


def _merge_by_tea(lots: Sequence[StockedLot]) -> list[_StockedTea]:
    """同じ茶葉の在庫を1件にまとめる。残り杯数は合計し、開封日は古いほうを使う。"""
    merged: dict[UUID, _StockedTea] = {}
    for lot in lots:
        current = merged.get(lot.tea_id)
        if current is None:
            merged[lot.tea_id] = _StockedTea(
                tea_id=lot.tea_id,
                name=lot.tea_name,
                opened_on=lot.opened_on,
                remaining_cups=lot.remaining_cups,
                brew_temp_c=lot.brew_temp_c,
                brew_time_sec=lot.brew_time_sec,
            )
            continue
        opened = [day for day in (current.opened_on, lot.opened_on) if day is not None]
        cups = (
            None
            if current.remaining_cups is None or lot.remaining_cups is None
            else current.remaining_cups + lot.remaining_cups
        )
        merged[lot.tea_id] = _StockedTea(
            tea_id=current.tea_id,
            name=current.name,
            opened_on=min(opened) if opened else None,
            remaining_cups=cups,
            brew_temp_c=current.brew_temp_c,
            brew_time_sec=current.brew_time_sec,
        )
    return list(merged.values())


def _priority(tea: _StockedTea, today: date) -> tuple[int, int, int, str]:
    """並べる順の鍵。開封済み（古い順）→ 未開封、同じなら残り杯数が少ない順（不明は最後）。"""
    opened_days = -(today - tea.opened_on).days if tea.opened_on is not None else 1
    unknown = 1 if tea.remaining_cups is None else 0
    return (opened_days, unknown, tea.remaining_cups or 0, tea.name)


def _stock_reason(tea: _StockedTea, today: date) -> str:
    if tea.opened_on is not None and (today - tea.opened_on).days >= LONG_OPENED_DAYS:
        return f"開封から{(today - tea.opened_on).days}日たつので、香りがあるうちに。"
    if tea.remaining_cups is not None and tea.remaining_cups <= FEW_CUPS:
        return f"残り{tea.remaining_cups}杯。最後まで楽しんで。"
    return "在庫から、今日の一杯に。"


def _pick_type(stock_names: Sequence[str], today: date, conditions: Conditions | None) -> str:
    """在庫にない候補の種類を選ぶ。在庫の茶葉名に含まれる種類は避ける。"""
    if conditions is None:
        start = today.toordinal() % len(_ROTATION)
        preferred: tuple[str, ...] = _ROTATION[start:] + _ROTATION[:start]
    elif conditions.milk == "with_milk":
        preferred = _MILK_TYPES
    elif conditions.temperature == "iced":
        preferred = _ICED_TYPES
    else:
        preferred = (_MOOD_TYPES[conditions.mood],)
    for kind in (*preferred, *_ROTATION):
        if not any(kind in name for name in stock_names):
            return kind
    return preferred[0]


def _drink(conditions: Conditions | None) -> str:
    if conditions is None:
        return "ホット・ストレート"
    temperature = "アイス" if conditions.temperature == "iced" else "ホット"
    milk = "ミルクティー" if conditions.milk == "with_milk" else "ストレート"
    return f"{temperature}・{milk}"


def _brew(temp_c: int | None, time_sec: int | None) -> str:
    heat = "熱湯" if temp_c is None else f"{temp_c}℃"
    seconds = 180 if time_sec is None else time_sec
    minutes, rest = divmod(seconds, 60)
    if minutes == 0:
        duration = f"{rest}秒"
    elif rest == 0:
        duration = f"{minutes}分"
    else:
        duration = f"{minutes}分{rest}秒"
    return f"{heat}で{duration}"


def _with_ice(brew: str, *, iced: bool) -> str:
    return f"{brew}。濃いめに淹れて、氷を入れたグラスに注ぐ" if iced else brew
