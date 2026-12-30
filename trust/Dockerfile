FROM node:24-bookworm-slim AS omega
WORKDIR /app
COPY package-lock.json package.json ./
RUN npm ci --omit=dev --ignore-scripts --no-fund --no-audit

FROM python:3.13-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TRUST_HOME=/var/lib/specproof
COPY --from=omega /usr/local/bin/node /usr/local/bin/node
COPY --from=omega /app/node_modules /app/node_modules
COPY requirements-lock.txt ./
COPY submission/install.py submission/install.py
RUN apt-get update && apt-get install --no-install-recommends -y libgomp1 libstdc++6 && rm -rf /var/lib/apt/lists/* \
    && PIP_NO_CACHE_DIR=1 python -m submission.install
COPY . ./
RUN python -m trust.build && useradd -m -u 10001 proof && mkdir -p /var/lib/specproof && chown proof /var/lib/specproof
USER proof
EXPOSE 8812
HEALTHCHECK --interval=20s --start-period=45s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8812/readyz',timeout=3)"
CMD ["python","-m","trust.server","--host","0.0.0.0"]
