#!/usr/bin/env bash
set -euo pipefail

binds=()
while [ "$1" != -- ]; do
  case $1 in
    --ro) binds+=(--ro-bind "$(realpath "$2")" "$(realpath -s "$2")");;
    --rw) mkdir -p "$2"; binds+=(--bind "$(realpath "$2")" "$(realpath -s "$2")");;
    *) echo "usage: sandbox.sh [--ro PATH]... [--rw FOLDER]... -- COMMAND..." >&2; exit 2;;
  esac
  shift 2
done
shift
ulimit -s unlimited 2> /dev/null || ulimit -s 65536 2> /dev/null || true
exec bwrap --unshare-all --die-with-parent --new-session --clearenv \
  --setenv PATH /usr/local/bin:/usr/bin:/bin --setenv HOME /tmp --setenv LANG C.UTF-8 \
  --ro-bind /usr /usr --ro-bind-try /etc/alternatives /etc/alternatives --ro-bind-try /etc/ld.so.cache /etc/ld.so.cache \
  --symlink usr/lib /lib --symlink usr/lib64 /lib64 --symlink usr/bin /bin \
  --proc /proc --dev /dev --tmpfs /tmp "${binds[@]}" --dir "$(pwd -P)" --chdir "$(pwd -P)" "$@"
