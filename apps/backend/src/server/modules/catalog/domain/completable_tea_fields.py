"""新規茶葉の登録時にAIで空欄を補える項目（docs/spec.md の「登録する項目」の任意項目）。"""

COMPLETABLE_TEA_FIELDS = (
    "flavor_type",
    "flavor_name",
    "origin_country",
    "origin_region",
    "elevation_m",
    "liquor_color",
    "mouthfeel",
    "rarity",
    "seasonal_flush",
    "has_tips",
    "caffeine_mg",
    "brew_temp_c",
    "brew_time_sec",
    "leaf_g_per_cup",
)
