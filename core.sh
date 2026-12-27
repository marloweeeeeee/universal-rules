#!/bin/bash
set -euo pipefail
mkdir -p .cache
curl -fsSL --retry 3 https://github.com/MetaCubeX/mihomo/releases/download/v1.19.36/mihomo-linux-amd64-compatible-v1.19.36.gz -o .cache/m.gz
echo 'fd5dffb1d8b3a9428fc63b42dc31c7620165cb46a76e0fe313eb1d41ef4d0f69  .cache/m.gz' | sha256sum -c
gzip -dc .cache/m.gz >.cache/mihomo
chmod +x .cache/mihomo

# Verify the upstream archive and record its digest before enabling compilation.
version=1.12.12
asset=sing-box-$version-linux-amd64.tar.gz
curl -fsSL --retry 3 "https://github.com/SagerNet/sing-box/releases/download/v$version/$asset" -o .cache/sb.tgz
sha256sum .cache/sb.tgz
curl -fsSL --retry 3 "https://api.github.com/repos/SagerNet/sing-box/releases/tags/v$version" -o .cache/sb-release.json
digest=$(python3 -c 'import json,sys; print(next(a["digest"] for a in json.load(open(".cache/sb-release.json"))["assets"] if a["name"]==sys.argv[1]))' "$asset")
echo "GitHub release digest $digest"
[[ "$digest" =~ ^sha256:[a-f0-9]{64}$ ]]
echo "${digest#sha256:}  .cache/sb.tgz" | sha256sum -c
tar -tzf .cache/sb.tgz | grep '/sing-box$'
