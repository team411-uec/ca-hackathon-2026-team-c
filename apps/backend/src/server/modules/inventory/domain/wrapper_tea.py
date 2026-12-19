from dataclasses import dataclass


@dataclass(frozen=True)
class WrapperTeaDraft:
    """個包装から推定した茶葉情報。判断できない項目は None とする。"""

    name: str | None = None
    maker: str | None = None
    flavor_name: str | None = None
