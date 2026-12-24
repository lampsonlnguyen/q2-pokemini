#!/bin/sh
# Links the player for the Q2: build.sh OUT (e.g. dist/.pokemini/q2-pokemini)
#   SYSROOT   a Q2 glibc 2.28 / NaN2008 sysroot (as Pocket Boy's: see docs/BUILD.md)
#   CORE      the PokeMini archive src/build-core.sh made
# Clang and LLD; the firmware's own glibc and ALSA at run time. The frontend is built -O2 with its
# sections apart, the link keeping only what is reached (--gc-sections).
set -eu
: "${SYSROOT:?Set SYSROOT to a Q2 glibc 2.28/NaN2008 sysroot}"
: "${CORE:?Set CORE to the PokeMini archive (src/build-core.sh)}"
: "${POKEMINI:?Set POKEMINI to the patched PokeMini checkout (for libretro.h)}"
CC_Q2=${CC_Q2:-clang}
LD_Q2=${LD_Q2:-ld.lld}
out=${1:-q2-pokemini}
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
version=$(tr -d '\r\n' < "$src/../VERSION" 2>/dev/null || echo dev)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for unit in main q2_lang cover slot library_paths platform crt-q2; do
    "$CC_Q2" --target=mipsel-linux-gnu --sysroot="$SYSROOT" \
        -isystem "$SYSROOT/usr/include/mipsel-linux-gnu" -I"$POKEMINI/libretro/libretro-common/include" \
        -march=mips32r2 -mabi=32 -mfp64 -mnan=2008 -mabs=2008 -ffunction-sections -fdata-sections \
        -DQ2_VERSION="\"$version\"" -D_GNU_SOURCE -std=gnu11 -O2 -Wall -Wextra -c "$src/$unit.c" -o "$tmp/$unit.o"
done
"$LD_Q2" -m elf32ltsmip -e __start --dynamic-linker /lib/ld-linux-mipsn8.so.1 \
    --image-base=0x400000 -z noexecstack --hash-style=sysv --build-id=none --gc-sections -s \
    -o "$out" "$tmp/crt-q2.o" "$tmp/main.o" "$tmp/q2_lang.o" "$tmp/cover.o" "$tmp/slot.o" "$tmp/library_paths.o" "$tmp/platform.o" \
    "$CORE" \
    "$SYSROOT/lib/libc.so.6" "$SYSROOT/lib/libm.so.6" "$SYSROOT/lib/libdl.so.2" \
    "$SYSROOT/lib/libpthread.so.0" "$SYSROOT/lib/libasound.so.2" \
    "$SYSROOT/lib/libgcc_s.so.1" "$SYSROOT/lib/ld-linux-mipsn8.so.1"
