# FastAPI を Cloudflare Containers で動かすイメージ（docs/architecture.md の「デプロイ」）
# Cloudflare Containers は linux/amd64 だけを動かす

FROM ghcr.io/astral-sh/uv:0.13-python3.14-trixie-slim AS build
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
# 依存だけを先に入れて、ソースを変えたときにキャッシュを使えるようにする
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project
COPY README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

# 実行用のイメージには uv もソースも入れず、仮想環境だけを持ってくる
FROM python:3.14-slim-trixie
RUN useradd --create-home app
COPY --from=build --chown=app:app /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER app
EXPOSE 8000
# Worker（apps/worker）が X-Forwarded-Proto・X-Forwarded-For を上書きしてから渡すので、それを信用する
# Worker は https を http に変えてコンテナに渡すため、これがないとリダイレクト先などが http になる
CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
