#!/bin/sh
# The verification gate: runs every check, prints PASS / FAIL per check and
# "== done: ALL GREEN ==" or "== done: FAILURES PRESENT ==".  Commit only on
# ALL GREEN.  Usage: ./check.sh
#
# A check PASSES only if ALL of these hold:
#   1. the step exits 0 (a crash / traceback / missing file is a FAIL),
#   2. every expected "<marker> VERIFIED" line is present in its output,
#   3. the output contains no "DIVERGED" and no "Traceback".
# (A run that crashed before printing any verdict must never read as PASS.)
# Add a check: a tool that prints "[name] VERIFIED" / "[name] DIVERGED" and
# exits non-zero on failure, then one `check` line below.
set -u
set -f   # no globbing: markers like [boot] must stay literal
cd "$(dirname "$0")"
FAIL=0
OUT=$(mktemp)
trap 'rm -f "$OUT"' EXIT
say() { printf '%s\n' "$*"; }
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python

# check LABEL "MARKER..." CMD [ARGS...]
check() {
  label=$1; markers=$2; shift 2
  "$@" > "$OUT" 2>&1
  rc=$?
  why=""
  [ "$rc" -eq 0 ] || why="$why exit=$rc"
  for m in $markers; do
    grep -qF "$m VERIFIED" "$OUT" || why="$why missing:'$m VERIFIED'"
  done
  grep -qE 'DIVERGED|Traceback' "$OUT" && why="$why DIVERGED/Traceback-in-output"
  if [ -z "$why" ]; then
    say "PASS: $label"
  else
    say "FAIL: $label --$why"; FAIL=1
    sed -n '1,12p' "$OUT"
    say "  ... verdict/error lines:"
    grep -E 'VERIFIED|DIVERGED|Traceback|Error' "$OUT" | grep -v 'Errors: 0' | tail -8
  fi
}

check "[paths] no absolute machine paths" "[paths]" $PY tools/check_paths.py
check "./build.sh (build/demo.cpr)" "" ./build.sh
check "[boot] the boot in a Z80 emulator" "[boot]" $PY tools/test_boot.py
check "[unzxp] the LZ decoder = the packer" "[unzxp]" $PY tools/test_unzxp.py
check "[kcboot] the cart on konCePCja (skipped without it)" "[kcboot]" $PY tools/test_kcboot.py
check "[xpr] the 1.5 MB block switch on konCePCja" "[xpr]" $PY tools/test_xpr.py
check "tools/build_desert.sh (build/desert.cpr)" "" tools/build_desert.sh
check "[desert] the desert PoC screens = the simulation" "[desert]" $PY tools/test_desert.py
check "tools/build_vector.sh (build/vector.cpr)" "" tools/build_vector.sh
check "[vector] the live 3D and the polygon filler" "[vector]" $PY tools/test_vector.py
check "[music] the AY player: Checknobankh" "[music]" $PY tools/test_music.py
check "tools/build_vector.sh tunes (build/tune3.cpr, build/tune1.cpr, build/tunes.xpr)" "" tools/build_vector.sh tunes
check "[music] the AY player: the SID's subtune 3" "[music]" $PY tools/test_music.py tune3
check "[music] the AY player: the SID's subtune 1" "[music]" $PY tools/test_music.py tune1
check "[tunepages] each block holds only the part of tune 1 it plays" "[tunepages]" $PY tools/test_tunepages.py
check "tools/build_intro.sh (build/intro.cpr)" "" tools/build_intro.sh
check "[ship] the fly-past: the Z80 against the model" "[ship]" $PY tools/test_ship.py
check "[fly] its flight past the Earth: the same" "[fly]" $PY tools/test_ship.py fly
check "[intro] the opening: the tune's clock, the credits, the letters" "[intro]" $PY tools/test_intro.py
check "tools/build_part1.sh (build/part1.xpr)" "" tools/build_part1.sh
check "[flight] over the pyramids: the Z80 against the model" "[flight]" $PY tools/test_flight.py
check "[part1] the opening and the desert: the change of block, the colours" "[part1]" $PY tools/test_part1.py
check "[ending] the desert's last part: the missiles, the chase, the last fade" "[ending]" $PY tools/test_ending.py
check "[music] the AY player: part 2's tune, in the module's time" "[music]" $PY tools/test_music.py part2
check "[picture] part 2: the still picture, pixel by pixel; the tune's screen" "[picture]" $PY tools/test_picture.py
check "[scroll] part 2: the poem, pixel by pixel" "[scroll]" $PY tools/test_scroll.py
check "[board] part 2: the DESERT DREAM board, pixel by pixel" "[board]" $PY tools/test_board.py
check "[zoom] part 2: the text that grows past, pixel by pixel" "[zoom]" $PY tools/test_zoom.py
check "[cube] part 2: the cube of 10000 dots, pixel by pixel" "[cube]" $PY tools/test_cube.py
check "[dots] part 2: the dot objects, pixel by pixel, 50 pictures a second" "[dots]" $PY tools/test_dots.py
check "[curves] part 2: the curves of dots and REVOLUTION, pixel by pixel, 25 pictures a second" "[curves]" $PY tools/test_curves.py
check "[tunnel] part 2: the wire tunnel, pixel by pixel, 25 pictures a second" "[tunnel]" $PY tools/test_tunnel.py
check "[discs] part 2: the two flashes, the five discs, pixel by pixel, steady" "[discs]" $PY tools/test_discs.py
check "[medal] part 2: the unicorn medal, pixel by pixel" "[medal]" $PY tools/test_medal.py
check "[cog] part 2: the cog, screen by screen, the inks tick by tick" "[cog]" $PY tools/test_cog.py
check "[ball] part 2: the ball and its lines, every picture in time" "[ball]" $PY tools/test_ball.py
check "[theend] disk 1's last scene, pixel by pixel" "[theend]" $PY tools/test_theend.py
check "tools/build_welcome.sh (build/welcome.xpr)" "" tools/build_welcome.sh
# disk 2 on konCePCja as a GX4000 runs it: the DMA takes no CPU time (HW-146), no batched rendering (FINDINGS K4)
GX="env KONCPC_TIER=faithful KCEXTRA=-Oasic.dma_cpu_free=1"
check "[welcome] disk 2: the WELCOME scroller, every frame pixel by pixel, in time" "[welcome]" $GX $PY tools/test_welcome.py
check "[bars] disk 2: the bars, every line of every frame as the model, in time" "[bars]" $GX $PY tools/test_bars.py
check "[stars] disk 2: the starfield, never late; every 25th frame pixel by pixel" "[stars]" $GX EVERY=25 $PY tools/test_stars.py
check "[wipe-demo] disk 2: the wipe in the demo, from the purple to the starfield's black, every frame" "[wipe-demo]" $GX $PY tools/test_wipe.py demo
check "tools/build_wipe.sh (build/wipe.xpr)" "" tools/build_wipe.sh
check "[wipe] disk 2: the raster wipe alone, its 100 pictures pixel by pixel, one a frame" "[wipe]" $GX $PY tools/test_wipe.py
if [ "$FAIL" -eq 0 ]; then say "== done: ALL GREEN =="; else say "== done: FAILURES PRESENT =="; fi
exit $FAIL
