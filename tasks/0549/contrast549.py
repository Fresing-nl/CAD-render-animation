"""Task 0549 (findings only): WCAG contrast numbers of Fresing's colours on Blender Dark, Blender Light and a mid-grey
theme – from the theme's own values (theme_probe.py's JSON) and from the real app's pixels (shots549.py's pictures).
Proposes a light variant (same hue, darker) only where a colour fails.

    python3 tasks/0549/contrast549.py <theme.json> [<shots folder>]  > tasks/0549/contrast.md

Thresholds (WCAG 2.2): text 4.5 : 1 (AA), large text / lines / icons and other graphics 3 : 1 (1.4.11 non-text).
No Blender, no app import: core/colours.py is loaded from its file.
"""
import colorsys
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "colours", os.path.join(HERE, "..", "..", "fresing_render", "core", "colours.py"))
C = importlib.util.module_from_spec(spec)
sys.modules["colours"] = C
spec.loader.exec_module(C)

TEXT, GRAPHIC = 4.5, 3.0


def hx(v):
    return C.hexc([round(x * 255) for x in v[:3]])


def darker_until(c, ground, need):
    """Same hue and saturation, lower lightness until it reads on ``ground`` (or lighter on a dark ground)."""
    r, g, b = (x / 255 for x in C.rgb(c))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    go_dark = C.luminance(ground) > 0.18
    for _ in range(100):
        out = C.hexc([v * 255 for v in colorsys.hls_to_rgb(h, l, s)])
        if C.contrast(out, ground) >= need:
            return out
        l = l - 0.01 if go_dark else l + 0.01
        if not 0.0 <= l <= 1.0:
            break
    return out


def grounds(theme):
    D, L = theme["dark"], theme["light"]

    def g(T, k):
        return hx(T[k])
    mid = {}
    for name, k in KEYS.items():
        mid[name] = C.mix(g(D, k), g(L, k), 0.5) if name.startswith("ground") else g(L, k)
    return {"Dark": {n: g(D, k) for n, k in KEYS.items()}, "Light": {n: g(L, k) for n, k in KEYS.items()},
            "Mid grey": mid}


KEYS = {
    "ground side panel": "regions.sidebars.back",
    "ground button": "user_interface.wcol_regular.inner",
    "ground menu": "user_interface.wcol_menu_back.inner",
    "ground 3D view": "view_3d.space.gradients.gradient",
    "ground top bar": "topbar.space.back",
    "text": "user_interface.wcol_regular.text",
    "text panel": "user_interface.panel_text",
    "text 3D view": "view_3d.space.text",
    "text menu": "user_interface.wcol_menu_back.text",
}


def row(*cells):
    return "| " + " | ".join(str(c) for c in cells) + " |"


def mark(v, need):
    return f"{v:.1f}" + ("" if v >= need else " ✗")


