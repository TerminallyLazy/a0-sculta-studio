#!/bin/sh
set -eu
mkdir -p /opt/sculta /var/lib/a0-worker
rm -f /var/lib/a0-worker/ready.json /var/lib/a0-worker/response.json
fingerprint=$(sha256sum /plugin/sandbox/package-lock.json | cut -d ' ' -f 1)
if [ ! -f /opt/sculta/installed ] || [ "$(cat /opt/sculta/installed)" != "$fingerprint" ]; then
    cp /plugin/sandbox/package.json /plugin/sandbox/package-lock.json /opt/sculta/
    cd /opt/sculta
    npm ci --ignore-scripts --no-audit --no-fund > /var/lib/a0-worker/install.log 2>&1
    printf '%s' "$fingerprint" > /opt/sculta/installed
fi
exec node --max-old-space-size=512 /plugin/sandbox/worker.mjs
