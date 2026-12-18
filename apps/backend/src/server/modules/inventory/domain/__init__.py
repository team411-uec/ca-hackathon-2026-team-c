"""inventory のドメイン：dataclass と純粋な関数。標準ライブラリだけを import する。"""

from .field_sources import FieldSource as FieldSource
from .field_sources import attach_field_sources as attach_field_sources
from .remaining import calculate_remaining_cups as calculate_remaining_cups
from .remaining import calculate_remaining_grams as calculate_remaining_grams
