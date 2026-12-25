#!/bin/bash
set -euo pipefail
mkdir -p .cache
curl -fsSL --retry 3 https://github.com/MetaCubeX/mihomo/releases/download/v1.19.36/mihomo-linux-amd64-compatible-v1.19.36.gz -o .cache/m.gz
echo 'fd5dffb1d8b3a9428fc63b42dc31c7620165cb46a76e0fe313eb1d41ef4d0f69  .cache/m.gz' | sha256sum -c
gzip -dc .cache/m.gz >.cache/mihomo
chmod +x .cache/mihomo
