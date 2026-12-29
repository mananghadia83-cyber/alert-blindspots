#!/usr/bin/env bash
set -euo pipefail
project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
pinned_commit="$(tr -d '[:space:]' < "$project_root/FINK_FILTERS_COMMIT")"
checkout="$project_root/external/fink-filters"
mkdir -p "$checkout"
git -C "$checkout" init --quiet
git -C "$checkout" fetch --quiet --depth 1 https://github.com/astrolabsoftware/fink-filters "$pinned_commit"
git -C "$checkout" checkout --quiet --detach "$pinned_commit"
echo "fink-filters is at $(git -C "$checkout" rev-parse HEAD)"
