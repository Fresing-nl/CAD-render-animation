"""Study 0396: writes the pick page tasks/0396_page/index.html from the results (numbers stay the measured ones).

    python3 tasks/0396/make_page.py
"""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
PAGE = os.path.join(HERE, "..", "0396_page")
IMG = os.path.join(PAGE, "img")


def J(name, default=None):
    p = os.path.join(RES, name + ".json")
    return json.load(open(p)) if os.path.isfile(p) else (default if default is not None else {})


E = html.escape
PRE = J("presets")
CHK = J("checks")
CTL = J("controls")
TODAY = J("today")
DEMO = J("scenes_demo")
STRESS = J("scenes_stress")
LOD = J("lod")
GN = J("methods_gn")
BAKE = J("methods_bake")
OCEAN = J("methods_ocean")
DRV = J("methods_driver")
WEB = J("web_sines")
PROBE = J("probe_updates")


def img(name, alt, cap, w=460):
    if not os.path.isfile(os.path.join(IMG, name)):
        return ""
    if name.endswith(".mp4"):
        return (f'<figure style="max-width:{w}px"><video src="img/{name}" controls muted loop playsinline width="{w}">'
                f'</video><figcaption>{cap}</figcaption></figure>')
    return (f'<figure style="max-width:{w}px"><img src="img/{name}" alt="{E(alt)}" width="{w}" loading="lazy">'
            f'<figcaption>{cap}</figcaption></figure>')


def table(head, rows, num=()):
    h = "".join(f"<th>{c}</th>" for c in head)
    body = "".join("<tr>" + "".join(f'<td{" class=n" if i in num else ""}>{c}</td>' for i, c in enumerate(r)) + "</tr>"
                   for r in rows)
    return f'<div class="tbl"><table><tr>{h}</tr>{body}</table></div>'


def row(rows, **kw):
    for r in rows:
        if all(r.get(k) == v for k, v in kw.items()):
            return r
    return {}


# ---------------------------------------------------------------------------------------------- picks
TYPE_WHY = {
    "NORTH_SEA": ("the default for offshore wind and cable lay – most of your users' pictures",
                  "every North Sea picture needs the user to set wind, swell and colour by hand"),
    "ATLANTIC": ("floating wind and west-coast sites: the long swell is what moves a vessel there",
                 "no long ocean swell without typing it"),
    "BALTIC": ("short steep waves and murky green water look different from the North Sea",
               "users take North Sea and change the colour"),
    "HARBOUR": ("quay work and load-out are common pictures; today's Calm is too open-sea for a harbour",
                "harbour pictures keep a small open-sea swell"),
    "FJORD": ("almost glassy dark water for sheltered sites, a beauty-shot look",
              "users take Glassy swell or Lake instead"),
    "TROPICAL": ("warm-sea projects (Asia, Gulf, West Africa) want clear turquoise water",
                 "no clear warm water without setting colour and clarity"),
    "STORM": ("'what if' pictures and weather limits for engineers; pairs with the Storm weather",
              "storms only from From the wind (Beaufort 9 at 100 km fetch: Hs 4.2 m)"),
    "GLASSY": ("the calm morning after a storm: long smooth swell, mirror water – sales pictures",
               "no swell without wind"),
    "LAKE": ("inland water, test ponds, reservoirs (fresh, brown-green, short waves)",
             "lake pictures use the harbour"),
    "SHALLOW": ("cable landfall and sandbanks: the waves feel the bottom (shorter, steeper, slower)",
                "shallow sites look like deep sea"),
    "RIVER": ("only once 0311 M5 gives the river its banks and flow map – the type alone is a flowing lake",
              "rivers wait for 0311 M5 (recommended: leave empty now)"),
}
TYPE_STAR = {"NORTH_SEA", "ATLANTIC", "BALTIC", "HARBOUR", "FJORD", "TROPICAL", "STORM", "GLASSY", "LAKE", "SHALLOW"}

SIMPLE_DEFAULT = {"type", "sea_state", "from", "swell", "moving", "foam", "clarity"}
OUT_DEFAULT = set()

METHODS = [
    ("SINES", "Sum of sines only (today's way, 64 waves)", False,
     "Every PC, no bake, nothing on disk; vessel motion, cables and the 3D page read exactly the same formula.",
     "–",
     "Near the camera the sea is smooth between the waves: the detail is the shader's noise bump (no real chop, the "
     "foam does not follow small breaking crests). Cost grows with every wave."),
    ("MIX", "Mix: sines for the long waves + small FFT tiles for the detail", True,
     "The long waves (95 % of the height) stay sines: no repeat, exact everywhere, cheap for vessel motion and cables; "
     "two small FFT tiles (≈ 118 m and 20 m for the North Sea) baked as a short loop give the chop, sparkle and foam "
     "near the camera.",
     "Why ★: the best of both – the tiles' repeat and loop hide under long waves that never repeat (correlation one "
     "tile away −0.03 instead of 0.99), the bake is 24–52 s on one core and 370–580 MB (Medium), and Low is "
     "today's sea with no bake.",
     "The detail would be the shader's noise bump (Low), or an FFT that repeats."),
    ("FFT", "FFT only (OceanLab / Ocean Physics Pro's way): 3 tiles, seamless loop", False,
     "The classic film-ocean look in one bake; very fast in the view once baked.",
     "–",
     "One big tile holds 97 % of the height: the sea repeats one tile away (0.89–0.99 – a pattern from a drone); a "
     "2-minute loop replays the whole sea in a 10-minute video; vessel motion, cables, the 3D page and 0312's floaters "
     "must read the baked images instead of a formula; 2.3–3.5 GB on disk for a 2-minute loop at Medium, 34 GB for "
     "5 minutes at High."),
    ("OCEAN", "Blender's Ocean modifier", False,
     "Built in, no bake needed, quick.",
     "–",
     "Its waves come from Blender's own C code (its random draws, its spectrum): core/sea.py cannot give the same "
     "height, so vessel motion, cables and the 3D page would not match the drawn sea; no Hs / Tp / swell input; one "
     "tile size per modifier (repeats)."),
]

