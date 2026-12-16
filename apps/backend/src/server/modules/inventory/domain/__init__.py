"""inventory のドメイン：dataclass と純粋な関数。標準ライブラリだけを import する。"""

from decimal import Decimal


def calculate_leaf_consumption(cups: int, grams_per_cup: Decimal) -> Decimal:
    """淹れた杯数からリーフの消費量をグラムで計算する。

    Parameters
    ----------
    cups : int
        淹れた杯数。
    grams_per_cup : Decimal
        1杯分の使用量（g）。

    Returns
    -------
    Decimal
        リーフの消費量（g）。

    Raises
    ------
    ValueError
        杯数が1未満、または1杯分の使用量が有限の正数でない場合。
    """
    if cups < 1:
        raise ValueError("cups は1以上にしてください")
    if not grams_per_cup.is_finite() or grams_per_cup <= 0:
        raise ValueError("grams_per_cup は有限の正数にしてください")

    return cups * grams_per_cup
