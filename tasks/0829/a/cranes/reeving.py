"""The 12 built-in cranes: the load on the hook block's plate (new in 0807a) against what the rope as reeved can lift.
Hand formula (API RP 9B, roller bearings, K = 1.04): E = (K^N - 1) / (K^N * N * (K - 1)); lift = N * line pull * E.
Rope break: 6x36 IWRC 1770, Fmin = 0.356 * d^2 * 1770 / 1000 kN (EN 12385-4). Data read from the shipped equipment files."""
import glob, json, os
D = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4, "fresing_render", "data", "lifting"))
for f in sorted(glob.glob(os.path.join(D, "*", "*.json"))):
    j = json.load(open(f, encoding="utf-8"))
    def find(o, k):
        if isinstance(o, dict):
            if k in o: return o[k]
            for v in o.values():
                r = find(v, k)
                if r is not None: return r
        if isinstance(o, list):
            for v in o:
                r = find(v, k)
                if r is not None: return r
    hb = find(j, "hook_blocks")
    if not hb: continue
    h = hb[0]
    rv = find(j, "reeving") or {}
    n = h["falls"]; lp = find(j, "max_line_pull"); d = find(j, "reeving")["rope_d"]; K = 1.04
    t = lp / 1000.0 if lp > 100 else lp
    E = (K ** n - 1) / (K ** n * n * (K - 1)); can = n * t * E; brk = .356 * d * d * 1770 / 1000 / 9.80665
    print(f"{os.path.basename(os.path.dirname(f)):8s} plate {h['wll']:6g} t | {n:2d} falls x {t:4.1f} t: the winch lifts {can:6.1f} t "
          f"= {100 * can / h['wll']:3.0f} % of the plate | rope {d:g} mm breaks at {brk:5.1f} t, x falls {brk * n:7.1f} t: "
          f"safety at the plate's load {brk * n / h['wll']:.2f}")
