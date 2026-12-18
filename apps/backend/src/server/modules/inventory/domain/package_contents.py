"""商品名と説明文からパッケージの内容量を読み取る。"""

import re
import unicodedata
from decimal import Decimal

_WEIGHT = re.compile(r"(?<![\d.,])([0-9]+(?:\.[0-9]+)?)\s*(kg|g)\b", re.IGNORECASE | re.ASCII)
_COUNT = re.compile(r"(?<![\d.,])([0-9]+)\s*(?:ティーバッグ|袋|個|包|入)")
_PER_ITEM_WEIGHT = re.compile(
    r"1\s*(?:袋|個|包|杯)\s*(?:あたり|当たり)|[×x*]\s*[0-9]", re.IGNORECASE
)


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
                count = int(match[1])
                if count > 0:
                    counts.add(count)
        if _PER_ITEM_WEIGHT.search(text):
            continue
        for match in _WEIGHT.finditer(text):
            weight = Decimal(match[1])
            if weight > 0:
                weights.add(weight * 1000 if match[2].lower() == "kg" else weight)

    total_grams = next(iter(weights)) if len(weights) == 1 else None
    package_count = next(iter(counts)) if len(counts) == 1 else None
    return total_grams, package_count
