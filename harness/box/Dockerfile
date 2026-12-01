FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        curl \
        git \
        jq \
        ripgrep \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m -s /bin/bash agent

WORKDIR /workspace
USER agent
