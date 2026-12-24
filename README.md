# q2-pokemini

A Pokémon mini emulator for the Shanling Q2 running [Q2 Pod](https://github.com/DiamondBond/q2-pod).
It appears as **PokeMini** in **Library → Games**.

The emulator is [PokeMini](https://github.com/libretro/PokeMini) (JustBurn's, GPLv3), linked in as a
static libretro core. The frontend comes from [Pocket Boy](https://github.com/lampsonlnguyen/q2-boy)
and uses the same look as q2-n64. That covers Cover Flow, the cartridge insert, the emulator menu,
save states, touch overlays, Bluetooth controllers through Devices, Q2 Music and Now Playing.

The archive includes no commercial ROMs and no BIOS. Without `bios.min`, PokeMini uses its
FreeBIOS, which runs most games.

## Install on the Q2

1. Download `q2-pokemini.zip` from [Releases](https://github.com/lampsonlnguyen/q2-pokemini/releases).
   Extract it and copy the hidden `.pokemini` folder to the root of the SD card.
2. Open **Library → Games → PokeMini** once to create its folders.
3. Copy your `.min` ROMs to `.emuhub/ROMs/pokemini`. Cover art goes beside each ROM with the same
   name, as `.png`, `.jpg` or `.jpeg`.
4. Optional: put a real `bios.min` in `.emuhub/q2-pokemini`.

| What | Where on the card |
| --- | --- |
| ROMs and covers | `.emuhub/ROMs/pokemini` |
| In-game saves (the cartridge's EEPROM) | `.emuhub/q2-pokemini/Saves/pokemini/<game>.eep` |
| Save states (10 slots) | `.emuhub/q2-pokemini/Saves/pokemini/<game>.min.stateNN` |
| Settings, log, optional `bios.min` | `.emuhub/q2-pokemini` |

The layout follows EmuHub's shared library: `.emuhub/ROMs/<system>` for games, and
`.emuhub/<emulator>` for each emulator's data.

## Controls

| Pokémon mini | Q2 buttons | Touch | Controller |
| --- | --- | --- | --- |
| D-pad | Return (Up), Play/Pause (Down), Previous (Left), Next (Right) | optional D-pad overlays | D-pad or left stick |
| A | Centre | A | A |
| B | — | B | B |
| C | — | C | RB |
| Shake | — | Shake | LB |
| Power | — | Power | View |
| Turbo A | — | optional | X |
| Emulator menu | — | Menu | right stick press |

Every Q2 button and touch overlay can be remapped, moved, resized and faded under **Menu → Display and
controls**. Swipe in from the left or right edge to hide or show the overlays.

## Picture and sound

- **Filter: LCD dot matrix** is the default. Each pixel is drawn as a cell with a faint gap, like the
  real LCD. Sharp Bilinear and Nearest are also available.
- **Picture**: Original aspect (3:2, 375 × 250), Crop to fill, Stretch to fill or Integer Scale.
- **LCD palette**: all 14 of PokeMini's palettes, from Default to Monochrome Vector.
- The LCD's ghosting (PokeMini's analog mode), the piezo speaker's filter, and the shake effect for
  rumble are on.
- The core runs at 60 Hz (its 72 Hz frames, six for every five panel frames) at 44.1 kHz.

## Cover Flow and the cartridge insert

The library opens on your games: **Pokémon mini**, **Favorites**, then **Recently Played**. Each
game appears as a Pokémon mini cartridge with its cover as the label. A game without a cover gets a
label with its name. When you pick one, the cartridge turns round, drops into the top of the
console, the power light comes on and the game loads. The scene comes from
`art/render-pm.gif` (see `tools/make-slot-scene.py`).

Use the wheel, swipe sideways, or press Previous/Next to browse. Press Centre or tap the centre
cartridge to play. Return and Play/Pause switch shelves. Tap the heart to add a favorite. Touch and
hold a game to delete it.

## Performance

PokeMini emulates the Pokémon mini's 4 MHz S1C88, which is light work for the Q2. The player is
built to use as little of the X2000's time as it can:

- The core makes the LCD at 1x (96 × 64). The player scales it and draws the dot matrix from lookup
  tables, rather than having the core draw a 4x picture.
- A frame identical to the last one doesn't redraw the panel. Pokémon mini screens are often still,
  and this skips the 375 × 320 draw, the rotation to the portrait panel and the flip.
- Emulation is paced by the sound queue, as Carbon-66's PSX Emu paces its emulator, within ±0.5%.
  The sound card's clock leads, so the sound neither crackles nor drifts behind.
- The core is built at -O3 for MIPS32r2. Its sections and the frontend's are separated, and the link
  keeps only what is used.

## Build

See [docs/BUILD.md](docs/BUILD.md). In short:

```sh
bash tools/fetch-core.sh                      # PokeMini at the pinned commit, patched
SYSROOT=/path/to/q2-sysroot bash tools/ci-build.sh   # dist/q2-pokemini.zip
sh tests/host/build.sh build/host             # the same player for this PC, for tests
build/host/q2-pokemini --smoke game.min /tmp/pm-data
```

GitHub Actions builds every push and runs the smoke test on the PC and under QEMU (MIPS) with a
freeware homebrew cartridge. A new `VERSION` on main publishes a release after the checks pass.
Physical Q2 testing is done separately.

## Licence

PokeMini is GPLv3 (`deps/pokemini/LICENSE`), so the built player is distributed under GPLv3. The
frontend's own code is GPL-2.0-or-later (`COPYING`). The Exo 2 font is under the SIL Open Font
License (`fonts/OFL-Exo2.txt`). The release includes the matching source archive.

## Languages

The menus show the language Q2 Pod is set to, in 33 languages. The translations are part of the app; see
[lang/README.md](lang/README.md) to correct one.
