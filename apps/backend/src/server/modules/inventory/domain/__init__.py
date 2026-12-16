"""inventory のドメイン：dataclass と純粋な関数。標準ライブラリだけを import する。"""

from .brew_consumption import calculate_leaf_consumption

__all__ = ["calculate_leaf_consumption"]
