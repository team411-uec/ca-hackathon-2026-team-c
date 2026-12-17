"""商品名・説明文から全体量g・個数を抜き出す純粋関数のテスト（issue #23）。"""

from server.modules.inventory.domain.extract_package_info import extract_package_info


# 商品名に「500g」のような表記があれば、全体量gを抜き出せる
def test_extracts_net_weight_from_name() -> None:
    result = extract_package_info("伊藤園 おーいお茶 緑茶 500g", "")

    assert result.net_weight_g == 500.0


# 商品名に「20個入」のような表記があれば、個数を抜き出せる
def test_extracts_pieces_per_package_from_name() -> None:
    result = extract_package_info("紅茶 ティーバッグ 20個入", "")

    assert result.pieces_per_package == 20


# 商品名に「20包」のような表記でも、個数を抜き出せる
def test_extracts_pieces_per_package_with_hou_suffix() -> None:
    result = extract_package_info("紅茶 ティーバッグ 20包", "")

    assert result.pieces_per_package == 20


# 商品名に「20P」のような表記でも、個数を抜き出せる
def test_extracts_pieces_per_package_with_p_suffix() -> None:
    result = extract_package_info("紅茶 ティーバッグ 20P", "")

    assert result.pieces_per_package == 20


# 商品名には無く、説明文にのみ表記があれば、説明文からも抜き出せる
def test_extracts_from_description_when_name_has_nothing() -> None:
    result = extract_package_info("紅茶 ティーバッグ", "内容量: 500g、20個入")

    assert result.net_weight_g == 500.0
    assert result.pieces_per_package == 20


# 商品名にも説明文にも手がかりが無ければ、両方Noneになる（VLM読み取りへ回す合図）
def test_returns_none_for_both_when_nothing_found() -> None:
    result = extract_package_info("紅茶 ティーバッグ", "おいしい紅茶です")

    assert result.net_weight_g is None
    assert result.pieces_per_package is None


# 「250g×2個」のように重量と個数が両方入っている表記にも対応する
def test_extracts_both_weight_and_pieces_from_combined_notation() -> None:
    result = extract_package_info("紅茶 リーフ 250g×2個", "")

    assert result.net_weight_g == 250.0
    assert result.pieces_per_package == 2


# 全角数字・全角英字で書かれていても、半角に正規化してから抜き出せる
def test_normalizes_fullwidth_characters_before_extracting() -> None:
    result = extract_package_info("伊藤園 おーいお茶 緑茶 ５００ｇ", "")

    assert result.net_weight_g == 500.0
