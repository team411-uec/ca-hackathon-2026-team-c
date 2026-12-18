# FastAPI＋SigLIP 2 のイメージ（docs/architecture.md の「デプロイ」、手順は docs/deploy-oci.md）
# 本番は OCI の Ampere A1（linux/arm64）で動かすが、ベースのイメージはどちらもマルチアーキなので
# linux/amd64 でもそのままビルドできる。特定のプラットフォームに依存する設定は入れない

FROM ghcr.io/astral-sh/uv:0.13-python3.14-trixie-slim AS build
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
# 依存だけを先に入れて、ソースを変えたときにキャッシュを使えるようにする
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project
# SigLIP 2 の ONNX（siglip_onnx_infer.py の MODEL_REPO・MODEL_FILE）をビルドのときに取ってきて、
# 起動のたびにダウンロードしないようにする。依存を入れ直さない限りキャッシュが効く
ENV HF_HOME=/app/hf
RUN .venv/bin/python -c "from huggingface_hub import hf_hub_download; hf_hub_download('onnx-community/siglip2-base-patch16-224-ONNX', 'onnx/vision_model_int8.onnx')"
COPY README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-editable

# 実行用のイメージには uv もソースも入れず、仮想環境とモデルだけを持ってくる
FROM python:3.14-slim-trixie
RUN useradd --create-home app
COPY --from=build --chown=app:app /app/.venv /app/.venv
COPY --from=build --chown=app:app /app/hf /app/hf
# HF_HUB_OFFLINE=1 で、hf_hub_download はネットワークに出ずに同梱したモデルを返す
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 HF_HOME=/app/hf HF_HUB_OFFLINE=1
USER app
EXPOSE 8000
# 前に置く Caddy（deploy/Caddyfile）が X-Forwarded-Proto・X-Forwarded-For を付けて渡すので、それを信用する
# 8000 番は compose のネットワークとホストの 127.0.0.1 にしか出さないので、外から偽のヘッダーは届かない
CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
