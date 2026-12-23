#!/usr/bin/env bash
set -euo pipefail

version="0.0.19"
digest="1ed9c1a22f26a5de04901a0cd2ac4e5dc86fc74dc1151231d30cc01f88a1b9c8"
target="$HOME/.blood/toolchains/v$version"

if [ ! -x "$target/blood" ]; then
  if [ "$(uname -sm)" != "Linux x86_64" ]; then
    echo "install blood $version from https://github.com/anomalyco/blood" >&2
    exit 1
  fi
  scratch="$(mktemp -d)"
  trap 'rm -rf "$scratch"' EXIT
  curl -fsSL "https://github.com/anomalyco/blood/releases/download/v$version/blood-$version-linux-x86_64.tar.gz" -o "$scratch/blood.tar.gz"
  echo "$digest  $scratch/blood.tar.gz" | sha256sum --check --quiet
  mkdir "$scratch/toolchain"
  tar -xzf "$scratch/blood.tar.gz" -C "$scratch/toolchain"
  mkdir -p "$HOME/.blood/toolchains"
  mv "$scratch/toolchain" "$target"
fi
echo "$target"
