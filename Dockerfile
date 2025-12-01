FROM --platform=$BUILDPLATFORM python:3.13-alpine3.22 AS builder

WORKDIR /usr/local

COPY --from=ghcr.io/astral-sh/uv:0.8.15 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_CACHE_DIR=/root/.cache/uv \
    UV_PROJECT_ENVIRONMENT=/usr/local

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=/usr/local/pyproject.toml \
    --mount=type=bind,source=uv.lock,target=/usr/local/uv.lock \
    uv sync --locked --no-install-project --no-dev


FROM python:3.13-alpine3.22 AS base

# Set the working directory in the container
WORKDIR /app

# Copy the application source code
COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

COPY . .
# The command to run the application will be specified in docker-compose.yml
# This allows the same image to be used for both the api and worker services.
# The default command can be the API server.
CMD ["uvicorn", "mcbom.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
