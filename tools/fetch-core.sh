#!/usr/bin/env bash
# Fetches PokeMini (libretro/PokeMini at the pinned commit) into deps/pokemini and applies the Q2
# patch (patches/pokemini-q2.patch): bash tools/fetch-core.sh
set -euo pipefail
cd "$(dirname "$0")/.."
POKEMINI_REV=132111b76343559860532a1ccc094f93f1ed5650   # libretro/PokeMini, 2026-07-31
if [ ! -d deps/pokemini/.git ]; then
    git init -q deps/pokemini
    git -C deps/pokemini fetch -q --depth 1 https://github.com/libretro/PokeMini.git "$POKEMINI_REV"
    git -C deps/pokemini checkout -q --detach FETCH_HEAD
    git -C deps/pokemini apply "$PWD/patches/pokemini-q2.patch"
fi
echo "deps/pokemini ready"
