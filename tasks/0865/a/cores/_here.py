"""Shared by the scripts of this folder: the repository on the path, and `say` = print + the .txt beside the script."""
import os, sys, atexit, math
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1")
_L = []
def say(*a):
    s = " ".join(str(q) for q in a); print(s, flush=True); _L.append(s)
@atexit.register
def _w():
    p = os.path.splitext(os.path.abspath(sys.argv[0]))[0] + ".txt"
    open(p, "w").write("\n".join(_L) + "\n")
