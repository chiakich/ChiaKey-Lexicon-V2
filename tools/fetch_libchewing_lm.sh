#!/usr/bin/env bash
# Fetches libchewing-data at the pinned tag and converts its LM into data/libchewing-lm.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TAG="${TAG:-v2026.12.10}"
SRC="${SRC:-$ROOT/data/libchewing-data}"
if [ -d "$SRC/.git" ]; then git -C "$SRC" fetch -q --tags && git -C "$SRC" checkout -q "$TAG"
else git clone -q --depth 1 --branch "$TAG" https://codeberg.org/chewing/libchewing-data.git "$SRC"; fi
python3 "$ROOT/tools/libchewing_lm.py" "$SRC/dict/chewing_v4/static_lm.arpa" "$ROOT/data/libchewing-lm"
