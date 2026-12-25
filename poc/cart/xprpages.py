"""xprpages.py: an .xpr cart's 16 KB pages, in order (the RIFF "CXME" chunks' data, each as stored: may be shorter than 16 KB)."""
import pathlib


def pages(path):
    d = pathlib.Path(path).read_bytes()
    assert d[8:12] == b"CXME"
    i, out = 22, []
    while i + 8 <= len(d):
        n = int.from_bytes(d[i + 4:i + 8], "little")
        out.append(d[i + 8:i + 8 + n])
        i += 8 + n
    return out
