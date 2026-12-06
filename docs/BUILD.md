# Building

## Tools

LLVM Clang and LLD, Python 3 with Pillow (and NumPy and SciPy for the insert scene), git and zip. To build for the
Q2, you need a sysroot made from the Shanling Q2 firmware: its MIPS glibc 2.28 (o32, FR=1,
NaN2008), ALSA and kernel headers. Pocket Boy and this repo's CI make it with DiamondBond's
`q2-rockbox/tools/shanlingq2/mksysroot.sh` from the pinned Q2 V1.36 firmware. See
`.github/workflows/build.yml` for the exact steps. The loader is `/lib/ld-linux-mipsn8.so.1`.

## The core

`tools/fetch-core.sh` checks out [libretro/PokeMini](https://github.com/libretro/PokeMini) at a
pinned commit into `deps/pokemini` and applies `patches/pokemini-q2.patch`, which makes two changes:

- A cartridge PokeMini can't load returns an error, which the player reports, rather than calling
  `abort()`.
- `pokemini_q2_flush_eeprom()` writes the cartridge's EEPROM when the game has changed it. The
  player calls it every 20 seconds, so an in-game save survives the card app being closed or
  killed. PokeMini still writes it when a game closes, after powering the virtual console off as
  some games expect.

`src/build-core.sh OUT.a` compiles the core and the libretro-common helpers it uses at -O3 into a
static archive. It uses the Q2 target with `SYSROOT`, or another compiler with `CORE_CC`.

## The player

```sh
export SYSROOT=/abs/path/to/q2-sysroot
bash tools/ci-build.sh
```

This builds the core, links the player (`src/build.sh`), lays out `dist/.pokemini` (the player,
`q2app`, the insert scene, the icons and the licences), and writes `dist/q2-pokemini.zip` and the
corresponding source archive `dist/q2-pokemini-source.tar.gz`.

## Tests

`tests/host/build.sh` builds the same player for the PC. It uses a fake sound card
(`tests/host/alsa_fake.c`, real-time, so the sound pacing is exercised) and a fake panel to preload
(`tests/host/fbshim.c`).

- `q2-pokemini --smoke GAME.min DATA_DIR` runs the full check with no panel. It loads the game,
  then checks the video, the sound rate, save states, the Q2's buttons, the touch overlays, the
  controller, the menus, settings persistence, remapping, the library toolbar, ROM deletion,
  fast-forward's video budget and muting. CI runs it on the PC and on the MIPS build under
  `qemu-mipsel -cpu P5600`.
- `python3 tests/host/play.py BUILD DATA SCRIPT OUT` drives the real player through Q2 Pod's input
  socket from a script and saves the frames it shows as PNGs.

## The insert scene and the icons

```sh
python3 tools/make-slot-scene.py pm art/render-pm.gif art/slot-pm.q2s --preview /tmp/scene
python3 tools/icon.py
```

The scene's measurements (the seated cartridge, the light, the screen, the marks it blanks) are in
`SYSTEMS['pm']` in the tool. They are measured in the render's lifted frame.
