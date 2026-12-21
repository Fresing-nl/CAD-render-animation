"""Part 3: what would be sent for each copy in turn (parts.py, as the sender does it)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fresing_render", "server"))
import parts as P
have = set()
for name in sorted(os.listdir(sys.argv[1])):
    p = os.path.join(sys.argv[1], name, "Big.blend")
    if not os.path.isfile(p):
        continue
    t = time.time()
    ps = P.parts(p)
    t1 = time.time() - t
    new = {h: (at, n) for h, at, n in ps if h not in have}
    t = time.time()
    sent = 0
    with open(p, "rb") as fh:
        for at, n in new.values():
            fh.seek(at)
            sent += len(P.pack(fh.read(n)))
    print(f"{name:18} {os.path.getsize(p) / 1e6:7.0f} MB in {len(ps)} parts, read in {t1:.1f} s; new {sum(n for _a, n in new.values()) / 1e6:6.1f} MB, "
          f"sent {sent / 1e6:6.1f} MB (packed in {time.time() - t:.1f} s)")
    have |= {h for h, _a, _n in ps}
