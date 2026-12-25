# User guide

How the project is set up, built, checked, debugged and tested on hardware.  In this repository the build stops at the first
missing asset (`MISSING.md`): the steps are here for reading, and for the tools that work without the assets (the
harness, the emulator test carts, the Z80 model tests of the shared routines).

## 1. Set up

- Python 3 in `.venv`: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
  (`z80` runs cart code in the tests; `pillow` reads screenshots).
- The assembler: `tools/build_sjasmplus.sh` (sjasmplus 1.24.0 from source ->
  `tools/sjasmplus`), or `SJASMPLUS=<path>`.
- The reference emulator: `tools/build_konCePCja.sh` (konCePCja,
  upstream main -> `tools/emu/konCePCja/koncepcja`), or `KCDIR` /
  `KCBIN`.  Without it `[kcboot]` is skipped.
- MAME (optional, logic regressions): `tools/build_mame.sh`.

## 2. Build

`./build.sh` -> `build/demo.cpr` (`NAME=x ./build.sh` -> `build/x.cpr`).
Symbols in `build/main.sym`, the listing in `build/main.lst`.  Add cart
pages by assembling more sources and listing them in the `mkcpr.py` line
(`N:file` puts a file at page N).

## 3. Check

`./check.sh` - every check PASS, then `== done: ALL GREEN ==`.  Commit only
then.  A check is a tool that prints `[name] VERIFIED` (or `DIVERGED`) and
exits non-zero on failure; add one `check` line to `check.sh`.  Patterns:
- `tools/test_boot.py` - run cart code in the Z80 emulator from a memory
  image and check memory afterwards (no emulator needed, milliseconds).
- `tools/test_unzxp.py` - assemble one routine alone and test it against a
  Python model on many inputs.
- `tools/test_kcboot.py` - the real cart in konCePCja, judged from a
  screenshot.

## 4. Debug

`tools/emuharness/kcrun.py <cart> <probe.py>` starts konCePCja headless; the
probe's `run(cmd)` sends IPC commands (`wait vbl N`, `mem read ADDR LEN
--bank=N`, `bp add`, `wp add ADDR 1 w if value = X`, `trace on` / `trace
dump`, `screenshot PATH`).  Probes: `kc_shot.py` (a screenshot),
`kc_memdump.py` (RAM banks to files - images for Z80-emulator tests).

## 5. Hardware

Real hardware is the truth.  Collect hardware checks in `docs/HWTESTS.md`
as numbered entries and take them in bundles (one cart, several checks).
When an emulator and the hardware may disagree, write a small test cart in
`tools/emutests/`, ask for a photo, and record the result in
`docs/CPC-PLUS-NOTES.md`.
