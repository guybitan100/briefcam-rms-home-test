# Base images are pinned by digest (Dependabot proposes updates) so a rebuild of
# the same commit cannot silently pick up a different OS layer.
FROM node:22-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS allure_cli
ARG ALLURE_VERSION=3.17.0
RUN npm install -g "allure@${ALLURE_VERSION}" && allure --version

FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
ARG CHROME_VERSION=158.0.8127.88
ARG TARGETARCH
RUN apt-get update && apt-get install -y --no-install-recommends curl unzip ca-certificates fonts-liberation libasound2 libatk-bridge2.0-0 libatk1.0-0 libcups2 libdbus-1-3 libdrm2 libgbm1 libglib2.0-0 libgtk-3-0 libnspr4 libnss3 libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxkbcommon0 libxrandr2 && rm -rf /var/lib/apt/lists/* \
 && case "$TARGETARCH" in amd64) platform=linux64;; arm64) platform=linux-arm64;; *) exit 1;; esac \
 && for binary in chrome chromedriver; do curl -fsSL --retry 3 "https://storage.googleapis.com/chrome-for-testing-public/${CHROME_VERSION}/${platform}/${binary}-${platform}.zip" -o /tmp/browser.zip && unzip -q /tmp/browser.zip -d /opt && rm /tmp/browser.zip; done \
 && ln -s "/opt/chrome-${platform}/chrome" /usr/local/bin/chrome && ln -s "/opt/chromedriver-${platform}/chromedriver" /usr/local/bin/chromedriver
COPY --from=allure_cli /usr/local/bin/node /usr/local/bin/node
# Copy only the Allure CLI and its dependencies: the runtime never needs npm or
# corepack, and leaving them out removes their bundled packages (and CVEs).
COPY --from=allure_cli /usr/local/lib/node_modules/allure /usr/local/lib/node_modules/allure
RUN ln -s /usr/local/lib/node_modules/allure/$(node -p 'const b=require("/usr/local/lib/node_modules/allure/package.json").bin; typeof b === "string" ? b : b.allure') /usr/local/bin/allure && allure --version
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements.txt && useradd -m -u 10001 runner && mkdir /artifacts && chown runner:runner /artifacts
COPY rms rms
COPY tests tests
COPY pytest.ini run.sh allurerc.mjs ./
LABEL org.opencontainers.image.source="https://github.com/guybitan100/briefcam-rms-home-test" \
      org.opencontainers.image.description="Milestone RMS automation runner"
# The Chrome sandbox needs user namespaces that ACI and default Docker seccomp do not
# grant; the container compensates by running as an unprivileged user (UID 10001)
# that cannot write to the application code, only to /artifacts and its home.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 ARTIFACT_DIR=/artifacts HEADLESS=true CHROME_BINARY=/usr/local/bin/chrome CHROMEDRIVER=/usr/local/bin/chromedriver CHROME_NO_SANDBOX=true
USER runner
ENTRYPOINT ["sh", "run.sh"]