def main():
    theme = json.load(open(sys.argv[1]))
    shots = sys.argv[2] if len(sys.argv) > 2 else None
    G = grounds(theme)
    out = ["# 0549 – contrast numbers (WCAG 2; ✗ = below the threshold)", ""]
    out += ["## The theme's own grounds and texts", "",
            row("", *G), row(*["---"] * (len(G) + 1))]
    for n in KEYS:
        out.append(row(n, *(G[t][n] for t in G)))
    out += ["", row("text on its ground (need 4.5)", *G), row(*["---"] * (len(G) + 1))]
    for txt, gr in (("text", "ground button"), ("text panel", "ground side panel"), ("text 3D view", "ground 3D view"),
                    ("text menu", "ground menu")):
        out.append(row(f"{txt} on {gr}", *(mark(C.contrast(G[t][txt], G[t][gr]), TEXT) for t in G)))

    # the four presets' shades on each ground
    out += ["", "## The app colour's shades (core/colours.shades) on each theme", "",
            "fill = Blender's accent (white text on it, the same in every theme); line = arrows / lines on the side "
            "panel (need 3 : 1 against the side panel, 0481a's rows); icon = Make's coloured detail (3 : 1 against the "
            "button); base = the 3D highlight (3 : 1 against the 3D view).", "",
            row("preset", "shade", *[f"{t}" for t in G], "light variant (same hue)"), row(*["---"] * (len(G) + 3))]
    for key, title, h, _tip in C.PRESETS:
        s = C.shades(h)
        out.append(row(title, f"fill {s.fill} – white text", *(mark(C.contrast(s.fill, "#FFFFFF"), TEXT) for _ in G),
                       "–"))
        for shade, gr in (("line", "ground side panel"), ("icon", "ground button"), ("base", "ground 3D view")):
            c = getattr(s, shade)
            vals = [C.contrast(c, G[t][gr]) for t in G]
            fix = darker_until(c, G["Light"][gr], GRAPHIC) if vals[1] < GRAPHIC else "–"
            fixv = f"{fix} ({C.contrast(fix, G['Light'][gr]):.1f})" if fix != "–" else "–"
            out.append(row("", f"{shade} {c} on {gr}", *(mark(v, GRAPHIC) for v in vals), fixv))

    # meaning colours
    out += ["", "## Meaning colours (core/colours.MEANING) – drawn in the 3D view, some as text in the side panel", "",
            row("colour", "hex", *(f"{t}: 3D view" for t in G), *(f"{t}: side panel" for t in G),
                "light variant for the side panel"),
            row(*["---"] * (2 * len(G) + 3))]
    for name, h in C.MEANING.items():
        v3 = [C.contrast(h, G[t]["ground 3D view"]) for t in G]
        vp = [C.contrast(h, G[t]["ground side panel"]) for t in G]
        fix = darker_until(h, G["Light"]["ground side panel"], GRAPHIC) if vp[1] < GRAPHIC else "–"
        fixv = f"{fix} ({C.contrast(fix, G['Light']['ground side panel']):.1f}, ΔE {C.delta_e(fix, h):.0f})" \
            if fix != "–" else "–"
        out.append(row(name, h, *(mark(v, GRAPHIC) for v in v3), *(mark(v, GRAPHIC) for v in vp), fixv))

    # fixed overlay colours from the inventory (the ones drawn straight on the 3D view, no box under them)
    fixed = {"hose route line (white 55 %)": "#FFFFFF", "hose via dot grey": "#999999",
             "CoG / set-down text (white)": "#FFFFFF", "person path (yellow)": "#FFBF1A",
             "joint rider (light green)": "#9ED98C", "weld side A blue": "#268CFF", "weld side B orange": "#FF8C1A",
             "weld seam green": "#33F259", "lifting path mark orange": "#FF8C0D"}
    out += ["", "## Fixed overlay colours drawn on the 3D view without a box (inventory)", "",
            row("what", "hex", *G), row(*["---"] * (len(G) + 2))]
    for name, h in fixed.items():
        out.append(row(name, h, *(mark(C.contrast(h, G[t]["ground 3D view"]), GRAPHIC) for t in G)))

    # Make's icons: INK grey on the button
    ink = "#E1E1E1"
    out += ["", "## Make's icons (core/make_icons INK) and the top bar's Fr mark", "",
            row("what", "hex", *G), row(*["---"] * (len(G) + 2)),
            row("icon ink on a button", ink, *(mark(C.contrast(ink, G[t]["ground button"]), GRAPHIC) for t in G)),
            row("Fr mark (reversed, near white) on the top bar", "#F2F2F2",
                *(mark(C.contrast("#F2F2F2", G[t]["ground top bar"]), GRAPHIC) for t in G))]

    if shots:
        out += ["", "## Measured in the real app's pixels (shots549.py, test crane, 2560 x 1440)", "",
                "Ground = the most common pixel of the box; text = the pixel furthest from it (the core of a letter).",
                "", row("where", *[t for t in ("dark", "light", "mid")]), row("---", "---", "---", "---")]
        try:
            import numpy as np
            from PIL import Image  # noqa: F401
        except ImportError:
            np = None
        boxes = {   # name: (shot, x0, y0, x1, y1) in window pixels
            "side panel hint 'Ctrl+click a title…'": ("step4", 2272, 186, 2440, 200),
            "side panel step title '2 Structure'": ("step4", 2330, 326, 2380, 342),
            "left panel hint 'Learn the app on…'": ("step4", 8, 328, 150, 342),
            "left panel What's next text": ("step4", 12, 440, 170, 456),
        }
        for name, (shot, x0, y0, x1, y1) in boxes.items():
            cells = []
            for t in ("dark", "light", "mid"):
                p = os.path.join(shots, f"{t}_{shot}.png")
                if np is None or not os.path.exists(p):
                    cells.append("–")
                    continue
                a = np.asarray(Image.open(p).convert("RGB"))[y0:y1, x0:x1].reshape(-1, 3)
                vals, counts = np.unique(a, axis=0, return_counts=True)
                ground = vals[counts.argmax()]
                lum = np.array([C.luminance(C.hexc(tuple(int(x) for x in v))) for v in vals])
                gl = C.luminance(C.hexc(tuple(int(x) for x in ground)))
                far = vals[lum.argmax()] if t == "dark" else vals[lum.argmin()]   # the text's side of the ground
                gh, th = C.hexc(ground), C.hexc(far)
                cells.append(f"{th} on {gh}: {mark(C.contrast(gh, th), TEXT)}")
            out.append(row(name, *cells))
    print("\n".join(out))


if __name__ == "__main__":
    main()