PAGE_OPTS = [
    ("SINES", "The same sines as the app (all 64 waves, depth, current, sharp crests), today's ripple texture", True,
     "The page shows the sea the app drew (heights match), a few hundred bytes of numbers; a phone sums 64 waves per "
     "vertex easily.",
     "Why ★: the page already draws its sea this way (16 waves today) – it only needs all of them and their own "
     "speeds; format number +1 (0353).",
     "The page keeps 16 deep-water waves: in a shallow / current / swell sea it no longer matches the app."),
    ("SINES_DETAIL", "As ★ plus a short looping detail picture (a normal-map loop of 64 small frames, ~2 MB)", False,
     "Closer to the app's Medium near the camera.",
     "–",
     "2 MB more per page for a look most phone screens do not show."),
    ("TODAY", "Leave the page as it is", False, "No work.", "–",
     "Ocean types with swell, depth or current look different on the page than in the app."),
]

TASKS = [
    ("S0", "The hull foam's cost on big models", "Sea · Opus · Medium · small · can start now",
     True, "On the stress model (11,228 parts) a moving sea costs ~{drv} a frame of playback whatever its detail. Probed: "
     "not the water's time drivers (muted or removed: the same), not the Python frame handlers, not the hull foam's "
     "Geometry Nodes modifier alone – but with the hull-foam object (1,331 points) hidden the frame costs {hf} ms "
     "(still sea {still} ms). Find what the hull foam drags into every frame and cut it.",
     "Gain measured: {drvgain}. Nothing changes in the look."),
    ("S1", "The sea's one description (core): Spec, rows with their own speed, 64 waves, depth, current, swells, "
           "sharp crests, Beaufort / sea state / Hs + Tp, the 5 % check", "Sea · Opus · High · M · after the picks",
     True, "core/sea.py keeps being the one place: a sea = the Spec of this study; Calm / Rough / From the wind are "
     "exactly today's (28 waves, seed 107, deep water) until the user picks a type – old projects look the same. Height, "
     "slope and orbital speed at any (x, y, t) as drawn, the crest push undone (0312's floaters read it).",
     "Everything else builds on it."),
    ("S2", "Ocean types + the panel (Simple | More) + presets saved Mine / Department / Company",
     "Sea · Opus · Medium · M · after S1", True,
     "The ticked types, the controls where you put them, a Locations kind 'Sea presets' (0272, .frsetup) like 0312's "
     "vessels; tour stop, PC-check line, function entry, guide.", "The sales person's one click."),
    ("S3", "Vessel motion, Vessel at work and cables follow the new sea", "Sea · Opus · High · M · after S1, 0376",
     True, "0085's tables from the type's own swell (today vessel motion adds its own), ω per wave (depth, current), "
     "the current's drag on sea cables (0374) and drift of the wake (0154).",
     "Without it a vessel rocks on a sea it does not see."),
    ("S4", "FFT detail tiles: bake to the project's sea cache, Low / Medium / High, white caps from the squeezed water",
     "Sea · Opus · High · M · after S1", True,
     "Baked next to the project (rebuilt, never saved in it), read by Geometry Nodes and the shader, DWAA-compressed; "
     "Low = no bake (today's look); foam where the surface is squeezed (Jacobian) and fading.",
     "The chop and sparkle near the camera."),
    ("S5", "The fine sea follows the camera; a curved horizon", "Sea · Opus · Medium · S · after S1 (or before S4)",
     True, "The fine rings round the camera's ground point (snapped 0.5 m) plus today's round the model; the far sea "
     "bends down with the earth instead of rising – it removes the grey band at the horizon (found here: the rising "
     "rim reflects the world's grey ground).", "Drone and long shots get waves where the camera looks."),
    ("S6", "One bigger wave", "Sea · Opus · Medium · S · after S1", False,
     "A focused wave group at a time and place: ~2 x Hs there, the sea as it was elsewhere; the panel says how rare "
     "such a wave is at sea.", "For dramatic pictures; not a statistic."),
    ("S7", "The 3D page draws the same sea", "Web 3D · Opus · Medium · S · after S1, 0382", True,
     "All the waves with their own speeds, the crest push, the type's colours; the page's format number +1.",
     "The page matches the app again."),
    ("S8", "River (with 0311 M5)", "Sea + Surroundings · Opus · High · after 0311's M5 picks", False,
     "Flow map from the banks, ripples carried by the flow, standing waves behind piles and rocks, foam lines.",
     "Waits for 0311."),
]


def esc_attr(s):
    return E(s, quote=True)


