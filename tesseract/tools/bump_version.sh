#!/usr/bin/env bash
# Point the lab's scripts and workflows at a new Tesseract release.
#   tools/bump_version.sh 5.5.5 5.5.6
# Rewrites the old version string and install prefix (/opt/tess555 -> /opt/tess556, tess555-* cache keys) in the
# workflows and in the run scripts only (.github/workflows, bench/**/*.{py,sh,js,yml}, tools/**). Results, READMEs and
# anything under results*/ are never touched. Keep the previous version's results: move bench/<test>/results to
# bench/<test>/results-<old>/ before re-running, then run the tests and compare.
set -euo pipefail
OLD=${1:?old version, e.g. 5.5.5}; NEW=${2:?new version, e.g. 5.5.6}
OD=${OLD//./}; ND=${NEW//./}; OLDRE=${OLD//./\\.}
cd "$(dirname "$0")/.."
mapfile -t FILES < <(grep -rlE "tess${OD}|TESS${OD}|${OLDRE}" .github/workflows bench tools \
  --include='*.yml' --include='*.sh' --include='*.py' --include='*.js' 2>/dev/null \
  | grep -vE '/results|node_modules|__pycache__|bump_version\.sh' || true)
for f in "${FILES[@]}"; do
  sed -i "s#tess${OD}#tess${ND}#g; s#TESS${OD}#TESS${ND}#g; s#${OLDRE}#${NEW}#g" "$f"
done
echo "bumped ${OLD} -> ${NEW} in ${#FILES[@]} files:"; printf '  %s\n' "${FILES[@]}"
