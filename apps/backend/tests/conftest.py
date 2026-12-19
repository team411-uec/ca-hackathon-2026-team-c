"""テスト全体で使うフィクスチャと設定。"""

import asyncio
import os
from collections.abc import Iterator

import psycopg
import pytest
from fastapi.testclient import TestClient
from hypothesis import settings
from pydantic import ValidationError

from server.config import get_settings
from server.main import app


class _SelectorEventLoopPolicy(asyncio.DefaultEventLoopPolicy):
    """psycopg の非同期接続は Windows の既定（ProactorEventLoop）で動かないため、
    どの OS でも SelectorEventLoop を使う（Linux・macOS では既定と同じ実装）。

    プラットフォームで分岐すると、Windows 以外では # ty: ignore[deprecated] が
    使われない注釈になり CI が落ちるため、分岐せず常に上書きする。
    """

    def new_event_loop(self) -> asyncio.AbstractEventLoop:
        return asyncio.SelectorEventLoop()


asyncio.set_event_loop_policy(_SelectorEventLoopPolicy())  # ty: ignore[deprecated]

# 性質ベーステスト（Hypothesis）の試行回数。CI では HYPOTHESIS_PROFILE=ci で増やす
settings.register_profile("dev", max_examples=50)
settings.register_profile("ci", max_examples=300, deadline=None)
settings.load_profile(os.getenv("HYPOTHESIS_PROFILE", "dev"))


@pytest.fixture
def client() -> Iterator[TestClient]:
    # psycopg の非同期接続は Windows の既定（ProactorEventLoop）で動かないため、
    # SelectorEventLoop を明示する（SelectorEventLoop は Linux・macOS の既定と同じ実装）
    with TestClient(
        app, backend_options={"loop_factory": asyncio.SelectorEventLoop}
    ) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def database_url() -> str:
    """統合テスト用の DB の URL。設定がないか接続できなければ、そのテストをスキップする。"""
    try:
        url = get_settings().database_url.get_secret_value()
    except ValidationError:
        pytest.skip("DATABASE_URL が設定されていない")
    try:
        with psycopg.connect(url, connect_timeout=2):
            pass
    except psycopg.OperationalError:
        pytest.skip("DB に接続できない（pnpm exec supabase --workdir packages start で起動する）")
    return url


@pytest.fixture(scope="session")
def storage_settings() -> tuple[str, str]:
    """統合テスト用の Supabase Storage の設定。無ければそのテストをスキップする。"""
    try:
        settings_ = get_settings()
    except ValidationError:
        pytest.skip("SUPABASE_URL・SUPABASE_SERVICE_ROLE_KEY が設定されていない")
    if settings_.supabase_service_role_key is None:
        pytest.skip("SUPABASE_SERVICE_ROLE_KEY が設定されていない")
    return str(settings_.supabase_url), settings_.supabase_service_role_key.get_secret_value()