def picks_types():
    out = []
    for t in PRE.get("types", []):
        tid = t["id"]
        why_tick, why_leave = TYPE_WHY[tid]
        star = tid in TYPE_STAR
        sw = ", ".join(f"swell {s['hs']} m {s['tp']} s" for s in t["swells"]) or "no swell"
        cur = f", current {t['current']['speed']} m/s" if t["current"]["speed"] else ""
        pic = f'img/type_{tid.lower()}.jpg'
        im = (f'<img src="{pic}" alt="{esc_attr(t["title"])}" width="300" loading="lazy">'
              if os.path.isfile(os.path.join(PAGE, pic)) else "")
        out.append(f'''<section class="item"><label class="pick"><input type="checkbox" name="type" value="{tid}"{" checked" if star else ""}>
{"<span class=star>★</span>" if star else ""}</label><div class="body"><h3>{E(t["title"])} <span class="tag">Beaufort {t["wind_bft"]} ·
Hs {t["hs_total"]} m · sea state {t["sea_state"]} ({E(t["sea_state_name"])}) · {sw} · depth {t["depth"]:.0f} m{cur} ·
clarity {t["clarity"]:.0f} m · light: {", ".join(w.replace("_", " ").title() for w in t["weather"])}</span></h3>
<div class="pics">{im}<div><p>{E(t["what"])}</p>
<p class="why"><b>Tick:</b> {E(why_tick)}. <b>Leave empty:</b> {E(why_leave)}.{" <b>Why ★:</b> a common kind of site for your users." if star else ""}</p></div></div></div></section>''')
    return "\n".join(out)


def picks_controls():
    rows = []
    for c in CTL.get("controls", []):
        k = c["key"]
        d = "Simple" if k in SIMPLE_DEFAULT else "More"
        radios = "".join(f'<label><input type="radio" name="ctl_{k}" value="{v}"{" checked" if v == d else ""}> {v}</label> '
                         for v in ("Simple", "More", "Out"))
        rows.append(f'''<tr><td><b>{E(c["label"])}</b><br><span class="d">{E(c["range"])}</span></td><td>{E(c["tooltip"])}
<br><span class="d">Others follow: {E(", ".join(c["follow"]))} · bake again: {E(c["rebake"])}</span></td><td class="r">{radios}</td></tr>''')
    return ('<div class="tbl"><table class="ctl"><tr><th>Control</th><th>Tooltip (draft) · who must follow it</th>'
            '<th>Where</th></tr>' + "".join(rows) + "</table></div>")


def radio_group(name, opts):
    out = []
    for key, title, star, tick, why, leave in opts:
        out.append(f'''<section class="item"><label class="pick"><input type="radio" name="{name}" value="{key}"{" checked" if star else ""}>
{"<span class=star>★</span>" if star else ""}</label><div class="body"><h3>{E(title)}</h3>
<p class="why"><b>Tick:</b> {E(tick)} {("<b>" + E(why.split(":")[0]) + ":</b>" + E(":".join(why.split(":")[1:]))) if why != "–" else ""}
<b>Leave empty:</b> {E(leave)}</p></div></section>''')
    return "\n".join(out)


def picks_tasks(drv_txt, gain_txt, hf="?", still="?"):
    out = []
    for key, title, tag, star, text, gain in TASKS:
        text = text.replace("{drv}", drv_txt).replace("{hf}", str(hf)).replace("{still}", str(still))
        gain = gain.replace("{drvgain}", gain_txt)
        out.append(f'''<section class="item"><label class="pick"><input type="checkbox" name="task" value="{key}"{" checked" if star else ""}>
<b>{key}</b> {"<span class=star>★</span>" if star else ""}</label><div class="body"><h3>{E(title)} <span class="tag">{E(tag)}</span></h3>
<p>{E(text)}</p><p class="why"><b>Tick:</b> {E(gain)} <b>Leave empty:</b> {"the later tasks that need it wait" if key in ("S1",) else "the rest works without it"}.{" <b>Why ★:</b> part of the smallest set that gives the owner's three wishes (presets, full control, speed)." if star else ""}</p></div></section>''')
    return "\n".join(out)


def budgets():
    rows = [
        ("LOW", "Low", True, "No bake: 64 sines + the shader's ripples (today's look, now with every control). Any PC, the "
         "render queue at once.", "Why ★: the fallback that always works (a client's PC, a quick look)."),
        ("MEDIUM", "Medium (default)", True, "64 sines + 2 detail tiles 256 × 256, 30 s loop: bake {mb} s, {mmb} MB.",
         "Why ★: the detail near the camera at a cost a usual PC does not notice."),
        ("HIGH", "High", False, "2 detail tiles 512 × 512, 60 s loop: bake {hb} s, {hmb} MB.",
         "Why not ★: close-ups only (a crate, a ladder at the waterline) – 4.5 GB next to the project is a lot; a "
         "30 s loop with DWAA would be about 1.5 GB (expected)."),
    ]
    med = row(BAKE.get("rows", []), type="NORTH_SEA", mode="mix", budget="MEDIUM", codec="DWAA") or \
        row(BAKE.get("rows", []), type="NORTH_SEA", mode="mix", budget="MEDIUM")
    hi = row(BAKE.get("rows", []), type="NORTH_SEA", mode="mix", budget="HIGH")
    out = []
    for key, title, star, text, why in rows:
        text = text.replace("{mb}", str(int(med.get("loop_bake_s_one_core", 0)) or "?")).replace(
            "{mmb}", str(int(med.get("loop_mb", 0)) or "?")).replace("{hb}", str(int(hi.get("loop_bake_s_one_core", 0)) or "?")).replace(
            "{hmb}", str(int(hi.get("loop_mb", 0)) or "?"))
        out.append(f'''<section class="item"><label class="pick"><input type="checkbox" name="budget" value="{key}"{" checked" if star else ""}>
{"<span class=star>★</span>" if star else ""}</label><div class="body"><h3>{E(title)}</h3><p class="why"><b>Tick:</b> {E(text)} <b>{E(why.split(":")[0])}:</b>{E(why.split(":", 1)[1])}
<b>Leave empty:</b> that level is not offered.</p></div></section>''')
    return "\n".join(out)


