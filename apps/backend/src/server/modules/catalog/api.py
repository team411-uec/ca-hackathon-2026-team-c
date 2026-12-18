"""catalog モジュールが他のモジュールに公開する関数。

他のモジュールから import してよいのは、このファイルだけ（import-linter で検査する）。
DB に書き込む関数は、呼び出し元のトランザクションに乗れるよう、
接続（server.shared.db.Connection）を引数で受け取る。
"""

from server.modules.catalog.application.find_similar_teas_by_photo import find_similar_teas_by_photo

__all__ = ["find_similar_teas_by_photo"]
