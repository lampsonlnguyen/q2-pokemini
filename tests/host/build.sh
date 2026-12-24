#!/bin/sh
# The player built for this PC (x86-64 Linux), for tests: build.sh OUT_DIR
#   POKEMINI  the patched PokeMini checkout (tools/fetch-core.sh puts it in deps/pokemini)
# OUT_DIR/q2-pokemini is the real player with tests/host/alsa_fake.c for a sound card, and
# OUT_DIR/fbshim.so the panel (LD_PRELOAD; tests/host/fbshim.c). The smoke test needs neither:
#   OUT_DIR/q2-pokemini --smoke game.min DATA_DIR
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH= cd -- "$here/../.." && pwd)
: "${POKEMINI:=$root/deps/pokemini}"
out=$(realpath -m "${1:-$root/build/host}")
mkdir -p "$out"
CORE_CC="${CC:-cc}" AR="${AR:-ar}" POKEMINI="$POKEMINI" sh "$root/src/build-core.sh" "$out/pokemini.a" >/dev/null
${CC:-cc} -D_GNU_SOURCE -std=gnu11 -O2 -g -Wall -Wextra -I"$here" -I"$POKEMINI/libretro/libretro-common/include" \
    "$root/src/main.c" "$root/src/q2_lang.c" "$root/src/cover.c" "$root/src/slot.c" "$root/src/library_paths.c" \
    "$root/src/platform.c" "$here/alsa_fake.c" "$out/pokemini.a" -ldl -lm -lpthread -o "$out/q2-pokemini"
${CC:-cc} -shared -fPIC -O2 "$here/fbshim.c" -ldl -o "$out/fbshim.so"
echo "built $out/q2-pokemini"
