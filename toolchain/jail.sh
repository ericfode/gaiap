#!/usr/bin/env bash
set -euo pipefail

if ! command -v bwrap > /dev/null; then
  sudo apt-get update --quiet --quiet
  sudo apt-get install --yes --quiet --quiet bubblewrap
fi
if [ "$(sysctl --values kernel.apparmor_restrict_unprivileged_userns 2> /dev/null || echo 0)" = 1 ]; then
  sudo sysctl --quiet --write kernel.apparmor_restrict_unprivileged_userns=0
fi
bwrap --unshare-all --ro-bind / / true
