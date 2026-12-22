#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
ecdysis=$(cd "$1" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
shift 2
[ $# -gt 0 ] || set -- lantern every-rule late hour
rm -rf "$ecdysis/gaiap-oracle"
mkdir "$ecdysis/gaiap-oracle"
cp "$here"/oracle/*.ts "$here/rows.sql" "$ecdysis/gaiap-oracle/"
cd "$ecdysis"
for world; do
  bun gaiap-oracle/run.ts "$world" "$out"
done
