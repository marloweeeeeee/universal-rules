#!/bin/bash
set -euo pipefail
mkdir -p .cache
curl -fsSL --retry 3 https://github.com/MetaCubeX/mihomo/releases/download/v1.19.36/mihomo-linux-amd64-compatible-v1.19.36.gz -o .cache/m.gz
echo 'fd5dffb1d8b3a9428fc63b42dc31c7620165cb46a76e0fe313eb1d41ef4d0f69  .cache/m.gz' | sha256sum -c
gzip -dc .cache/m.gz >.cache/mihomo
chmod +x .cache/mihomo

# SagerNet release digest, verified against GitHub on initial integration.
version=1.12.12
asset=sing-box-$version-linux-amd64.tar.gz
curl -fsSL --retry 3 "https://github.com/SagerNet/sing-box/releases/download/v$version/$asset" -o .cache/sb.tgz
echo '7c103cb2f9a7dc54cb82962043596718ed27989a478d6405f0939a9b775f889f  .cache/sb.tgz' | sha256sum -c
tar -xzOf .cache/sb.tgz "sing-box-$version-linux-amd64/sing-box" >.cache/sing-box
chmod +x .cache/sing-box
.cache/sing-box version
