"""catalog モジュールが他のモジュールに公開する関数。

他のモジュールから import してよいのは、このファイルだけ（import-linter で検査する）。
DB に書き込む関数は、呼び出し元のトランザクションに乗れるよう、
接続（server.shared.db.Connection）を引数で受け取る。
出口のアダプタは main.py が組み立てるので、ここでは ports.py の型でだけ受け取る。
"""

from server.modules.catalog.domain.tea import Tea
from server.modules.catalog.ports import ImageStorage, TeaRepository


async def find_tea_by_jan(jan_code: str, teas: TeaRepository) -> Tea | None:
    """JAN コードに一致する共有の茶葉を返す。一致が無ければ None。"""
    return await teas.find_by_jan(jan_code)


async def save_registration_photo(
    photo: bytes, *, content_type: str, image_storage: ImageStorage
) -> str:
    """登録解析で使う写真を非公開の Storage に保存し、署名付きURLを返す。"""
    path = await image_storage.save(photo, content_type=content_type)
    return await image_storage.create_signed_url(path)
