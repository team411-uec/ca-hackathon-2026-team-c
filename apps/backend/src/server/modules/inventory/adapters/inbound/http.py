"""inventory の HTTP の入口。

api.md の「登録」「在庫」「淹れる」と、/admin/tips、/internal/jobs/stock-alerts。
"""

from typing import Annotated, Protocol

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status

from server.modules.inventory.domain.registration_analysis import RegistrationAnalysis
from server.modules.inventory.ports import InventoryAdapters


def get_adapters(request: Request) -> InventoryAdapters:
    """main.py が組み立てたアダプタの一式を取り出す。"""
    adapters: InventoryAdapters = request.app.state.inventory
    return adapters


Adapters = Annotated[InventoryAdapters, Depends(get_adapters)]

router = APIRouter(prefix="/v1", tags=["inventory"])


class RegistrationAnalyzer(Protocol):
    """リクエストの利用者と依存先が設定済みの写真登録解析。"""

    async def __call__(self, *, photo: bytes, jan_code: str | None) -> RegistrationAnalysis: ...


def get_registration_analyzer() -> RegistrationAnalyzer:
    """認証済みリクエストの写真登録解析を取得する。

    Raises
    ------
    HTTPException
        写真登録解析の依存先が利用できない場合。
    """
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Registration analysis is unavailable",
    )


@router.post("/registrations/analyze")
async def analyze_registration_endpoint(
    photo: Annotated[UploadFile, File()],
    analyze: Annotated[RegistrationAnalyzer, Depends(get_registration_analyzer)],
    jan_code: Annotated[str | None, Form()] = None,
) -> dict[str, object]:
    """写真と任意の JAN コードの解析結果を JSON で返す。

    Parameters
    ----------
    photo : UploadFile
        登録用に撮影した画像。
    analyze : RegistrationAnalyzer
        このリクエストの写真登録解析。
    jan_code : str or None
        写真と一緒に送られた JAN コード。

    Returns
    -------
    dict[str, object]
        写真 URL、一致した茶葉 ID、類似候補と新規登録用の下書き。
    """
    result = await analyze(photo=await photo.read(), jan_code=jan_code)
    return {
        "photo_url": result.photo_url,
        "matched_tea_id": result.matched_tea_id,
        "similar_teas": [{"tea_id": tea.tea_id, "score": tea.score} for tea in result.similar_teas],
        "draft": result.draft,
    }
