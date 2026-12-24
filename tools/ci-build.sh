#!/usr/bin/env bash
# The release build, as CI runs it: SYSROOT=... bash tools/ci-build.sh
# Makes dist/q2-pokemini.zip (the card folder .pokemini) and dist/q2-pokemini-source.tar.gz.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${SYSROOT:?Q2 firmware sysroot required}"
export SYSROOT
bash tools/fetch-core.sh
export POKEMINI="$PWD/deps/pokemini"
mkdir -p build
sh src/build-core.sh build/pokemini.a
rm -rf dist
mkdir -p dist
cp -a package/Copy-to-SD/. dist/
CORE="$PWD/build/pokemini.a" sh src/build.sh dist/.pokemini/q2-pokemini
chmod 755 dist/.pokemini/q2-pokemini
# The cartridge-insert scene (tools/make-slot-scene.py) and the icons (tools/icon.py).
cp art/slot-pm.q2s art/icon.png art/icon-40.png dist/.pokemini/
# The languages Q2 Pod can be set to (tools/langpack.py).
python3 tools/langpack.py check
mkdir -p dist/.pokemini/lang
cp lang/*.q2l dist/.pokemini/lang/
mkdir -p dist/.pokemini/licenses
cp COPYING dist/.pokemini/licenses/PokeMini-Q2-COPYING
cp deps/pokemini/LICENSE dist/.pokemini/licenses/PokeMini-LICENSE
cp src/FONT-LICENSE dist/.pokemini/licenses/FONT-LICENSE
cp fonts/OFL-Exo2.txt dist/.pokemini/licenses/Exo2-OFL.txt
# The exact patched core and the frontend, as the corresponding source.
mkdir -p build/source
git archive HEAD | tar -x -C build/source
mkdir -p build/source/deps/pokemini
tar -C deps/pokemini --exclude=.git -cf - . | tar -xf - -C build/source/deps/pokemini
git -C deps/pokemini rev-parse HEAD > build/source/deps/pokemini/UPSTREAM_COMMIT
tar -czf dist/q2-pokemini-source.tar.gz -C build/source .
(cd dist && zip -qrX q2-pokemini.zip .pokemini)
ls -l dist
