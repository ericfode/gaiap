#!/usr/bin/env bash
set -euo pipefail

[ "${FRESH:-false}" = false ] || exit 0
gh api "repos/$GITHUB_REPOSITORY/actions/artifacts?name=$1&per_page=100" --jq '
  [.artifacts[] | select((.expired | not) and .workflow_run.head_repository_id == .workflow_run.repository_id)]
  | sort_by(.created_at) | last | values | "run=\(.workflow_run.id)"'
