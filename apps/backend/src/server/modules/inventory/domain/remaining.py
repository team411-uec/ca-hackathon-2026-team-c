"""茶葉の残量計算。"""

from decimal import Decimal
from fractions import Fraction


def calculate_remaining_grams(total_grams: Decimal, ratio: Decimal) -> Decimal:
    """リーフの残量をグラムで求める。

    Parameters
    ----------
    total_grams : Decimal
        リーフの全体量（g）。
    ratio : Decimal
        残りの割合（0以上1以下）。

    Returns
    -------
    Decimal
        残量（g）。

    Raises
    ------
    ValueError
        全体量が負、割合が範囲外、またはいずれかの値が有限でない場合。
    """
    if not total_grams.is_finite() or total_grams < 0:
        raise ValueError("全体量は有限の非負数で指定してください")
    if not ratio.is_finite() or not 0 <= ratio <= 1:
        raise ValueError("残りの割合は0以上1以下で指定してください")

    return total_grams * ratio


def calculate_remaining_cups(remaining_grams: Decimal, grams_per_cup: Decimal) -> int:
    """リーフの残量から淹れられる杯数を求める。

    Parameters
    ----------
    remaining_grams : Decimal
        リーフの残量（g）。
    grams_per_cup : Decimal
        1杯分の使用量（g）。

    Returns
    -------
    int
        端数を切り捨てた残り杯数。

    Raises
    ------
    ValueError
        残量が負、1杯分の使用量が0以下、またはいずれかの値が有限でない場合。
    """
    if not remaining_grams.is_finite() or remaining_grams < 0:
        raise ValueError("残量は有限の非負数で指定してください")
    if not grams_per_cup.is_finite() or grams_per_cup <= 0:
        raise ValueError("1杯分の使用量は有限の正数で指定してください")

    return Fraction(remaining_grams) // Fraction(grams_per_cup)
