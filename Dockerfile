FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.10.8 /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY ipfs_node/*.py ./ipfs_node/
CMD ["/app/.venv/bin/python", "-m", "ipfs_node.app"]
