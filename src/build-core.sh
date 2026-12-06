#!/bin/sh
# Builds the PokeMini libretro core (patched, see patches/pokemini-q2.patch) into one static
# archive the player links: build-core.sh OUT.a
#   POKEMINI  the patched libretro/PokeMini checkout
#   CORE_CC   the compiler and its target flags (default: the Q2's, needs SYSROOT)
#   AR        llvm-ar by default
# The core is small (an S1C88 interpreter at 4 MHz), so it is built for speed: -O3 with the
# MIPS32r2 target, no frame pointer, no stack protector, and its sections apart so the link keeps
# only what is called. The libretro-common file and string helpers it uses are built in too: the
# player links nothing else of libretro-common.
set -eu
: "${POKEMINI:?Set POKEMINI to the patched PokeMini checkout}"
out=$(realpath -m "${1:-pokemini.a}")
if [ -z "${CORE_CC:-}" ]; then
    : "${SYSROOT:?Set SYSROOT to the Q2 sysroot, or CORE_CC to another compiler}"
    CORE_CC="clang --target=mipsel-linux-gnu --sysroot=$SYSROOT -isystem $SYSROOT/usr/include/mipsel-linux-gnu -march=mips32r2 -mabi=32 -mfp64 -mnan=2008 -mabs=2008"
fi
AR=${AR:-llvm-ar}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
c=$POKEMINI
common=$c/libretro/libretro-common
sources="freebios/freebios.c source/CommandLine.c source/Hardware.c source/Joystick.c source/MinxAudio.c
 source/MinxColorPRC.c source/MinxCPU_CE.c source/MinxCPU_CF.c source/MinxCPU_SP.c source/MinxCPU_XX.c
 source/MinxCPU.c source/MinxIO.c source/MinxIRQ.c source/MinxLCD.c source/MinxPRC.c source/MinxTimers.c
 source/Multicart.c source/PMCommon.c source/PokeMini.c source/Video_x1.c source/Video_x2.c
 source/Video_x3.c source/Video_x4.c source/Video_x5.c source/Video_x6.c source/Video_x7.c
 source/Video.c resource/PokeMini_ColorPal.c libretro/libretro.c
 libretro/libretro-common/compat/compat_posix_string.c libretro/libretro-common/compat/compat_snprintf.c
 libretro/libretro-common/compat/compat_strcasestr.c libretro/libretro-common/compat/compat_strl.c
 libretro/libretro-common/compat/fopen_utf8.c libretro/libretro-common/encodings/encoding_utf.c
 libretro/libretro-common/file/file_path.c libretro/libretro-common/file/file_path_io.c
 libretro/libretro-common/streams/file_stream.c libretro/libretro-common/streams/file_stream_transforms.c
 libretro/libretro-common/streams/memory_stream.c libretro/libretro-common/string/stdstring.c
 libretro/libretro-common/time/rtime.c libretro/libretro-common/vfs/vfs_implementation.c"
pids=""
for s in $sources; do
    o="$tmp/$(echo "$s" | tr / _ | sed 's/\.c$/.o/')"
    # shellcheck disable=SC2086
    $CORE_CC -D__LIBRETRO__ -DQ2_POKEMINI -D_GNU_SOURCE -I"$c/libretro" -I"$common/include" -I"$c/source" \
        -I"$c/resource" -I"$c/freebios" -O3 -fomit-frame-pointer -fno-stack-protector \
        -ffunction-sections -fdata-sections -fno-strict-aliasing -w -c "$c/$s" -o "$o" &
    pids="$pids $!"
done
for p in $pids; do wait "$p"; done
rm -f "$out"
$AR rcs "$out" "$tmp"/*.o
echo "built $out"
