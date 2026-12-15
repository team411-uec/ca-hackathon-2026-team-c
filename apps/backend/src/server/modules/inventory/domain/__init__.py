"""inventory のドメイン：dataclass と純粋な関数。標準ライブラリだけを import する。"""

from decimal import Decimal


def calculate_remaining_grams(total_grams: Decimal, ratio: Decimal) -> Decimal:
    """リーフの全体量と残りの割合（0〜1）から残量をグラムで求める。"""
    if not total_grams.is_finite() or total_grams < 0:
        raise ValueError("全体量は有限の非負数で指定してください")
    if not ratio.is_finite() or not 0 <= ratio <= 1:
        raise ValueError("残りの割合は0以上1以下で指定してください")

    return total_grams * ratio
