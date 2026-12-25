"""konCePCja headless + IPC (text): run a cart and drive it from a probe.  python3 kcrun.py <cart> <probe.py>
   probe defines run(cmd) where cmd("text") -> reply string.
   One emulator at a time (a lock; a second run waits), and it ends with its
   runner even when that is killed.  KC-PARALLEL (2026-11-25): the IPC port is read from the
   instance's own startup manifest ("ipc: N" on stdout), not predicted."""
import ctypes, fcntl, os, re, signal, socket, subprocess, sys, tempfile, time, importlib.util
KC = os.environ.get("KCDIR", str(__import__('pathlib').Path(__file__).resolve().parents[1] / "emu" / "konCePCja"))
PORT = 6543
# their reply is one line: it is over at its newline, no need to wait for a silence
ONELINE = re.compile(r"(step frame|wait vbl|wait bp|mem read|mem write|screenshot|reg set|regs psg|run$|bp add)\b")   # (run, wait bp, regs psg, bp add: one line too, konCePCja's ipc server)
class Conn:
    def __init__(self, port=PORT):
        self.s = None
        for _ in range(300):
            try:
                self.s = socket.create_connection(("127.0.0.1", port), timeout=60); break
            except OSError: time.sleep(0.1)
        if self.s is None: raise SystemExit("kcrun: konCePCja did not open port %d" % port)
    def __call__(self, line, quiet=0.15, first=60):
        # KC-PARALLEL: drop a reply that arrived after its command's wait
        # ended (a loaded machine) - it would be taken as this command's.
        self.s.setblocking(False)
        try:
            while self.s.recv(1 << 20): pass
        except (BlockingIOError, OSError):
            pass
        self.s.setblocking(True)
        self.s.sendall((line + "\n").encode())
        buf = b""
        self.s.settimeout(first)
        one = ONELINE.match(line)
        try:
            buf = self.s.recv(1 << 20)
            while one and buf and not buf.endswith(b"\n"):
                d = self.s.recv(1 << 20)
                if not d: break
                buf += d
            if one: return buf.decode(errors="replace").rstrip("\n")
            self.s.settimeout(quiet)
            while True:
                d = self.s.recv(1 << 20)
                if not d: break
                buf += d
        except (socket.timeout, OSError):
            pass
        return buf.decode(errors="replace").rstrip("\n")
class Watch:
    """KCWATCH=0xADDR: the cart's clock (a signed word, e.g. disk 2's tick at 0xA300).  After each step frame it is read: still
    for KCSTALL frames (300) or back by more than 100 (the cart restarted) ends the run, so a cart that stops never holds a test."""
    def __init__(self, c, addr):
        self.c, self.addr, self.stall = c, addr, int(os.environ.get("KCSTALL", "300"))
        self.last, self.still = None, 0
    def __call__(self, line, *a, **k):
        r = self.c(line, *a, **k)
        m = re.match(r"step frame\s*(\d*)", line)
        if m:
            rep = self.c(f"mem read 0x{self.addr:04X} 2 --view=ram")
            try:
                w = int.from_bytes(bytes.fromhex(rep.split()[1]), "little")
            except (IndexError, ValueError):
                print(f"kcrun: STALL the emulator's answer to a read of the clock: {rep[:200]!r} (after {line!r}: {r[:200]!r})", flush=True)
                raise SystemExit(3)
            w = (w ^ 0x8000) - 0x8000
            if self.last is not None and w < self.last - 100:
                print(f"kcrun: STALL the clock went back from {self.last} to {w} (the cart restarted)", flush=True)
                raise SystemExit(3)
            self.still = self.still + int(m.group(1) or 1) if w == self.last else 0
            if self.still >= self.stall:
                print(f"kcrun: STALL the clock stood at {w} for {self.still} frames", flush=True)
                raise SystemExit(3)
            self.last = w
        return r
def die_with_parent():
    """the emulator ends with this runner, also when a timeout kills it"""
    ctypes.CDLL(None).prctl(1, signal.SIGKILL)      # PR_SET_PDEATHSIG
def main(cart, probe):
    cart = os.path.abspath(cart)   # konCePCja runs in its own directory (cwd=KC)
    env = dict(os.environ, LD_LIBRARY_PATH=f"{KC}/vendor/SDL/install/lib", SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    # KCBIN: default the build of upstream main (tools/build_konCePCja.sh), which
    # has our Plus fixes and the .xpr cartridges.  The DMA restores the CPU's
    # PSG register selection (the GX4000's behaviour, docs/CPC-PLUS-NOTES.md)
    # unless KC_DMA_PSG_RESTORE=0.
    kcbin = os.environ.get("KCBIN") or f"{KC}/koncepcja"
    opts = ["-O", "asic.dma_psg_restore=" + os.environ.get("KC_DMA_PSG_RESTORE", "1"), "-O", "ipc.binary_port_enabled=0"]   # 2 ports an instance, not 3
    # One emulator at a time: a second run waits here for the first to end.
    lock = open(os.path.join(tempfile.gettempdir(), "kcrun-%d.lock" % os.getuid()), "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    p = subprocess.Popen([kcbin, "-H", "-O", "system.model=3", "-O", "system.limit_speed=0"] + opts + os.environ.get("KCEXTRA", "").split() + [cart],
                         cwd=KC, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                         preexec_fn=die_with_parent)
    try:
        port = None
        for line in p.stdout:          # the startup manifest: this instance's own ports
            line = line.strip()
            if line.startswith("ipc:"):
                port = int(line.split(":", 1)[1]); break
        if port is None: raise SystemExit("kcrun: no ipc port in the startup manifest")
        import threading
        threading.Thread(target=lambda: [None for _ in p.stdout], daemon=True).start()
        c = Conn(port)
        if os.environ.get("KCWATCH"):
            c = Watch(c, int(os.environ["KCWATCH"], 0))
        spec = importlib.util.spec_from_file_location("probe", probe); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        m.run(c)
    finally:
        try: c("quit")
        except Exception: pass
        try: p.wait(5)
        except Exception: p.kill()
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
