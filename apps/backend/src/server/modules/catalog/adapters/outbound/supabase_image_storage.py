"""catalog: Supabase Storage への写真の保存・署名付きURL発行（issue #72）。"""

import uuid

import httpx

from server.modules.catalog.ports import ImageStorageError

# 署名付きURLの有効期限。docs/ に定めが無いため、登録解析〜確認画面での
# 利用（写真を撮ってから確定するまで）に十分な長さとして暫定的に決めた値（仮の値）
SIGNED_URL_EXPIRES_IN_SECONDS = 3600


class SupabaseImageStorage:
    def __init__(self, *, base_url: str, service_role_key: str, bucket: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._service_role_key = service_role_key
        self._bucket = bucket

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._service_role_key}",
            "apikey": self._service_role_key,
        }

    async def save(self, photo: bytes, *, content_type: str) -> str:
        path = f"registrations/{uuid.uuid4()}"
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self._base_url}/storage/v1/object/{self._bucket}/{path}",
                    headers={**self._headers(), "Content-Type": content_type},
                    content=photo,
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as error:
                raise ImageStorageError(str(error)) from error
        return path

    async def create_signed_url(self, path: str) -> str:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self._base_url}/storage/v1/object/sign/{self._bucket}/{path}",
                    headers=self._headers(),
                    json={"expiresIn": SIGNED_URL_EXPIRES_IN_SECONDS},
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as error:
                raise ImageStorageError(str(error)) from error

        signed_path = response.json()["signedURL"]
        return f"{self._base_url}/storage/v1{signed_path}"
