FROM mcr.microsoft.com/devcontainers/base:ubuntu-24.04

ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
ENV PATH=/opt/devtools/bin:$PATH

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv \
    && python3 -m venv /opt/devtools \
    && /opt/devtools/bin/pip install --no-cache-dir playwright==1.58.0 \
    && /opt/devtools/bin/playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*