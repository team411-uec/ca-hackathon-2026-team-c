"""商品名と説明文からパッケージの内容量を読み取る。"""

import re
import unicodedata
from decimal import Decimal

_KANJI_DIGITS = {digit: value for value, digit in enumerate("〇一二三四五六七八九")}
_KANJI_DIGITS["零"] = 0
_KANJI_PLACES = {"十": 10, "百": 100, "千": 1000}
_KANJI_NUMBER = r"[〇零一二三四五六七八九十百千]+"
_NUMBER_START = r"(?<![0-9.,〇零一二三四五六七八九十百千万億兆])"
_WEIGHT = re.compile(
    rf"{_NUMBER_START}([0-9]+(?:\.[0-9]+)?|{_KANJI_NUMBER})\s*"
    r"(キログラム|グラム|(?:kg|g)(?![a-z0-9_]))",
    re.IGNORECASE,
)
_COUNT = re.compile(rf"{_NUMBER_START}([0-9]+|{_KANJI_NUMBER})\s*(?:ティーバッグ|袋|個|包|入)")
_PER_ITEM_PREFIX = re.compile(r"[1一]\s*(?:袋|個|包|杯)\s*(?:あたり|当たり)\s*[：:]?\s*$")
_MULTIPLIER_BEFORE = re.compile(r"[0-9〇零一二三四五六七八九十百千]\s*[×x*]\s*$", re.IGNORECASE)
_MULTIPLIER_AFTER = re.compile(r"\s*[×x*]\s*[0-9〇零一二三四五六七八九十百千]", re.IGNORECASE)


def _read_number(text: str) -> Decimal | None:
    if text[0].isascii():
        return Decimal(text)
    if all(character in _KANJI_DIGITS for character in text):
        return Decimal("".join(str(_KANJI_DIGITS[character]) for character in text))

    total = 0
    digit: int | None = None
    previous_place = 10_000
    for character in text:
        if character in _KANJI_DIGITS:
            if digit is not None:
                return None
            digit = _KANJI_DIGITS[character]
            continue
        place = _KANJI_PLACES[character]
        if place >= previous_place or digit == 0:
            return None
        total += (1 if digit is None else digit) * place
        digit = None
        previous_place = place
    return Decimal(total + (digit or 0))


def extract_package_contents(name: str, description: str) -> tuple[Decimal | None, int | None]:
    """商品テキストから全体量と入数を抜き出す。

    Parameters
    ----------
    name : str
        商品名。
    description : str
        商品の説明文。

    Returns
    -------
    tuple[Decimal | None, int | None]
        全体量のグラム数と入数。値が不明または複数ある項目は None。
    """
    texts = [unicodedata.normalize("NFKC", value) for value in (name, description)]
    weights: set[Decimal] = set()
    counts: set[int] = set()
    for text in texts:
        for match in _COUNT.finditer(text):
            if not text[match.end() :].lstrip().startswith(("あたり", "当たり")):
                count = _read_number(match[1])
                if count is not None and count > 0:
                    counts.add(int(count))
        for match in _WEIGHT.finditer(text):
            before, after = text[: match.start()], text[match.end() :]
            if (
                _PER_ITEM_PREFIX.search(before)
                or _MULTIPLIER_BEFORE.search(before)
                or _MULTIPLIER_AFTER.match(after)
            ):
                continue
            weight = _read_number(match[1])
            if weight is not None and weight > 0:
                weights.add(weight * 1000 if match[2].lower() in {"kg", "キログラム"} else weight)

    total_grams = next(iter(weights)) if len(weights) == 1 else None
    package_count = next(iter(counts)) if len(counts) == 1 else None
    return total_grams, package_count
