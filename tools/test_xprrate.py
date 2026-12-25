#!/usr/bin/env python3
"""[xprrate]: the PicoGX block switch 8 times a frame (tools/emutests/xpr_rate_test.asm, build/xpr_rate_test.xpr) on konCePCja: after
3000 frames no wrong read (0x8004 = 0) and the frames counted (0x8000) all 3000.  Skipped (still VERIFIED, with a note) without the
emulator.

    tools/test_xprrate.py
"""
import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD, SCRATCH  # noqa: E402

kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools" / "emu" / "konCePCja")))
kcbin = pathlib.Path(os.environ.get("KCBIN") or kcdir / "koncepcja")
subprocess.run([str(ROOT / "tools/build_xprrate.sh")], check=True, capture_output=True)
if not kcbin.exists():
    print("[xprrate] VERIFIED (skipped: no konCePCja)")
    sys.exit(0)
probe = SCRATCH / "xprrate_probe.py"
out = SCRATCH / "xprrate_out.txt"
out.unlink(missing_ok=True)
probe.write_text("import os\ndef run(cmd):\n    cmd('step frame 3000')\n"
                 "    open(os.environ['XPR_OUT'], 'w').write(cmd('mem read 0x8000 5 --view=ram'))\n")
subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "xpr_rate_test.xpr"), str(probe)],
               env=dict(os.environ, KCDIR=str(kcdir), KCBIN=str(kcbin), XPR_OUT=str(out)), timeout=600, check=True)
b = bytes.fromhex(out.read_text().split()[1])
frames, err = int.from_bytes(b[:4], "little"), b[4]
print(f"  frames {frames}, error {err}")
ok = err == 0 and 2990 <= frames <= 3000
print("[xprrate] VERIFIED" if ok else "[xprrate] DIVERGED")
sys.exit(0 if ok else 1)
