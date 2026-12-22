"""Top line and nose line (mm) of a drawing and of our own shape beside each other: python profile.py <overlay>.npz [top x list | front]"""
import sys, numpy as np
z = np.load(sys.argv[1]); ink, own, (x0, y0, mm) = z["ink"], z["own"], z["k"]
def top(a, x, zmax):
    c = int(round(x0 - x * 1000 / mm)); r0 = int(y0 - zmax / mm); r = np.flatnonzero(a[r0:int(y0) - 5, c - 1:c + 2].any(1))
    return (y0 - (r0 + r[0])) * mm if len(r) else np.nan
def nose(a, h, xmax):
    r = int(round(y0 - h * 1000 / mm)); c0 = int(x0 - xmax * 1000 / mm); c = np.flatnonzero(a[r - 1:r + 2, c0:int(x0)].any(0))
    return (x0 - (c0 + c[0])) * mm if len(c) else np.nan
zmax, xmax, xs, hs = float(sys.argv[2]), float(sys.argv[3]), eval(sys.argv[4]), eval(sys.argv[5])
print("top  x", *["%6.2f" % x for x in xs]); print("drawn ", *["%6.0f" % top(ink, x, zmax) for x in xs]); print("ours  ", *["%6.0f" % top(own, x, zmax) for x in xs])
print("nose z", *["%6.2f" % x for x in hs]); print("drawn ", *["%6.0f" % nose(ink, x, xmax) for x in hs]); print("ours  ", *["%6.0f" % nose(own, x, xmax) for x in hs])
