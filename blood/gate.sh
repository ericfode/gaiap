#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
export PATH="$(bash compiler.sh):$PATH"

if git grep --untracked -nE '(^|[^:"])//' -- '*.blood'; then
  echo "gate: comments are forbidden in blood/" >&2
  exit 1
fi

scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT

blood pkg fetch
blood test
blood check
blood lint
blood build gaiap_program.main -o "$scratch/gaiap"
python3 ../tests/conformance.py "$scratch/gaiap"
python3 ../tests/operations.py "$scratch/gaiap"

if [ -n "${GAIAP_REFERENCE:-}" ]; then
  python3 compare.py "$GAIAP_REFERENCE" "$scratch/gaiap"
else
  echo "gate: set GAIAP_REFERENCE to the Rattle program to compare the two on generated books"
fi
echo "gate ok ($(blood --version))"
