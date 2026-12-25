#!/bin/sh
# Build the reference emulator: konCePCja, from our fork's master
# (https://github.com/asic79/konCePCja): upstream ikari-pl/konCePCja master plus
# our Plus fixes still in review (PRs #255, #257, #259, #264, #265; the fork's
# KNOWN-LIMITATIONS.md).  Every earlier fix of ours is merged upstream.
# The harness (tools/emuharness/kcrun.py) runs tools/emu/konCePCja/koncepcja.
# Needs git, make, cmake, a C++ compiler (konCePCja builds its own SDL).
# tools/emu is git-ignored.
#
#   tools/build_konCePCja.sh            (KCREV: another commit of the fork)
set -e
REV=${KCREV:-9ea81f4}
TOP="$(cd "$(dirname "$0")/.." && pwd)"
KC="$TOP/tools/emu/konCePCja"
mkdir -p "$TOP/tools/emu"
if [ ! -d "$KC" ]; then
    git clone https://github.com/asic79/konCePCja.git "$KC"
    git -C "$KC" checkout -q "$REV"
fi
cd "$KC"
git submodule update --init --depth 1 vendor/SDL
if [ ! -e vendor/SDL/install/lib/libSDL3.so ]; then
    cmake -S vendor/SDL -B vendor/SDL/build -DCMAKE_BUILD_TYPE=Release -DSDL_TESTS=OFF \
          -DCMAKE_INSTALL_PREFIX="$PWD/vendor/SDL/install" -DCMAKE_INSTALL_LIBDIR=lib
    cmake --build vendor/SDL/build -j"$(nproc)"
    cmake --install vendor/SDL/build
fi
PKG_CONFIG_PATH="$PWD/vendor/SDL/install/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}" make -j"$(nproc)" koncepcja
echo "built $KC/koncepcja at $(git rev-parse --short HEAD)"
