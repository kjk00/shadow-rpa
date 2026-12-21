FROM python:3.12.15-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers

RUN python -m venv /opt/poetry && \
    /opt/poetry/bin/python -m pip install --no-cache-dir "poetry==2.5.1" && \
    python -m venv /opt/venv

ENV VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:/opt/poetry/bin:${PATH}"

WORKDIR /workspace
COPY pyproject.toml poetry.lock ./
RUN apt-get -o Acquire::Retries=10 -o Acquire::http::Timeout=30 update && \
    apt-get -o Acquire::Retries=10 -o Acquire::http::Timeout=30 install -y --no-install-recommends libatomic1 && \
    rm -rf /var/lib/apt/lists/* && \
    poetry check --lock && \
    poetry install --with agent --no-root --no-ansi && \
    playwright install --with-deps chromium

RUN groupadd --gid 10001 probe && \
    useradd --uid 10001 --gid 10001 --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin probe && \
    chmod -R a+rX /opt/pw-browsers /opt/venv
USER 10001:10001
