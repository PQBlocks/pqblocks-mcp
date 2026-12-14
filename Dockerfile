FROM python:3.13.18-slim-trixie

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
# stdlib-only install: the catalog is bundled, so the server needs no network at runtime
RUN pip install . \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin pqblocks

WORKDIR /
USER 10001
ENTRYPOINT ["pqblocks-mcp"]
