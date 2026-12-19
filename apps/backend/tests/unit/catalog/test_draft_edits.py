"""catalog: カメラ登録の確認画面で下書きから直した項目を、tea_edits の形にする（issue #28）。

docs/spec.md「カメラで新しい茶葉を登録するとき、確認画面でユーザーが下書きを直した値は、
そのユーザーによる共有の茶葉情報の編集として扱う」。
"""

from server.modules.catalog.domain.tea import NewTea, draft_edits


def _edits(draft, confirmed):
    return [
        (edit.field_name, edit.old_value, edit.new_value) for edit in draft_edits(draft, confirmed)
    ]


def test_no_edits_when_user_kept_the_draft():
    # 下書きのまま確定したら、編集は残さない。
    draft = {"name": "アールグレイ", "maker": "紅茶店", "form": "teabag"}
    confirmed = NewTea(name="アールグレイ", form="teabag", maker="紅茶店")

    assert _edits(draft, confirmed) == []


def test_changed_text_field_becomes_edit_from_draft_value():
    # 下書きの値を書き換えた項目は、下書きの値から確定した値への編集にする。
    draft = {"name": "アールグレ", "form": "teabag"}
    confirmed = NewTea(name="アールグレイ", form="teabag")

    assert _edits(draft, confirmed) == [("name", "アールグレ", "アールグレイ")]


def test_filled_and_cleared_fields_are_edits():
    # 下書きで空だった項目を埋めた・下書きの値を消した、のどちらも編集にする。
    draft = {"name": "ダージリン", "form": "leaf", "maker": None, "flavor_name": "マスカテル"}
    confirmed = NewTea(name="ダージリン", form="leaf", maker="紅茶店", flavor_name=None)

    assert _edits(draft, confirmed) == [
        ("maker", None, "紅茶店"),
        ("flavor_name", "マスカテル", None),
    ]


def test_numbers_are_compared_by_value_and_stored_as_text():
    # 数の項目は値で比べ（50 と 50.0 は同じ）、変わったら文字列で残す。
    draft = {"name": "アッサム", "form": "leaf", "net_weight_g": 50, "pieces_per_package": 10}
    confirmed = NewTea(name="アッサム", form="leaf", net_weight_g=50.0, pieces_per_package=20)

    assert _edits(draft, confirmed) == [("pieces_per_package", "10", "20")]


def test_fields_missing_from_draft_are_not_edits():
    # 下書きに出てこない項目（AI が扱わない項目）は、入力されていても編集にしない。
    draft = {"name": "ウバ", "form": "leaf"}
    confirmed = NewTea(name="ウバ", form="leaf", origin_country="スリランカ")

    assert _edits(draft, confirmed) == []


def test_unknown_draft_keys_are_ignored():
    # 茶葉にない項目名が下書きに入っていても、編集にしない。
    draft = {"name": "ウバ", "form": "leaf", "confidence": 0.9}
    confirmed = NewTea(name="ウバ", form="leaf")

    assert _edits(draft, confirmed) == []
