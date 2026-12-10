"""Task 0587: the innermost compiled function of the samples of one kind in one group (what NumPy / Blender really do)."""
import collections, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
import split
raw, group, kind = sys.argv[1], sys.argv[2], sys.argv[3]
mode = sys.argv[4] if len(sys.argv) > 4 else "stress"
lines = split.stress_lines(split.os.path.dirname(split.os.path.dirname(split.os.path.dirname(split.os.path.abspath(split.__file__)))))
c = collections.Counter()
for ln in open(raw, errors="replace"):
    st, _, n = ln.rstrip("\n").rpartition(" ")
    fr = st.split(";")
    if split.group_of(fr, mode, lines) != group or split.kind_of(fr) != kind:
        continue
    leaf = next((f for f in reversed(fr) if not any(p in f for p in split.PASS)), fr[-1])
    c[leaf.split(" (")[0][:70]] += int(n)
tot = sum(c.values())
for k, v in c.most_common(int(sys.argv[5]) if len(sys.argv) > 5 else 25):
    print(f"{v/50:7.2f} s {100*v/tot:5.1f} %  {k}")
