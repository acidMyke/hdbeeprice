# Copied & modified from https://github.com/astral-sh/uv-docker-example/blob/main/multistage.Dockerfile

FROM ghcr.io/astral-sh/uv:python3.15-trixie-slim AS base-builder

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV UV_PYTHON_DOWNLOADS=0
ENV UV_NO_DEV=1

WORKDIR /app/backend
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=backend/uv.lock,target=uv.lock \
    --mount=type=bind,source=backend/pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project --no-default-groups

# Web builder
FROM base-builder AS web-builder

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=backend/uv.lock,target=uv.lock \
    --mount=type=bind,source=backend/pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project --no-default-groups --group webonly

COPY backend/ . 
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-default-groups --group webonly

WORKDIR /app
COPY web_app/dist ./web_app/dist

FROM base-builder AS worker-builder

COPY backend/ . 
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-default-groups

WORKDIR /app


# Runtimes
FROM python:3.15-slim-trixie AS base-runtime

RUN groupadd --system --gid 999 nonroot
RUN useradd --system --gid 999 --uid 999 --create-home nonroot

ENV PATH="/app/backend/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1

WORKDIR /app/backend

USER nonroot

# Web runtime
FROM base-runtime AS web

COPY --from=web-builder --chown=nonroot:nonroot /app/backend /app/backend
COPY --from=web-builder --chown=nonroot:nonroot /app/web_app/dist /app/web_app/dist

CMD ["uvicorn", "application.server:app", "--host", "0.0.0.0", "--port", "8080"]


# worker runtime
FROM base-runtime AS worker
COPY --from=worker-builder --chown=nonroot:nonroot /app/backend /app/backend

CMD ["python", "-m", "ml.main"]