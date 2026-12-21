#!/usr/bin/env bash
set -euo pipefail

dir=${1:?provide a new directory for the pinned Rattle checkout}
mkdir "$dir"
cd "$dir"
curl --fail --location --silent --show-error --retry 2 \
  https://github.com/Decryptu/rattle-prebuilt/releases/download/build-3237c1496/rattle-bootstrapped.tar.zst \
  --output rattle.tar.zst
echo "90d6f508b55c08c34d7ed2f948891975eb593b5cfc6d047a7a9200d4191fb03c  rattle.tar.zst" | sha256sum --check -
tar --zstd --extract --file rattle.tar.zst --no-same-owner
echo "f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  rattle/rattle/build/rattle" | sha256sum --check -