def main():
    t_hull = row(TODAY.get("rows", []), detail="DETAILED", state="ROUGH", vessel_motion=False)
    s_rows = STRESS.get("rows", [])
    st_made, st_still, st_simple = (row(s_rows, case="as made").get("frame_ms"), row(s_rows, case="moving waves off").get("frame_ms"),
                                    row(s_rows, case="Simple detail").get("frame_ms"))
    drv_txt = f"{st_simple - st_still:.0f} ms" if st_simple and st_still else "?"
    gain_txt = (f"stress model, Simple moving sea: {PROBE.get('frame_ms_as_made', '?')} ms → about "
                f"{PROBE.get('frame_ms_drivers_removed_hull_foam_hidden', '?')} ms a frame (the hull foam hidden, as a bound)")
    types_rows = []
    for r in CHK.get("types", []):
        f = lambda v: f"{100 * v:+.0f} %"
        types_rows.append([r["id"].replace("_", " ").title(), r["hs_typed"], r["tp_typed"],
                           f"{f(r['sines28']['hs_err'])} / {f(r['sines28']['tp_err'])}",
                           f"{f(r['sines64']['hs_err'])} / {f(r['sines64']['tp_err'])}",
                           f"{f(r['fft']['hs_err'])} / {f(r['fft']['tp_err'])}"])
    bft_rows = [[r["bft"], r["wind_ms"], r["hs_100km"], r["tp_100km"], r["code_100km"], r["hs_open"], r["tp_open"], r["code_open"]]
                for r in PRE.get("beaufort", [])]
    wmo_rows = [[r["code"], E(r["name"]), f'{r["hs_from"]}–{r["hs_to"]}', r["hs_used"], r["tp_used"]] for r in PRE.get("wmo", [])]
    gn_rows = [[E(r["case"]), r.get("sea_vertices"), r.get("gn_nodes"), r.get("material_nodes"), r.get("frame_ms"),
                r.get("frame_ms_camera_moving"), r.get("cycles_960x540_48spp_s"), r.get("eevee_960x540_s")]
               for r in GN.get("rows", [])]
    bake_rows = [[r["type"].replace("_", " ").title(), r["mode"], r["budget"], r["codec"], f'{r["n"]}²',
                  " / ".join(f"{v:.0f}" for v in r["tiles"]), r["loop_s"], r["per_frame_ms"], r["mb_per_frame"],
                  r["loop_bake_s_one_core"], r["loop_mb"]] for r in BAKE.get("rows", [])]
    ocean_rows = [[r["resolution"], r["spatial_size"], r["modifiers"], r["vertices"], r["frame_ms"]] for r in OCEAN.get("rows", [])]
    web_rows = [[r["waves"], r["vertices"], f'{r["ms"]:.1f}'] for r in WEB.get("rows", [])]
    rep = CHK.get("repeat", {}).get("ways", {})
    rep_rows = [[E(k), " / ".join(f"{v:.0f}" for v in w.get("sizes", [])) or "–",
                 ", ".join(f"{a}: {b:+.2f}" for a, b in w["correlation"].items()), w.get("fft_share_of_energy", "–")]
                for k, w in rep.items()]
    grp_rows = [[r["gamma"], r["run_length"], r["groupiness_factor"], r["h_max_over_hs"]] for r in CHK.get("groups", [])]
    chop_rows = [[r["id"].replace("_", " ").title(), r["hs"], r["lam_max"], r["biggest_push_m"]] for r in CHK.get("chop", [])]
    swim = LOD.get("swim_rings_camera", {})
    swim_rows = [[k, v["ring_spacing_m"], v["swim_mm_max"], v["swim_mm_rms"], v["mesh_error_mm_rms"]] for k, v in swim.items()]
    crack = LOD.get("crack_mm_clipmap_without_morph", {})
    rogue = CHK.get("rogue", {})
    dep = CHK.get("depth", {})
    dep_rows = [[r["tp"], r["depth"], r["wavelength"], r["deep_wavelength"], r["speed"], r["deep_speed"], r["tma_factor_at_peak"]]
                for r in dep.get("depth", [])]
    cur_rows = [[r["current_along_waves"], r["period_in_the_water"], r["period_seen_from_a_fixed_point"]] for r in dep.get("current", [])]
    tma = dep.get("tma_bft5_8m", {})

    types_imgs = "".join(img(f"type_{t['id'].lower()}.jpg", t["title"], E(t["title"]) + f" – Hs {t['hs_total']} m", 340)
                         for t in PRE.get("types", []))
    ctl_pairs = [("hs1", "hs35", "Wave height Hs 1.0 m → 3.5 m (Tp kept)"), ("tp5", "tp95", "Period Tp 5 s → 9.5 s (Hs kept)"),
                 ("spread2", "spread40", "Crest length: short, confused (s 2) → long (s 40)"),
                 ("gamma1", "gamma7", "Wave groups γ 1 (even) → 7 (sets)"),
                 ("swell_head", "swell_beam", "Swell from ahead → from the side (0.6 m, 9 s)"),
                 ("chop0", "chop1", "Sharp crests 0 % → 100 % (never folds)"), ("base", "depth8", "Deep → 8 m deep (the waves feel the bottom)"),
                 ("base", "rogue", "Without → with one bigger wave (2.2 x Hs, front left)")]
    ctl_imgs = "".join(f'<div class="pair"><p class="d">{E(cap)}</p><div class="pics">'
                       f'{img(f"ctl_{a}.jpg", cap + " before", "before", 320)}{img(f"ctl_{b}.jpg", cap + " after", "after", 320)}</div></div>'
                       for a, b, cap in ctl_pairs)
    clips = "".join(img(f"clip_{n}.mp4", n, cap, 460) for n, cap in (
        ("north_sea", "North Sea, mix (Medium), 6 s"), ("storm", "Storm, mix (Medium), 6 s"), ("glassy", "Glassy swell, 6 s")))
    methods_imgs = "".join(img(f"method_{m}.jpg", m, cap, 320) for m, cap in (
        ("sines", "Sines only (28, today's way)"), ("fft", "FFT only (3 tiles)"), ("mix", "Mix ★ (35 sines + 2 FFT tiles)")))

    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sea round two</title><style>
