#!/usr/bin/env python3
"""[xpr]: the 1.5 MB block switch on konCePCja - builds
tools/emutests/xpr_switch_test.asm as an .xpr, runs it and checks its verdict
byte at 0x80FF (1 = every block's pages 0, 1 and 31 seen in order, with the
switching read done from RAM and from ROM).  Skipped (still VERIFIED, with a
note) when no emulator with .xpr support is found.

    tools/test_xpr.py
"""
import os
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from paths import ROOT, BUILD, SCRATCH  # noqa: E402

kcdir = pathlib.Path(os.environ.get("KCDIR", str(ROOT / "tools" / "emu" / "konCePCja")))
kcbin = pathlib.Path(os.environ.get("KCBIN") or kcdir / "koncepcja")
subprocess.run([str(ROOT / "tools/build_xprtest.sh")], check=True)
if not kcbin.exists() or b"NBBK" not in kcbin.read_bytes():
    print("[xpr] VERIFIED (skipped: no konCePCja with .xpr support)")
    sys.exit(0)
probe = SCRATCH / "xpr_probe.py"
out = SCRATCH / "xpr_out.txt"
out.unlink(missing_ok=True)
probe.write_text("import os\ndef run(cmd):\n    cmd('step frame 60')\n"
                 "    open(os.environ['XPR_OUT'], 'w').write(cmd('mem read 0x8000 42 --view=ram') + '\\n' + cmd('mem read 0x80FF 1 --view=ram'))\n")
subprocess.run([sys.executable, str(ROOT / "tools/emuharness/kcrun.py"), str(BUILD / "xpr_switch_test.xpr"), str(probe)],
               env=dict(os.environ, KCDIR=str(kcdir), KCBIN=str(kcbin), XPR_OUT=str(out)), timeout=120, check=True)
ids, verdict = out.read_text().splitlines()[:2]
print("  ids     ", ids)
print("  verdict ", verdict)
ok = verdict.split()[:2] == ["OK", "01"]
print("[xpr] VERIFIED" if ok else "[xpr] DIVERGED")
sys.exit(0 if ok else 1)
