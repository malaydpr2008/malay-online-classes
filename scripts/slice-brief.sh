#!/usr/bin/env bash
# Print the roadmap section for one slice, so agents read ~20 lines instead of the whole roadmap.
# Usage: scripts/slice-brief.sh 003
set -euo pipefail
num="${1:?usage: slice-brief.sh <NNN>}"
roadmap="$(dirname "$0")/../docs/08-slice-roadmap.md"
awk -v n="### $num " 'index($0, n) == 1 {p=1; print; next} p && /^### / {exit} p' "$roadmap"
