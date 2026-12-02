#!/bin/bash
# install.sh <checkout of your spark-ds41f fork>
# Copies the plugin and profiles into <checkout>/loop on a branch named "loop".
# It commits nothing and pushes nothing; it prints what to do next.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
[ $# = 1 ] || { echo "usage: $0 <checkout of your spark-ds41f fork>" >&2; exit 2; }
co=$(cd "$1" && pwd)
cd "$co"
git rev-parse -q --verify spark-ds41f-1126 >/dev/null || { echo "no spark-ds41f-1126 tag here: git fetch https://github.com/christopherowen/spark-ds41f.git tag spark-ds41f-1126" >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "checkout has uncommitted changes" >&2; exit 1; }
url=$(git remote get-url origin)
case "$url" in *[:/]christopherowen/*) echo "origin is upstream; use your own fork: cluster sync deploys only commits published on origin" >&2; exit 1;; esac
case "$co" in "$HOME"/*) path="{home}${co#"$HOME"}";; *) echo "put the checkout under your home directory" >&2; exit 1;; esac
if git rev-parse -q --verify refs/heads/loop >/dev/null; then git checkout -q loop; else git checkout -q -b loop spark-ds41f-1126; fi
mkdir -p loop/config
cp -r "$here"/loop/ds41_loop "$here"/loop/ds41_loop-0.1.0.dist-info loop/
find loop -name __pycache__ -type d -prune -exec rm -rf {} +
for f in "$here"/profiles/*.json; do
  sed -e "s#@DEPLOY_PATH@#$path#" -e "s#@FORK_URL@#$url#" "$f" > "loop/config/$(basename "$f")"
done
echo "Written to $co/loop. Review it, then:"
echo "  git add loop && git commit -m 'loop plugin and profiles' && git push -u origin loop"
