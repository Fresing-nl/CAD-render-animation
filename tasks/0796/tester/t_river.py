"""The app's own river with NOTHING in it (and with a thing): is the patch the river exactly? Who adds water?
python t_river.py <pkl from proto/dump.py> [...]"""
import pickle
from t_util import *
def load(path, psi=None, waves=True):
    d = pickle.load(open(path, "rb"))
    p = FP.Patch(d["x0"], d["y0"], d["dx"], d["bed"], d["surf"], d["u0"], d["v0"], fps=d["fps"], manning=.035, waves=waves)
    p.border = 0.
    return d, p
def account(p, k, bodies, t):
    """one frame with the books kept: edge flow + border ring + hold's own source"""
if __name__ == "__main__":
    for path in sys.argv[1:]:
        d, p = load(path); n = os.path.basename(path); V0 = p.volume(); wet = p.h0 > 0
        print(n, p.ny, p.nx, "V0 %.2f m3" % V0, "fh sum m3/s (made in cells) + %.4f - %.4f" % (np.clip(p.fh, 0, None).sum() * p.dx ** 2, -np.clip(p.fh, None, 0).sum() * p.dx ** 2), "river %.2f m3/s" % (np.abs(p.u0 [:, 0] * p.h0[:, 0]).sum() * p.dx), "max|fu| %.1f fv %.1f clipped %d" % (np.abs(p.fu).max(), np.abs(p.fv).max(), (np.abs(p.fu) >= 30).sum() + (np.abs(p.fv) >= 30).sum()))
        for f in range(1, 24 * 20 + 1):
            p.frame()
            if f in (1, 24, 72, 240, 480):
                e = np.abs(p.surface() - p.app); e2 = np.abs((p.h + p.B - p.s0)) * (p.h0 > .02)
                j, i = np.unravel_index(e.argmax(), e.shape)
                print(f"  empty, frame {f}: drawn - app max {e.max()*1e3:.2f} mm at {j,i} (depth {p.h0[j,i]:.3f}), inside deep water {e2.max()*1e3:.2f} mm; |u-u0| {np.abs(p.u-p.u0).max():.3f}; foam {p.foam.max():.4f}; V {p.volume()-V0:+.4f} border {p.border:+.4f} hmin {p.h.min():.1e}", flush=True)
