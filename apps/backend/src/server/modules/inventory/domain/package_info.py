"""商品名・説明文から茶葉のパッケージ情報（全体量g・個数）を抜き出す。"""

import re
import unicodedata
from dataclasses import dataclass

_WEIGHT_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*[gG](?![a-zA-Z])")
_PIECES_PATTERN = re.compile(r"(\d+)\s*(?:個入|個|包|[Pp])(?![a-zA-Z])")


@dataclass(frozen=True)
class PackageInfo:
    net_weight_g: float | None
    pieces_per_package: int | None


def _search_weight(text: str) -> float | None:
    match = _WEIGHT_PATTERN.search(text)
    return float(match.group(1)) if match else None


def _search_pieces(text: str) -> int | None:
    match = _PIECES_PATTERN.search(text)
    return int(match.group(1)) if match else None


def extract_package_info(name: str, description: str) -> PackageInfo:
    """商品名・説明文から全体量g・個数を抜き出す。

    全角の数字・英字は、抜き出す前に半角へ正規化する。

    Parameters
    ----------
    name : str
        商品名。
    description : str
        商品説明文。

    Returns
    -------
    PackageInfo
        抜き出せた全体量g・個数。商品名から抜き出せなければ説明文から抜き出す。
        どちらからも抜き出せなかった項目は None になる
        （呼び出し元が VLM の読み取りに回す合図として扱う）。
    """
    normalized_name = unicodedata.normalize("NFKC", name)
    normalized_description = unicodedata.normalize("NFKC", description)

    net_weight_g = _search_weight(normalized_name)
    if net_weight_g is None:
        net_weight_g = _search_weight(normalized_description)

    pieces_per_package = _search_pieces(normalized_name)
    if pieces_per_package is None:
        pieces_per_package = _search_pieces(normalized_description)

    return PackageInfo(net_weight_g=net_weight_g, pieces_per_package=pieces_per_package)
