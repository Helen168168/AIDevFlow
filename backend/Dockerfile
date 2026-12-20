FROM ghcr.io/astral-sh/uv:python3.12-trixie-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/usr/local

WORKDIR /fba

RUN sed -i 's/deb.debian.org/mirrors.ustc.edu.cn/g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends gcc make python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Keep dependency installation cacheable when application sources change.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-default-groups --group server --no-install-project

COPY . /fba

# Plugin dependencies are source-driven, so install them after copying the project.
RUN --mount=type=cache,target=/root/.cache/uv \
    python -c "from backend.plugin.requirements import install_requirements; install_requirements(None)"

FROM ghcr.io/astral-sh/uv:python3.12-trixie-slim AS runtime

ENV PYTHONUNBUFFERED=1

WORKDIR /fba/backend

RUN sed -i 's/deb.debian.org/mirrors.ustc.edu.cn/g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /var/log/fba

COPY --from=builder /usr/local /usr/local
COPY --from=builder /fba /fba

EXPOSE 8001 8002 8555

CMD ["granian", "main:app", "--interface", "asgi", "--host", "0.0.0.0", "--port", "8001", "--metrics", "--metrics-address", "0.0.0.0", "--metrics-port", "8002", "--workers", "1", "--backlog", "1024", "--workers-kill-timeout", "120", "--backpressure", "2000", "--pid-file", "/var/run/granian.pid", "--log", "--log-level", "debug"]