:root{{--bg:#fff;--fg:#1c2330;--mut:#5b6573;--line:#d5dae1;--card:#f5f7fa;--acc:#479B29;--warn:#b54708}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#16191f;--fg:#e6e9ee;--mut:#9aa4b2;--line:#323946;--card:#1e232b;--warn:#f79009}}}}
:root[data-theme="dark"]{{--bg:#16191f;--fg:#e6e9ee;--mut:#9aa4b2;--line:#323946;--card:#1e232b;--warn:#f79009}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,Segoe UI,sans-serif}}
main{{max-width:1100px;margin:0 auto;padding:16px}}h1{{font-size:1.5rem}}h2{{margin-top:2.2rem;border-bottom:2px solid var(--acc);font-size:1.2rem}}
.card{{border:1px solid var(--line);background:var(--card);border-radius:8px;padding:12px;margin:12px 0}}
.item{{display:flex;gap:12px;border:1px solid var(--line);background:var(--card);border-radius:8px;padding:12px;margin:12px 0}}
.pick{{flex:0 0 52px;font-size:1.1rem}}.pick input{{width:20px;height:20px}}.star{{color:var(--acc)}}
.body{{flex:1;min-width:0}}h3{{margin:0 0 6px;font-size:1rem}}.tag{{font-weight:normal;color:var(--mut);font-size:.85rem}}
.why{{color:var(--mut);font-size:.92rem;margin:4px 0}}.why b{{color:var(--fg)}}
.pics{{display:flex;gap:10px;flex-wrap:wrap;align-items:flex-start;margin-top:8px}}.pics p{{margin:0 0 6px}}
.pics>div{{flex:1;min-width:220px}}
figure{{margin:0;max-width:100%}}img,video{{max-width:100%;height:auto;border:1px solid var(--line);display:block}}
figcaption,.d{{font-size:.85rem;color:var(--mut)}}
.tbl{{overflow-x:auto;margin:8px 0}}table{{border-collapse:collapse;font-size:.9rem;min-width:520px}}
th,td{{border:1px solid var(--line);padding:4px 8px;text-align:left;vertical-align:top}}th{{background:var(--card)}}
td.n{{text-align:right;white-space:nowrap}}td.r{{white-space:nowrap}}td.r label{{display:block}}
.ctl td:nth-child(2){{min-width:280px}}.pair{{margin:10px 0}}
#bar{{position:sticky;bottom:0;background:var(--bg);border-top:2px solid var(--acc);padding:10px 0;display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
#bar code{{flex:1;min-width:0;word-break:break-word;font-size:.85rem}}#bar button{{font:inherit;padding:6px 16px;cursor:pointer}}
@media(max-width:600px){{.pick{{flex-basis:36px}}.item{{padding:10px;gap:8px}}#bar code{{max-height:4.6em;overflow-y:auto;font-size:.75rem}}}}
</style></head><body><main>
<h1>The sea, round 2 (study 0396)</h1>
<div class="card"><b>In short.</b> Today's sea is one good recipe with three choices (Calm, Rough, From the wind). This study makes
<b>one description of the sea</b> that holds everything you asked for: <b>11 ocean types</b> in one click, <b>how rough</b> typed as
Beaufort, as sea state or as wave height + period (the same sea three ways), and <b>every wave control</b> in a "More" fold – period,
direction, crest length, wave groups, two swells, sharp crests that never fold, current, depth, one bigger wave, foam, a look-only height
scale. It is drawn the way the app draws it today – a sum of sine waves, now 64 of them, each with its own speed (depth, current) – plus,
on Medium and High, <b>two small FFT tiles</b> baked in about half a minute for the chop and sparkle near the camera (the "mix").
Measured on the web machine: the made sea gives back the typed <b>Hs and Tp within 5 %</b> for every type with 64 waves (28 waves miss by
up to 20 % on swell seas); the FFT-only way of OceanLab / Ocean Physics Pro <b>repeats one tile away</b> (0.9–1.0 alike) and the
long waves must stay sines; and the moving sea on the 11,228-part stress model costs about <b>{drv_txt} a frame that comes from the hull foam's
object</b>, not the waves (hidden: {PROBE.get("frame_ms_drivers_removed_hull_foam_hidden", "?")} ms – S0). Below: pictures, what was measured, and the picks – each with what ticking or leaving it
empty means. ★ = recommended. Invented models only; the example products were read on their own pages (no code).</div>

<h2>1 · Pictures</h2>
<p class="d">Blender 5.2.3 (as a Python module), Cycles on the processor, 960 × 540, 48 samples; the same camera (14 m up, 180 m from an
invented 124 m hull), the same sun and sky for every type – so the water's look differs only by the sea (in the app each type also
pairs with a weather / light preset, named beside it). The prototype's own shader: not tuned like the app's. Frame 73 (3 s). The hull stands still (no vessel motion in the prototype): in the Storm the sea runs over its deck.</p>
<div class="pics">{types_imgs}</div>
<h3>Clips</h3><p class="d">640 × 360, 16 samples, 12 pictures a second.</p><div class="pics">{clips}</div>

<h2>2 · Pick: the ocean types to keep</h2>
<p class="d">Each type sets the wind sea (from a wind + fetch, the app's own spectrum), its swells, the depth, the water's colour and
clarity, and names the weather presets of 0109 it suits. Numbers in <code>tasks/0396/results/presets.json</code>.</p>
{picks_types()}

<h2>3 · Pick: where each control goes (Simple | More | Out)</h2>
<p class="d">Simple = in the panel; More = in its "More" fold (engineers, animators); Out = not offered. Tooltips are drafts in the app's
style. "Others follow": VM vessel motion (0085), VW Vessel at work (0154), CB cables into the sea (0374) / seabed (0081), WEB the 3D page,
PHY 0312's floaters and vessels.</p>
{picks_controls()}
<h3>The control sheet: one control changed at a time</h3>
<p class="d">North Sea type, mix, 640 × 360, 32 samples. The base picture is the North Sea type as above.</p>
{ctl_imgs}

<h2>4 · Pick: how the sea is made (D)</h2>
<div class="pics">{methods_imgs}</div>
{radio_group("method", METHODS)}
<h3>Pick: the quality levels offered (with the mix)</h3>
{budgets()}

<h2>5 · Pick: the 3D page (E)</h2>
{radio_group("page", PAGE_OPTS)}

<h2>6 · Pick: build tasks (G)</h2>
<p class="d">Every build task adds its tour stop, PC-check line, function entry and guide section (CLAUDE.md section 6). The Sea lane is free
today (0375 done); S0 can run beside the 29 Nov wave.</p>
{picks_tasks(drv_txt, gain_txt, PROBE.get("frame_ms_drivers_removed_hull_foam_hidden", "?"), PROBE.get("frame_ms_still_sea", "?"))}

<h2>7 · What was measured</h2>
<h3>A · Today's sea</h3>
<p>The sea of task 0109: 28 travelling sine waves from a JONSWAP / Pierson–Moskowitz spectrum, cos-2s spread, fetch fixed at 100 km,
deep water; three choices (Calm = Beaufort 3, Hs 0.42 m; Rough = Beaufort 6, Hs 2.36 m; From the wind); Detailed: Geometry Nodes on
{t_hull.get("sea_vertices", "?")} points round the model ({t_hull.get("gn_nodes", "?")} nodes), the shader's normals to the horizon
({t_hull.get("material_nodes", "?")} nodes); white caps calibrated to Monahan's share; colours of the North Sea only.
Cost per frame (frame_set, no drawing): invented 124 m hull, Detailed Rough <b>{t_hull.get("frame_ms", "?")} ms</b> (still sea 0.01 ms);
Cycles still 960 × 540 {t_hull.get("render_cycles_s", "?")} s, EEVEE (software GL) {t_hull.get("render_blender_eevee_s", "?")} s.
Public demo (small form, Simple, Calm): {row(DEMO.get("rows", []), case="as made").get("frame_ms", "?")} ms with the sea,
{row(DEMO.get("rows", []), case="plain sky, no sea").get("frame_ms", "?")} ms with a plain sky.
<b>Stress model (11,228 parts, Draft): Detailed Rough {st_made} ms, still sea {st_still} ms, Simple {st_simple} ms</b> – the Simple sea
has 1,500 points, so the ~{drv_txt} is not the waves. Probed (<code>probe_updates.py</code>): muting or removing the water's time drivers
changes nothing ({PROBE.get("frame_ms_material_drivers_removed", "?")} ms), switching the hull foam's Geometry Nodes off changes
nothing, hiding the hull-foam object (1,331 points) gives {PROBE.get("frame_ms_drivers_removed_hull_foam_hidden", "?")} ms (S0).
Also found: the coolant liquid's frame handler (<code>liquid._on_frame_pre</code>) costs
{list(PROBE.get("handler_ms_per_frame_still_sea", {}).values())[:1] or "?"} ms a frame on this model with no liquid in the project
(not the sea's – an open point for the Coolant lane). A grey band shows at the horizon from 14–28 m camera heights: today's far rim rises 400 m and reflects the world's grey ground (S5).
The 3D page draws only the 16 longest waves with deep-water speed.</p>
<div class="pics">{img("today_rough_cycles.jpg", "today's Rough sea, Cycles", "Today's Rough sea (Detailed), Cycles – note the grey band at the horizon", 400)}{img("today_rough_eevee.jpg", "today's Rough sea, EEVEE", "The same in EEVEE", 400)}</div>
<h3>B · The same sea three ways</h3>
{table(["Beaufort", "wind m/s", "Hs 100 km", "Tp 100 km", "sea state", "Hs open sea", "Tp open sea", "sea state"], bft_rows, num=range(8))}
<p class="d">Hs from the app's own wind spectrum (fetch 100 km = today's sea; "open sea" = fully developed). Typed back in as Hs + Tp + γ
the spectrum is the same (largest difference 0.0 %). The WMO sea state table and the Hs / Tp a sea state number gives:</p>
{table(["code", "name", "Hs range m", "Hs used", "Tp used"], wmo_rows, num=(0, 3, 4))}
<p class="d">A typed Hs + Tp is checked against the breaking steepness (DNV-RP-C205: Hs / Lp ≤ 1/15 at Tp ≤ 8 s … 1/25 at 15 s): a warning,
never a refusal.</p>
<h3>C · Is it realistic? Hs / Tp measured back from the made sea (error vs typed)</h3>
{table(["type", "Hs typed", "Tp typed", "28 sines Hs / Tp", "64 sines Hs / Tp", "FFT Hs / Tp"], types_rows, num=(1, 2))}
<p class="d">16–48 points, 30 min of sea (sines) or one whole loop (FFT). 64 sines pass 5 % everywhere but the river, whose period from a
fixed point is shortened by its 1.5 m/s current – the Doppler effect, the right answer (the check compares the period in the water).
28 sines miss up to 20 % on swell seas (only 7 waves per swell). In its first run the FFT missed 25–34 % on the four seas with
a current –
a fault of the prototype this check found (the two halves of each wave pair took the same speed) – fixed, and the table
is the run after the fix: the FFT is within 5 % on Hs except the Lake (−5 %) and the River; its Tp misses up to 11 % (North Sea)
because a loop only has periods that fit it whole (steps of 1/120 Hz) and a tile only a few long waves.</p>
{table(["γ (wave groups)", "mean run of high waves", "groupiness factor", "highest wave / Hs (3 h)"], grp_rows, num=range(4))}
<p class="d">More γ = longer runs of high waves (Goda's measure; 1.4 → 1.8), as at sea. The groupiness factor of a 64-wave sum hardly
moves: wave groups are a real but modest effect.</p>
{table(["type", "Hs m", "crest push limit (λ)", "largest push m"], chop_rows, num=(1, 2, 3))}
<p class="d">The crest push that never folds the surface, per type (Jacobian ≥ 0.15 everywhere, worst case of all tiles together); the
slider is 0–100 % of it.</p>
<p><b>One bigger wave:</b> a focused group (40 extra waves of the sea's own spectrum, crests meeting at one time and place) gives a wave of
{rogue.get("group_alone_wave_over_hs", "?")} x Hs by itself; on top of the sea {rogue.get("with_the_sea_over_hs", {}).get("min", "?")}–{rogue.get("with_the_sea_over_hs", {}).get("max", "?")}
x Hs (mean {rogue.get("with_the_sea_over_hs", {}).get("mean", "?")}, 20 seas); elsewhere it adds {rogue.get("group_rms_elsewhere_m", "?")} m rms.
At sea (Rayleigh) a wave over 2 x Hs comes once in {rogue.get("rayleigh", {}).get("one_in", "?")} waves – about every 5 h at one point at
Tp 8 s; the most likely highest of 1,000 waves is {rogue.get("rayleigh", {}).get("h_max_likely", "?")} m at Hs 2 m (1.86 x Hs).</p>
<p><b>Depth and current</b> (finite-depth dispersion, TMA):</p>
{table(["Tp s", "depth m", "wavelength m", "deep m", "speed m/s", "deep m/s", "TMA at the peak"], dep_rows, num=range(7))}
{table(["current along the waves m/s", "period in the water s", "period seen from a fixed point s"], cur_rows, num=range(3))}
<p class="d">A Beaufort 5 sea from 80 km over 8 m of water: Hs {tma.get("hs_deep", "?")} m in deep water, {tma.get("hs_8m", "?")} m with
the bottom (TMA, x {tma.get("ratio", "?")}).</p>

<h3>D · Ways of making it</h3>
{table(["way", "points", "GN nodes", "material nodes", "ms / frame", "ms / frame, camera moving", "Cycles s", "EEVEE s"], gn_rows, num=range(1, 8))}
<p class="d">North Sea (Hs 2.05 m); invented hull + sea + camera; best of 2 x 40 frames (frame_set, no drawing); Cycles 960 × 540 48
samples on the processor; EEVEE through software GL (no graphics card – your RTX 3090 is much faster, not measured here). The
prototype's sines also push the crests sideways (twice the nodes of today's: 28 sines cost 17 ms here, today's 9 ms). The cost grows
with every wave: 56 → 29 ms, 112 → 66 ms a frame. The 6.2 s Cycles time of 112 sines is not trusted (a 1,432-node shader; its picture
was not kept). 64 sines are the proposal: about 33 ms here on 78,000 points (expected from the 56 and 112 runs, not measured) – S5's camera rings can use fewer points.</p>
{table(["sea", "way", "level", "codec", "size", "tiles m", "loop s", "ms / frame", "MB / frame", "bake s (1 core)", "MB on disk"], bake_rows, num=range(4, 11))}
<p class="d">48 frames baked and timed (NumPy FFT on one core + Blender's EXR writer, RGBA half float), the loop extrapolated. The FFT
work splits over cores (one frame per helper); OceanLab states "well under a minute" for 240 frames at 256 on a desktop.</p>
{table(["sizes", "repeat check (1 = the same sea one tile further)", "FFT's share of the height²"][:0] + ["way", "tiles m", "correlation one tile away", "FFT's share of the energy"], rep_rows)}
<p class="d">A big tile holds nearly all the height: 6 or even 20 x the peak wavelength still repeats (0.88–0.99). In the mix the tiles hold
5 % and nothing repeats.</p>
{table(["Ocean modifier resolution", "spatial size m", "modifiers", "points", "ms / frame"], ocean_rows, num=range(5))}
<p class="d">Blender's Ocean modifier in Displace mode on the prototype's rings (its own FFT every frame). Fast, but core/sea.py cannot
give its heights (see the pick).</p>
<h4>Level of detail to the horizon</h4>
{table(["distance", "ring spacing m", "swim max mm", "swim rms mm", "mesh vs exact rms mm"], swim_rows, num=range(1, 5))}
<p class="d">Rings round the camera, snapped to 0.5 m: when the camera moves the drawn surface at a fixed point changes by at most
5 cm at 150–300 m (less than a pixel there) – no visible swimming. A square clipmap would not swim at all, but without morphing its
level borders open cracks of {crack.get("coarse spacing 8.0 m", "?")} mm (8 m cells): it needs CDLOD morphing – more work for no visible
gain here. The far sea bends down by the earth's curvature (r² / 2R): the horizon is where the eye expects it, with no rim.</p>

<h3>E · The 3D page</h3>
{table(["waves", "vertices", "ms / frame (software GL)"], web_rows, num=range(3))}
<p class="d">The page's sea is the same sines in a vertex shader (16 today). Measured in Chromium with software GL on the web machine's
processor – a ratio, not a phone; on any phone's graphics chip 64 waves on ~50,000 points are a small share of a frame (an expectation,
not measured). Data: 64 waves x 6 numbers ≈ 3 KB in the page. An FFT on the page (GPU compute in WebGL) would be a new renderer: not
worth it while the long waves are sines.</p>

<h3>F · Hand-over</h3>
<p><b>To 0312 (floaters, vessels, shore, under water):</b> the sea is rows (amp, direction, k, phase, ω) + optional detail tiles. core
gives, per point and time: height as drawn (the crest push undone by 3–5 fixed-point steps; the detail tiles read from the bake by the same
bilinear rule as Geometry Nodes – a floater under 5 m feels the detail: ~0.1 m rms on the North Sea), slope, and orbital velocity of the
sines (a ω e^(kz) in deep water, the cosh form in finite depth). Every row carries its own ω, so 0312's per-wave shore tables (refraction,
shoaling, breaking at ≈ 1.3 Hs depth) fit unchanged. A travelling vessel (0312 B) reads the same rows at its place per frame.</p>
<p><b>To 0311 M5 (water in the surroundings maker):</b> Lake, Harbour and Fjord serve as they are (a pond = Lake with a short fetch);
a canal = Harbour + a current. A river needs what a sea does not: water bounded by its banks (not to the horizon), a flow map (speed and
direction per point, from the banks and the bed), ripples carried along the flow (two offset phases blended), standing waves behind
piles and rocks, foam lines along the banks, and a water level that follows the bed downstream. The type "River" here is only its wind
ripples and colour.</p>

<h3>The example tools (their own pages)</h3>
<p class="d">OceanLab: 9 ocean types, Beaufort 0–12, swell height / length / angle, alignment, choppiness, depth, seed, 128 / 256 / 512, a
three-cascade FFT baked to three image sequences next to the .blend (240 frames at 256 "well under a minute", ~100 MB), one mesh to 20 km,
3 foam layers, Float keys; no hull physics, surf or under water. Ocean Physics Pro: 10 water types, Hs, peak wavelength, spread, swell,
chop, current; FFT in 3 cascades as seamless loops of 21–142 s (not saved in the .blend: flat without the add-on) or Gerstner; LOD rings
shared with the physics; Low / Medium / High. Blender's manual page of the Ocean modifier was refused (403) on the web machine; the lead
may fetch it. Details: <code>tasks/0396/research.md</code>.</p>

<div id="bar"><code id="line"></code><button id="copy">Copy</button></div>
</main>
<script>
function vals(sel){{return [].slice.call(document.querySelectorAll(sel)).map(function(e){{return e.value}})}}
function upd(){{
  var types=vals('input[name=type]:checked'), budgets=vals('input[name=budget]:checked'), tasks=vals('input[name=task]:checked');
  var m=document.querySelector('input[name=method]:checked'), p=document.querySelector('input[name=page]:checked');
  var simple=[],more=[],out=[];
  [].slice.call(document.querySelectorAll('input[type=radio][name^=ctl_]:checked')).forEach(function(e){{
    var k=e.name.slice(4); (e.value==='Simple'?simple:e.value==='More'?more:out).push(k);}});
  document.getElementById('line').textContent='0396 pick: types '+(types.join(',')||'none')+'; simple '+(simple.join(',')||'none')+
    '; more '+(more.join(',')||'none')+'; out '+(out.join(',')||'none')+'; method '+(m?m.value:'none')+'; levels '+(budgets.join(',')||'none')+
    '; page '+(p?p.value:'none')+'; tasks '+(tasks.join(',')||'none');
}}
document.querySelectorAll('input').forEach(function(e){{e.addEventListener('change',upd)}});upd();
document.getElementById('copy').onclick=function(){{var t=document.getElementById('line').textContent,b=this;
function done(){{b.textContent='Copied';setTimeout(function(){{b.textContent='Copy'}},1500)}}
if(navigator.clipboard){{navigator.clipboard.writeText(t).then(done,function(){{prompt('Copy this line:',t)}})}}else{{prompt('Copy this line:',t)}}}};
</script></body></html>'''
    os.makedirs(PAGE, exist_ok=True)
    with open(os.path.join(PAGE, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    print("wrote", os.path.join(PAGE, "index.html"), len(page))


if __name__ == "__main__":
    main()
