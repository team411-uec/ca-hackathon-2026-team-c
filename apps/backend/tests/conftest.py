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
