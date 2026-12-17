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
        raise ValueError("cups must be at least 1")
    if not grams_per_cup.is_finite() or grams_per_cup <= 0:
        raise ValueError("grams_per_cup must be finite and greater than 0")

    return cups * grams_per_cup
