# Development checks only; deployment acceptance is a separate milestone.
FROM python:3.12.15-slim-bookworm AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false

RUN python -m venv /opt/poetry && \
    /opt/poetry/bin/python -m pip install --no-cache-dir "poetry==2.5.1" && \
    python -m venv /opt/venv

ENV VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:/opt/poetry/bin:${PATH}"

WORKDIR /workspace
COPY pyproject.toml poetry.lock ./
RUN poetry check --lock && \
    poetry install --only main --no-root --no-ansi
COPY src ./src
RUN poetry build --format wheel --no-ansi && \
    python -m pip install --no-cache-dir --no-deps --no-build-isolation dist/*.whl

FROM python:3.12.15-slim-bookworm AS checks

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:${PATH}"

RUN groupadd --gid 10001 checks && \
    useradd --uid 10001 --gid 10001 --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin checks

COPY --from=builder /opt/venv /opt/venv
WORKDIR /workspace
COPY pyproject.toml poetry.lock ./
COPY src ./src
COPY tests ./tests
COPY tools ./tools
COPY docs ./docs
COPY README.md CONTRIBUTING.md AGENTS.md .gitignore ./
COPY Dockerfile .dockerignore compose.yaml ./

USER 10001:10001
CMD ["sh", "-c", "python -m unittest discover -s tests/unit && python -m unittest discover -s tests/spec && python tools/check_m0.py"]
