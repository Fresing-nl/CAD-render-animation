# task 0645: the pick page's text and sections; exec'd by make_page.py (which defines jpg, fig, pair, radios, by …)

CROP_FEET = "640x360+520+560"        # 100 % crop of the crane's base corner in the 1920 x 1080 sharpness series


def _r(d, k="render_s"):
    return None if not d else d.get(k)


def ratio(after, before) -> str:
    a, b = _r(after), _r(before)
    if not a or not b:
        return "–"
    x = a / b
    flag = ' class="bad"' if x > 1.3 else ""
    return f"<span{flag}>{x:.2f} ×</span>"


HEAD = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>0645 · The 360° photo background, round 2 – pick page</title>
<style>
:root{color-scheme:light}html,body{background:#fff}
body{font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:#1d232a;margin:0;padding:0 16px 120px}
main{max-width:1200px;margin:0 auto}
h1{font-size:26px;margin:24px 0 4px}h2{margin-top:40px;border-bottom:2px solid #e2e6ea;padding-bottom:4px}
h3{margin:22px 0 6px}h3 small{font-weight:400;color:#6a737d;font-size:14px}
.note{color:#4b545c;font-size:14px}.judge{color:#7a3b00}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}.row3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}
.row4{display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:8px}
figure{margin:0}figure img{width:100%;height:auto;display:block;border:1px solid #d8dde2;border-radius:4px}
figcaption{font-size:13px;color:#4b545c;margin-top:2px}
section{padding:6px 0 14px;border-bottom:1px solid #eef0f2}
.pick{display:flex;flex-wrap:wrap;gap:6px 14px;background:#f5f7f9;border:1px solid #e2e6ea;border-radius:6px;
padding:8px 10px;margin:8px 0}
.pick label{white-space:nowrap}.tablewrap{overflow-x:auto}
table.t{border-collapse:collapse;width:100%;font-size:14px}table.t td,table.t th{border:1px solid #dfe3e7;
padding:4px 6px;text-align:left;vertical-align:top}table.t th{background:#f5f7f9}
td.ok{background:#e8f5e9}td.care{background:#fff8e1}td.no{background:#fdecea}.bad{color:#b3261e;font-weight:600}
.box{background:#f5f7f9;border-left:4px solid #0b6bcb;padding:8px 12px;margin:10px 0}
#bar{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:2px solid #0b6bcb;padding:8px 12px;
display:flex;gap:10px;align-items:center}
#bar code{flex:1;font-size:13px;overflow:auto;white-space:nowrap;background:#f5f7f9;padding:6px;border-radius:4px}
#bar button{font:inherit;padding:6px 14px;background:#0b6bcb;color:#fff;border:0;border-radius:4px;cursor:pointer}
#zoom{position:fixed;inset:0;background:rgba(255,255,255,.97);display:none;overflow:auto;z-index:9;cursor:zoom-out}
#zoom img{display:block;margin:0 auto;max-width:none}
.missing{color:#a33;border:1px dashed #a33;padding:30px 8px;font-size:13px}
@media (max-width:700px){.pick label{white-space:normal}.row,.row3,.row4{grid-template-columns:1fr}
body{padding:0 10px 150px}#bar{flex-wrap:wrap}}
</style></head><body><main>
<h1>0645 · The 360° photo background, round 2 – the machine really stands in the photo</h1>
"""

INTRO = """
<div class="box"><b>In short.</b>
<ul>
<li><b>Today's "Stand on its ground" works for a small machine seen from eye height</b> – the test mill looks
real on six of the eight photos. For a mid-size machine the ground in front of the camera smears into streaks;
for a big machine (AT-100, camera 56 m out) the whole foreground falls apart. That is geometry, not a bug: a 2k
photo has 1 cm of ground per pixel 2 m from where it was taken, 19 cm at 10 m, 73 cm at 20 m.</li>
<li><b>Two real faults</b> (fix pack): <b>F1</b> the photo is projected from the scene's origin, not from above the
machine's floor – the mill's photo acts as if taken at 2.6 m instead of 1.7 m, the crane's 4.3 m to one side;
<b>F2</b> the ground's colour can come out up to 4× brighter than any real floor (indoor photos: the floor
burns out white).</li>
<li><b>What helps most</b>, prototyped below: a ground that stays flat only out to a sensible distance and then
rises softly into the dome (crates and fences stand up instead of lying on the floor); "Photo taken at" set by
<b>measuring two points on the photo's ground</b> (exact, because every ground distance scales with the height);
a sharper ground from a bigger photo when the camera is close; wet ground and puddles that reflect the machine.</li>
<li><b>The two other ways</b>: projecting inside the world shader gives the same picture as the dome (but needs a
catcher for the shadow and keeps the dome's limits) – keep the dome. A <b>camera-matched backplate</b> (an ordinary
sharp photo behind the machine) gives the best single still, but the user must match lens, height and horizon by
eye (Poly Haven's backplates carry no lens data) – a later, separate mode.</li>
<li><b>The guide</b> gets a limits table and a how-to for own 360° photos (Insta360 X5).</li>
</ul></div>
<p class="note">Measured on the web machine: 4 cores, no graphics card, Cycles on the processor, 64 samples. Your RTX
3090 is many times faster – the times below only compare a change with the same picture without it. Photos: Poly
Haven, CC0 (licence read at polyhaven.com/license on 10 Dec 2026: "You can use our assets for any purpose … You do not
need to give credit"); downloaded through the app's own Poly Haven code, not part of the repository.
No add-on was opened, read or used – everything here is built from the geometry and Blender's own manual.</p>
<p><a href="#today">1 · Today, judged</a> · <a href="#limits">2 · Limits</a> · <a href="#fixes">3 · Fix pack</a> ·
<a href="#improve">4 · Improvements</a> · <a href="#other">5 · Two other ways</a> · <a href="#howto">6 · Own photos</a>
· <a href="#elsewhere">7 · View, animation, Web 3D</a> · <a href="#numbers">8 · Numbers</a> ·
<a href="#build">9 · Build tasks</a></p>
"""


def LIMITS() -> str:
    S = "sweep/"
    sw = [("crane_12_1.7", "crane · camera 12 m out, 1.7 m up (eye)"), ("crane_30_1.7", "30 m out, 1.7 m up"),
          ("crane_30_5", "30 m out, 5 m up"), ("crane_30_10", "30 m out, 10 m up"),
          ("crane_30_20", "30 m out, 20 m up (drone)"), ("crane_60_10", "60 m out, 10 m up"),
          ("mill_2.6_1.7", "mill · 2.6 m out, 1.7 m up"), ("at100_45_1.7", "AT-100 · 45 m out, 1.7 m up"),
          ("at100_45_20", "AT-100 · 45 m out, 20 m up")]
    figs = "".join(fig(jpg(S + n + ".png", "sweep_" + n.replace(".", "_") + ".jpg", width=960, q=78), c)
                   for n, c in sw)
    return f"""
<h2 id="limits">2 · Limits – where it works, and where it falls apart</h2>
<p>The camera moved away from the photo's point (the photo's point fixed over the machine's floor, F1; Factory Yard
for the crane, Docklands for the mill, Abandoned Parking for the AT-100):</p>
<div class="row3">{figs}</div>
<p>What the pictures and the geometry say (<code>tasks/0645/ground_texels.py</code>): the ground is right where the
photo was taken and gets coarser fast with distance; <b>the ground just in front of the render's camera is always
the worst</b>, because it is far from the photo's point and seen up close. Raising the camera does not save it: from
above the stretch shows more, not less. Upright things in the photo that stand on the flat part (crates, cars, bins,
bollards, planes in a hangar) are painted flat on the floor and smear when the camera is not at the photo's point.</p>
<div class="tablewrap"><table class="t">
<tr><th>Situation</th><th>Works</th><th>Works with care</th><th>Use a built background instead</th></tr>
<tr><td>Machine size</td><td class="ok">up to ~5 m (a machine tool, a small crane)</td>
<td class="care">5–20 m: keep the ground in front out of the picture (look a little up, put the machine low in
the frame), photo 4k or bigger</td><td class="no">over ~20 m (a mobile crane in working pose, a ship's deck
equipment): the camera has to be so far out that the ground in front is streaks</td></tr>
<tr><td>Camera distance from the machine's middle</td><td class="ok">up to ~3 × "Photo taken at" + the machine's
half-size</td><td class="care">up to ~10 m beyond the machine</td><td class="no">more than ~15 m beyond it</td></tr>
<tr><td>Camera height</td><td class="ok">within ±1 m of "Photo taken at"</td><td class="care">up to ~5 m</td>
<td class="no">a drone view (10–20 m up)</td></tr>
<tr><td>Photo size (render 1920 px wide)</td><td class="ok">8k–16k for the ground (light from 2k)</td>
<td class="care">4k</td><td class="no">2k with the camera closer than ~10 m to the ground in front</td></tr>
<tr><td>Kind of photo</td><td class="ok">open, flat, even ground: a car park, a yard, concrete, asphalt; overcast
or sun 20–45° high</td><td class="care">a quay (water close), paving with patterns, a street (bollards, bins), dusk</td>
<td class="no">indoors (everything is close: walls, machines, planes on the floor), long grass, a slope, rubble</td></tr>
<tr><td>Animation</td><td class="ok">a turntable round the photo's point, a slow push in</td>
<td class="care">a camera ride of a few metres at eye height</td><td class="no">a long ride or a fly-over: the
smeared ground moves under the machine</td></tr>
</table></div>
<p class="note">Blur at the machine's feet (photo pixel ÷ render pixel; 1 = as sharp as the render, over 2 visibly
soft, over 4 smeared), render 1920 px wide: mill 1.6 at 2k / 0.8 at 4k; crane (camera 12 m out) 3.0 / 1.5 / 0.8 at
2k / 4k / 8k; AT-100 from a 20 m drone 3.8 / 1.9 / 0.9. The ground 80 % of the way to the camera: crane 68 at 2k,
8.5 even at 16k – this is the "foreground smear", and no photo size fixes it.</p>
"""


def FIXES() -> str:
    P = "proto/"
    b1 = jpg("base/mill_docklands_02.png", "base_mill_docklands_02.jpg", width=1280)
    a1 = jpg(P + "fix_mill_docklands_02.png", "fix_mill_docklands_02.jpg", width=1280)
    b2 = jpg("base/crane_factory_yard.png", "base_crane_factory_yard.jpg", width=1280)
    a2 = jpg(P + "fix_crane_factory_yard.png", "fix_crane_factory_yard.jpg", width=1280)
    b3 = jpg("base/at100_abandoned_parking.png", "base_at100_abandoned_parking.jpg", width=1280)
    a3 = jpg(P + "fix_at100_abandoned_parking.png", "fix_at100_abandoned_parking.jpg", width=1280)
    h = jpg("base/at100_hangar_interior.png", "base_at100_hangar_interior.jpg", width=1280)
    return f"""
<h2 id="fixes">3 · Fix pack – today's function, made right</h2>
<section><h3>F1 · The photo's point over the machine's floor <small>(a fault)</small></h3>
<p>The dome and the ground are built round the machine, but the photo is projected from the scene's origin at
"Photo taken at" (<code>surroundings._photo_update</code> sets <code>fr_origin</code> to (0, 0, h) in world space).
The test mill's floor is 0.9 m below the origin: its photo acts as if taken at 2.6 m – ground and lines 1.5 × too
big. The crane's middle is 4.3 m from the origin, the AT-100's 6.4 m: the photo's sharp spot is beside the machine
and the crane stands on the sand instead of the path the photographer stood on. Fix: the point = the surroundings'
root (floor centre) + "Photo taken at". A one-line change; it changes how existing projects look – allowed before
the baseline (CLAUDE.md 6), say it in What's new.</p>
{pair(b1, a1, "Today: mill on Docklands (the point 2.6 m above its floor)", "F1: the point 1.7 m above its floor")}
{pair(b2, a2, "Today: crane on Factory Yard (the point 4.3 m to the side)", "F1: the crane stands where the photographer stood – on the path")}
{pair(b3, a3, "Today: AT-100 on Abandoned Parking", "F1")}
<p>A follow-on wish, cheap with F1 done: <b>"Move the photo"</b> – two values (ahead / aside, m) that slide the
photo's point under the machine, so the user can put the machine on the path instead of the sand (with Rotate,
the full placement).</p>
{radios("f1", [("fix", "Fix F1"), ("fix_move", "Fix F1 + Move the photo (ahead / aside)"), ("no", "No")], "fix_move")}
</section>
<section><h3>F2 · The ground's colour kept to what a real floor can be <small>(a fault)</small></h3>
<p>The ground's colour is the photo × π ÷ the light from the photo's sky, so that unshadowed it looks exactly like
the photo. Outdoors that gives believable colours (median 0.07–0.28 on the 8 photos, 99 % below 0.4:
<code>tasks/0645/albedo_check.json</code>). Indoors it does not: in the hangar 2.5 % of the floor comes out above 1
and up to ~4 (the sunlit apron through the door, lamps' reflections) – a floor giving back more light than reaches
it. It burns out white and lights the machine from below. Fix: cap the colour at 0.9 (keeps every outdoor photo
as it is), and say in the panel that indoor photos are a hard case.</p>
<div class="row">{fig(h, "Today: AT-100 in the hangar – the floor in front burns out white")}
<div><p class="note">The same cap is a clamp node in the ground material (no render cost). The 36 m crane in a 12 m
hangar is another matter: the guide's limits table says what an indoor photo can carry.</p></div></div>
{radios("f2", [("fix", "Fix F2 (cap at 0.9)"), ("no", "No")], "fix")}
</section>
"""


def IMPROVE() -> str:
    P = "proto/"
    o = []
    o.append('<h2 id="improve">4 · Improvements, prototyped</h2>')
    # A shape
    a0 = jpg(P + "fix_crane_factory_yard.png", "fix_crane_factory_yard.jpg", width=1280)
    a1 = jpg(P + "shape_crane_factory_yard.png", "shape_crane_factory_yard.jpg", width=1280)
    a2 = jpg(P + "fix_crane_factory_yard_30_10.png", "fix_crane_factory_yard_30_10.jpg", width=1280)
    a3 = jpg(P + "shape_crane_factory_yard_30_10.png", "shape_crane_factory_yard_30_10.jpg", width=1280)
    a4 = jpg(P + "fix_at100_abandoned_parking.png", "fix_at100_abandoned_parking.jpg", width=1280)
    a5 = jpg(P + "shape_at100_abandoned_parking.png", "shape_at100_abandoned_parking.jpg", width=1280)
    o.append(f"""<section><h3>A · The shape: flat only as far as it should be, then a soft rise into the dome</h3>
<p>Today the ground is flat out to the dome (40 m, or 3 × the machine) and meets it in a crease. Everything in the
photo nearer than that – crates, cars, fences, planes – is painted flat on the floor. Prototype: the ground flat out
to a chosen radius, then a round rise (radius "soft") that runs smoothly into a dome of the size that fits
(<code>protos.shape</code>; flat 10 m, soft 3 m for the crane → dome 13.5 m; flat 30 m, soft 10 m for the AT-100).
Where the photo's crates start, they now stand up. The price: one radius for all directions – a thing nearer than
it still lies flat, and the machine must fit inside the flat part. A good start value: the machine's half-size
+ 5 m (at least 8 m), with a slider "Ground reaches" for the user.</p>
{pair(a0, a1, "Ground flat to 40 m (today, with F1)", "Flat to 10 m, soft rise 3 m – the crates stand up")}
{pair(a2, a3, "Camera 30 m out, 10 m up: today's shape (with F1)", "The same with the soft rise – the camera now stands outside the 13.5 m dome, so beyond it shows the plain photo")}
{pair(a4, a5, "AT-100: flat to 40 m (with F1) – the camera 56 m out sees the ground stretched into streaks", "Flat to 30 m, soft rise 10 m – the camera stands outside the 41 m dome: in front it sees the plain photo")}
<p class="note">A finding of its own: when the camera stands outside the dome, Blender shows the world there – the photo as taken, with its ground seen from the photo's own point. At eye height that reads far better than the stretched ground (the AT-100 above); from higher up it would not fit. The build must decide on purpose: the dome always round the camera, or (better for big machines at eye height) a flat part under the machine and the plain photo beyond it, with the seam softened.</p>
{radios("shape", [("slider", "Start value from the machine + a 'Ground reaches' slider"),
                  ("auto", "Start value from the machine only (no slider)"), ("no", "Keep today's shape")], "slider")}
</section>""")
    # B relief
    b0 = jpg(P + "fix_crane_docklands_02.png", "fix_crane_docklands_02.jpg", width=1280)
    b1 = jpg(P + "relief_crane_docklands_02.png", "relief_crane_docklands_02.jpg", width=1280)
    b2 = jpg(P + "fix_mill_docklands_02.png", "fix_mill_docklands_02.jpg", width=1280)
    b3 = jpg(P + "relief_mill_docklands_02.png", "relief_mill_docklands_02.jpg", width=1280)
    cb0 = jpg(P + "fix_mill_docklands_02.png", "crop_fix_mill_docklands.jpg", crop="560x315+640+405")
    cb1 = jpg(P + "relief_mill_docklands_02.png", "crop_relief_mill_docklands.jpg", crop="560x315+640+405")
    o.append(f"""<section><h3>B · Relief and gloss read from the photo</h3>
<p>The ground today is a matte picture. Prototype (<code>protos.relief</code>): a bump from the photo's own
brightness (dark joints and cracks lie lower) and a roughness guess (0.55 on bright even ground, 0.85 on dark), in a
Principled shader instead of the plain diffuse one. {RELIEF_VERDICT}</p>
{pair(b2, b3, "Mill on Docklands: matte (with F1)", "Relief and gloss from the photo")}
{pair(cb0, cb1, "100 % crop: matte", "100 % crop: relief")}
{pair(b0, b1, "Crane on Docklands: matte", "Relief and gloss")}
{radios("relief", [("on", "On by standard"), ("option", "An option, off by standard"), ("no", "No")], RELIEF_STAR)}
</section>""")
    # C wet
    c0 = jpg(P + "fix_crane_mall_parking_lot.png", "fix_crane_mall_parking_lot.jpg", width=1280)
    c1 = jpg(P + "wet_crane_mall_parking_lot.png", "wet_crane_mall_parking_lot.jpg", width=1280)
    c2 = jpg(P + "fix_crane_learner_park.png", "fix_crane_learner_park.jpg", width=1280)
    c3 = jpg(P + "wetall_crane_learner_park.png", "wetall_crane_learner_park.jpg", width=1280)
    o.append(f"""<section><h3>C · Wet ground and puddles – the machine reflects in it</h3>
<p>Prototype (<code>protos.wet</code>): <b>Puddles</b> – a mask in world space (bigger where the photo is darker),
the puddles dark, smooth water (roughness 0.02, IOR 1.33), the dry ground as before; <b>Wet</b> – the whole ground a
thin water film (darker, roughness 0.18). The machine and the sky reflect in them. Works best on asphalt and
concrete; on a photo shot in dry sun it can contradict the sky. {WET_VERDICT}</p>
{pair(c0, c1, "Mall Parking Lot: dry (with F1)", "Puddles (35 %)")}
{pair(c2, c3, "Learner Park at dusk: dry", "Wet all over")}
{radios("wet", [("option", "An option 'Ground: as in the photo / wet / puddles'"), ("later", "Later"),
                ("no", "No")], "option")}
</section>""")
    # D shadow
    d0 = jpg(P + "fix_crane_abandoned_parking.png", "fix_crane_abandoned_parking.jpg", width=1280)
    d1 = jpg(P + "catcher_crane_abandoned_parking.png", "catcher_crane_abandoned_parking.jpg", width=1280)
    d2 = jpg(P + "tint_crane_abandoned_parking.png", "tint_crane_abandoned_parking.jpg", width=1280)
    o.append(f"""<section><h3>D · The shadow</h3>
<p>Study 0570's line "the photo's ground is never under the machine's shadow" is wrong: today's ground is lit by the
photo and takes the machine's shadow. Three ways compared on a sunny photo: <b>today's matte ground</b>; Cycles'
<b>shadow catcher</b> on the ground (with an opaque film it shows the plain photo behind, darkened by the shadow – so
the ground is the photo at infinity again, not the projected ground); a <b>softer shadow</b> (the matte ground with
35 % of the plain photo mixed back in). {SHADOW_VERDICT}</p>
<div class="row3">{fig(d0, "Today's matte ground (with F1)")}{fig(d1, "Shadow catcher")}{fig(d2, "Softer: 35 % photo mixed in")}</div>
{radios("shadow", [("matte", "Keep today's matte ground"), ("soft", "Matte + a 'Shadow strength' slider"),
                   ("catcher", "Shadow catcher")], SHADOW_STAR)}
</section>""")
    # E sharpness
    e = []
    for res in ("2k", "4k", "8k", "16k"):
        src = f"{P}big{res}_crane_mall_parking_lot.png"
        e.append(fig(jpg(src, f"crop_big{res}.jpg", crop=CROP_FEET), f"ground from the {res} photo"))
    full2 = jpg(P + "big2k_crane_mall_parking_lot.png", "big2k_full.jpg", width=1280)
    full16 = jpg(P + "big16k_crane_mall_parking_lot.png", "big16k_full.jpg", width=1280)
    o.append(f"""<section><h3>E · Sharpness: the ground from a bigger photo than the light</h3>
<p>The light needs no more than 2k; what the camera sees of the ground does. Prototype (<code>protos.bigphoto</code>):
the dome and the ground read a 4k / 8k / 16k copy of the same photo, the world (the light) stays 2k. Crane on Mall
Parking Lot, 1920 × 1080, 100 % crops at the base's corner:</p>
<div class="row4">{"".join(e)}</div>
<p>What it shows: at the machine's feet 2k is a little soft and 4k already reaches the render's own sharpness –
8k and 16k add little on this asphalt, which has hardly any fine detail; the ground near the camera stays soft in
all four (section 2: no photo size fixes the foreground). 8k pays off where the tables say so: a drone view of a big
machine, or paving with fine joints. The memory is the real price on the processor: 16k for the ground +2.1 GB,
for light and ground +5.8 GB.</p>
{pair(full2, full16, "Whole picture, ground from 2k", "Whole picture, ground from 16k")}
{SHARP_TABLE()}
{radios("sharp", [("4k", "'Sharp ground': the ground from a 4k copy, the light from 2k (Poly Haven)"),
                  ("8k", "8k for the ground"), ("choice", "A choice 2k / 4k / 8k / 16k for the ground"),
                  ("no", "Keep one photo for all")], "4k")}
</section>""")
    # F height
    f = "".join(fig(jpg(f"{P}h{k}_crane_mall_parking_lot.png", f"h{k}.jpg", width=960, q=78), f"Photo taken at {t}")
                for k, t in (("12", "1.2 m"), ("17", "1.7 m"), ("24", "2.4 m")))
    top = jpg("../ph/top_mall.png", "top_mall.jpg", width=900, q=80)
    o.append(f"""<section><h3>F · "Photo taken at" – found, not guessed</h3>
<p><b>Poly Haven does not publish it</b>: its data for every sky (the <code>/info</code> answer, read for the photos used here on
10 Dec 2026) has the camera's place on Earth, date, white balance and exposure range, but no height. Nor can
the app read it from the photo alone: a photo taken at 1.5 m of small paving looks the same as one at 3 m of big
paving. But <b>every distance on the projected ground scales with the height</b> – so one known distance fixes it
exactly. Example: Mall Parking Lot seen from above at 1.7 m (<code>tasks/0645/topdown.py</code>): its bays measure
2.79 m apart; bays are 2.5 m wide → the photo was taken at 1.7 × 2.5 ÷ 2.79 = <b>1.52 m</b>.</p>
<div class="row">{fig(top, "Mall Parking Lot's ground from above, photo taken at 1.7 m, 1 m grid")}
<div><p><b>The tool for the build:</b> "Measure the ground…" – click two points on the photo's ground in the view
(two ends of a parking line, a paving stone's edge, a door's width), type what it really is (2.5 m) – the app sets
"Photo taken at". Plus a hint: a person (1.75 m, Props for scale) next to the machine shows whether it is roughly
right. Level (horizon tilt) the same way: two values in the fold, rarely needed with Poly Haven's photos (the 8
here showed no visible tilt).</p></div></div>
<div class="row3">{f}</div>
<p class="note">A 1.75 m person beside the crane on Mall Parking Lot at three heights: the bays grow and shrink with
the height; at 1.2 m the person looks too big for the bays, at 2.4 m too small.</p>
{radios("height", [("measure", "'Measure the ground…' tool + the person hint"), ("person", "Only the person hint in the guide"),
                   ("no", "Keep the slider only")], "measure")}
</section>""")
    # G tripod
    g0 = jpg(P + "patch_ground.png", "patch_ground.jpg", width=960, q=80)
    g1 = jpg(P + "patch_filled.png", "patch_filled.jpg", width=960, q=80)
    o.append(f"""<section><h3>G · The tripod patch</h3>
<p>Poly Haven's photos are cleaned straight down (all 8 checked). An own photo shows the tripod's feet, the stick and
their shadow there. Usually that lies under the machine; it shows beside a narrow machine or with "Move the photo".
Prototype (<code>protos.tripod</code>): the ground within r of the photo's point (0.7 m) takes the photo's ground
mirrored out of the ring just outside it. Shown on a copy of Mall Parking Lot with a made-up patch, machine hidden.</p>
{pair(g0, g1, "A made-up tripod patch (own photo), nothing standing on it", "Filled from the ring round it – the stick's shadow outside 0.7 m stays as a faint smudge: the radius must cover it")}
{radios("tripod", [("on", "'Hide the tripod' on by standard (0.7 m)"), ("option", "An option, off by standard"), ("no", "No")], "on")}
</section>""")
    # H level
    t0 = jpg(P + "fix_crane_docklands_02.png", "fix_crane_docklands_02.jpg", width=1280)
    t1 = jpg(P + "tilt_crane_docklands_02.png", "tilt_crane_docklands_02.jpg", width=1280)
    o.append(f"""<section><h3>H · Level</h3>
<p>A photo not shot level gives a sloping horizon and a ground that tilts against the machine. Shown: Docklands
turned 2° (<code>protos.tilt</code> turns dome, ground and light together) – the water's edge slopes. Poly Haven's
photos are levelled by their makers; own photos from a hand-held stick often are not.</p>
{pair(t0, t1, "Level (with F1)", "The same photo 2° off")}
{radios("level", [("fold", "Two values 'Level' in the fold (front–back, side)"), ("no", "No")], "fold")}
</section>""")
    return "\n".join(o)


def SHARP_TABLE() -> str:
    rows = []
    for res in ("2k", "4k", "8k", "16k"):
        d = by(PROTO, "crane", "mall_parking_lot", out=f"big{res}_crane_mall_parking_lot.png")
        rows.append(f"<tr><td>{res}</td><td>{secs(d)}</td><td>{mb(d)}</td><td>{SIZES[res]}</td></tr>")
    d = by(PROTO, "crane", "mall_parking_lot", out="all16k_crane_mall_parking_lot.png")
    rows.append(f"<tr><td>16k for light and ground</td><td>{secs(d)}</td><td>{mb(d)}</td><td>287 MB</td></tr>")
    return ('<div class="tablewrap"><table class="t"><tr><th>Ground from</th><th>Render (web machine)</th>'
            '<th>Peak memory (whole Blender)</th><th>Download (.exr)</th></tr>' + "".join(rows) + "</table></div>"
            '<p class="note">Expectation for your RTX 3090 (24 GB), not measured: a 16k photo is 16384 × 8192 × 4 '
            'channels ≈ 1 GB on the card in half floats, 2 GB in full floats, 8k a quarter of that – both fit easily; '
            'the first load of a 16k '
            '.exr takes several seconds. The download is the real cost: 8k ≈ 77 MB, 16k ≈ 290 MB per photo.</p>')


SIZES = {"2k": "4.7 MB", "4k": "19 MB", "8k": "77 MB", "16k": "287 MB"}   # mall_parking_lot, measured


def OTHER_WAYS() -> str:
    P = "proto/"
    w0 = jpg(P + "fix_crane_factory_yard.png", "fix_crane_factory_yard.jpg", width=1280)
    w1 = jpg(P + "world_crane_factory_yard.png", "world_crane_factory_yard.jpg", width=1280)
    w2 = jpg(P + "fix_crane_factory_yard_30_10.png", "fix_crane_factory_yard_30_10.jpg", width=1280)
    w3 = jpg(P + "world_crane_factory_yard_30_10.png", "world_crane_factory_yard_30_10.jpg", width=1280)
    w4 = jpg(P + "inf_crane_factory_yard_30_10.png", "inf_crane_factory_yard_30_10.jpg", width=1280)
    bp = jpg(P + "backplate_comp.png", "backplate_comp.jpg", width=1280)
    plate = jpg("../photos/big/factory_yard__DSC_0413.jpg", "backplate_plate.jpg", width=1280, q=78)
    return f"""
<h2 id="other">5 · The two other ways, compared</h2>
<section><h3>The projection inside the world shader (no dome, no ground mesh)</h3>
<p>Prototype (<code>protos.worldproj</code>): for camera rays that point down, the world works out where the ray meets
a flat floor and shows the photo seen from its own point towards that spot – the same geometry as the dome, per ray.
The camera's place reaches the world by drivers (simple expressions: no scripts). With a shadow-catcher plane for
the shadow it gives the same picture as the dome:</p>
{pair(w0, w1, "The dome (with F1)", "The world shader + a shadow catcher – the same ground within the flat part; beyond 40 m it shows the plain photo (the crates on the right); the machine a little lighter")}
<div class="row3">{fig(w2, "Camera 30 m / 10 m: the dome")}{fig(w3, "the world shader")}{fig(w4, "the plain photo at infinity + a shadow catcher (the classic way) – from 10 m up the paving is seen as from 1.7 m: stones a metre wide")}</div>
<div class="tablewrap"><table class="t">
<tr><th></th><th>Dome + ground (today)</th><th>World shader</th></tr>
<tr><td>Picture from the camera</td><td>right</td><td>the same</td></tr>
<tr><td>Machine's shadow</td><td>yes (the lit ground)</td><td>only with a shadow-catcher plane (then the shadow is
the catcher's, the ground the photo)</td></tr>
<tr><td>Reflections in the machine</td><td>see the projected ground</td><td>see the plain photo (only camera rays are
projected) – the ground in a reflection is from the wrong place</td></tr>
<tr><td>Relief, wet ground, puddles (B, C)</td><td>yes – the ground is a surface</td><td>no</td></tr>
<tr><td>The 3D view</td><td>a mesh: shows in every mode</td><td>needs the drivers to run in the view</td></tr>
<tr><td>A moving camera</td><td>fine</td><td>fine (the drivers follow the camera)</td></tr>
<tr><td>Render time (same picture)</td><td>{secs(by(PROTO, "crane", "factory_yard", out="fix_crane_factory_yard.png"))}</td>
<td>{secs(by(PROTO, "crane", "factory_yard", out="world_crane_factory_yard.png"))}</td></tr>
</table></div>
<p>The classic way (the plain photo at infinity + a shadow catcher) looks the same only with the camera at the photo's
point; moved up, the machine slides on a ground seen from the wrong height. <b>Keep the dome</b>: the world shader
saves a mesh and loses the surface the improvements need.</p>
{radios("world", [("dome", "Keep the dome"), ("world", "Change to the world shader")], "dome")}
</section>
<section><h3>A camera-matched backplate</h3>
<p>An ordinary sharp photo behind the machine; the 360° photo only lights it; a shadow catcher under it. Prototype
with Poly Haven's own backplate of Factory Yard (taken there, a few metres from the 360° photo), camera matched by eye
(1.5 m up, level, 24 mm, lens shift 0.06), composited after the render (<code>composite.sh</code>):</p>
{pair(plate, bp, "Poly Haven's backplate (Factory Yard, DSC_0413)", "The crane composited on it – sharp ground everywhere; the contact shadow is faint in the overcast light and the angle was matched by eye")}
<p>The sharpest ground of all – it is a real photo of it – and no smear at any distance. But: <b>one fixed view</b>
(no turning, no camera ride, no Web 3D), and the user must give the photo, its lens and the camera's height and
match the horizon; Poly Haven's backplates carry no lens data (checked: neither the "pretty" nor the "plain" JPG has
it), a user's own photo has it in its EXIF. The light's direction must be turned by eye to match the plate's shadows.
Worth a mode of its own for the one hero picture – later, after the fix pack, as "Photo behind the machine".</p>
{radios("backplate", [("later", "A separate mode later"), ("now", "Build it with the fix pack"), ("no", "No")], "later")}
</section>
"""


def HOWTO() -> str:
    md = open(os.path.join(HERE, "howto.md")).read().split("\n")
    out, para = ['<h2 id="howto">6 · Your own 360° photos (Insta360 X5) – a how-to for the guide</h2>'], []
    for line in md[2:]:
        if line.startswith("**") and line.endswith("**"):
            out.append(f"<h3>{esc(line.strip('*'))}</h3>")
        elif line.strip():
            t = esc(line.strip())
            t = t.replace("**", "")
            out.append(f"<p>{t}</p>")
    out.append(radios("guide", [("yes", "Limits table + how-to into the guide"), ("no", "Not now")], "yes"))
    out.append(radios("jpg", [("later", "Own JPG 360° photos: accept later, with a 'light is weaker' note"),
                              ("yes", "Accept JPGs now"), ("no", "Only .exr / .hdr")], "later"))
    return "\n".join(out)


ELSEWHERE = """
<h2 id="elsewhere">7 · Elsewhere in the app – what it does today, what a build must keep</h2>
<div class="tablewrap"><table class="t">
<tr><th>Where</th><th>Today (from the code)</th><th>A build must</th></tr>
<tr><td>3D view (Show in the view)</td><td>The dome is drawn as wire (<code>display_type WIRE</code>) so the view stays
clear from outside; the ground is a solid disc. In Live preview (Cycles in the view) both look as in a render. In
Material Preview and the Quick look (EEVEE drawing) the dome is expected to show as a wireframe – <b>not checked
here</b> (no graphics card on the web machine): check on the owner's PC.</td><td>keep the wire dome; F1 / the shape
change the mesh – rebuild it on the same "settings key"; give the Quick look the photo, not a wire cage.</td></tr>
<tr><td>Animation, camera ride</td><td>Dome and ground stand still; the ground's texture does not swim, but anything
the photo laid flat (crates, cars) changes its shape as the camera moves, and the foreground smear moves under the
machine (sweep pictures, section 2).</td><td>say it in the guide's limits; the soft rise (A) keeps near things
upright and helps most here.</td></tr>
<tr><td>Web 3D export</td><td>The photo is the page's background at infinity (three.js
<code>EquirectangularReflectionMapping</code>) and the light; no ground, no shadow, no floor with a photo
(<code>fr_page.js</code> <code>floorOn = … && !photo</code>): the machine floats in front of the photo.</td>
<td>add the ground: three.js has a ready "grounded skybox" (<code>GroundedSkybox</code>, MIT, the same idea as the
dome: radius + height) – it is already inside the bundled model-viewer 4.4.0 (<code>skybox-height</code>) and in
three.js r180 that <code>three-viewer.min.js</code> is built from; plus a shadow on it. Web lane.</td></tr>
<tr><td>Render queue, background renders</td><td><code>render_still</code> → <code>world.apply</code> →
<code>surroundings.ensure</code> → <code>_photo_update</code> sets origin, picture and turn again at every render.</td>
<td>put F1 and every new setting into <code>_photo_update</code> (or the build), never only into a one-off step.</td></tr>
</table></div>
"""


def NUMBERS() -> str:
    pairs = [
        ("F1 point over the floor (crane, Factory Yard)", "fix_crane_factory_yard.png", "base", "crane", "factory_yard"),
        ("A shape: flat 10 m + soft rise", "shape_crane_factory_yard.png", "fix_crane_factory_yard.png"),
        ("B relief and gloss (crane, Docklands)", "relief_crane_docklands_02.png", "fix_crane_docklands_02.png"),
        ("B relief and gloss (mill, Docklands)", "relief_mill_docklands_02.png", "fix_mill_docklands_02.png"),
        ("C puddles (Mall Parking Lot)", "wet_crane_mall_parking_lot.png", "fix_crane_mall_parking_lot.png"),
        ("C wet all over (Learner Park)", "wetall_crane_learner_park.png", "fix_crane_learner_park.png"),
        ("D shadow catcher", "catcher_crane_abandoned_parking.png", "fix_crane_abandoned_parking.png"),
        ("D softer shadow", "tint_crane_abandoned_parking.png", "fix_crane_abandoned_parking.png"),
        ("E ground from 4k (1920 px)", "big4k_crane_mall_parking_lot.png", "big2k_crane_mall_parking_lot.png"),
        ("E ground from 8k", "big8k_crane_mall_parking_lot.png", "big2k_crane_mall_parking_lot.png"),
        ("E ground from 16k", "big16k_crane_mall_parking_lot.png", "big2k_crane_mall_parking_lot.png"),
        ("E light and ground from 16k", "all16k_crane_mall_parking_lot.png", "big2k_crane_mall_parking_lot.png"),
        ("G tripod fill", "patch_filled.png", "patch_ground.png"),
        ("World shader + catcher", "world_crane_factory_yard.png", "fix_crane_factory_yard.png"),
    ]
    rows = []
    for p in pairs:
        label, after = p[0], by(PROTO, "", "", out=p[1])
        before = by(BASE, p[3], p[4]) if p[2] == "base" else by(PROTO, "", "", out=p[2])
        rows.append(f"<tr><td>{esc(label)}</td><td>{secs(before)}</td><td>{secs(after)}</td><td>{ratio(after, before)}"
                    f"</td><td>{mb(before)}</td><td>{mb(after)}</td></tr>")
    return ('<h2 id="numbers">8 · Numbers – render time and memory, each change against the same picture without it</h2>'
            '<div class="tablewrap"><table class="t"><tr><th>Change</th><th>Before</th><th>After</th><th>Time</th>'
            '<th>Memory before</th><th>after</th></tr>' + "".join(rows) + "</table></div>"
            '<p class="note">Web machine, 4 cores, no graphics card, 64 samples, Cycles\' adaptive sampling and '
            'denoising as the app sets them; one run each (expect ±10 % between runs). Red = above the 1.3 × rule '
            '(0344). Memory = the whole Blender process\'s peak (the app, the model, the photos). Building the photo '
            'ground takes 0.13–0.3 s today; every prototype adds under 0.1 s.</p>')


BUILD = """
<h2 id="build">9 · Build tasks</h2>
<div class="tablewrap"><table class="t">
<tr><th>#</th><th>What</th><th>Files</th><th>Model · effort</th><th>Waits for</th></tr>
<tr><td>a</td><td><b>Fix pack:</b> F1 the photo's point over the floor (+ "Move the photo" if picked), F2 the
ground's colour capped at 0.9, A the shape (flat radius from the machine, soft rise, "Ground reaches"), G "Hide the
tripod"; PC-check line, tour stop, guide, the limits table</td><td><code>blender/surroundings.py</code> (photo part),
<code>props.py</code> (new settings, <code>fields.json</code>), <code>ui.py</code> (the photo rows),
<code>tour.py</code>, <code>pccheck/checks.py</code>, <code>docs/USER-GUIDE.md</code></td><td>Opus · Medium</td>
<td>the owner's picks; Backgrounds lane free</td></tr>
<tr><td>b</td><td><b>Ground looks:</b> B relief and gloss, C "Ground: as in the photo / wet / puddles", D the shadow
(as picked); one setting row</td><td><code>blender/surroundings.py</code> (ground material), <code>props.py</code>,
<code>ui.py</code></td><td>Opus · Medium</td><td>a</td></tr>
<tr><td>c</td><td><b>"Photo taken at" measured:</b> "Measure the ground…" (two clicks on the ground in the view +
the real distance → the height); "Level" two values in the fold</td><td>new <code>ops_photo_ground.py</code> (a click
picker like <code>hover.py</code>), <code>surroundings.py</code>, <code>ui.py</code></td><td>Opus · Medium</td>
<td>a</td></tr>
<tr><td>d</td><td><b>Sharp ground:</b> a bigger copy (4k, as picked) for the ground from Poly Haven (the picker's resolutions + one for
the ground), the light stays 2k; own photos: the file as it is</td><td><code>core/polyhaven.py</code>,
<code>blender/lib_polyhaven.py</code>, <code>surroundings.py</code>, <code>docs/COMPANY-USE.md</code> (a bigger
download)</td><td>Opus · Medium</td><td>a</td></tr>
<tr><td>e</td><td><b>Web 3D:</b> the photo's ground in the page (three.js GroundedSkybox, radius and height from the
project) and the machine's shadow on it</td><td><code>web/fr_page.js</code>, <code>tools/build_web_viewer.py</code>
(add the add-on), <code>blender/web3d_env.py</code></td><td>Opus · Medium</td><td>a (same numbers); Web lane free</td></tr>
<tr><td>f</td><td><b>Guide:</b> the limits table and the how-to for own 360° photos</td><td><code>docs/USER-GUIDE.md</code>,
<code>docs/SEARCH-WORDS.md</code></td><td>Sonnet · Low</td><td>a (its pictures)</td></tr>
<tr><td>g</td><td>(later) <b>Photo behind the machine</b> – a backplate mode: the photo, lens from its EXIF, height,
horizon by a line; shadow catcher; the 360° photo for the light</td><td><code>world.py</code> (Scene &amp; Render lane),
<code>surroundings.py</code>, <code>render.py</code> (the composite)</td><td>Opus · High</td><td>a; the owner's pick</td></tr>
<tr><td>h</td><td>(later) own JPG 360° photos accepted, with a note that the light is weaker</td><td><code>core/libraries.py</code>
<code>PHOTO_EXTS</code>, <code>world.py</code></td><td>Sonnet · Medium</td><td>the owner's pick</td></tr>
</table></div>
"""

TAIL = """
</main>
<div id="bar"><code id="pickline"></code><button id="copy" type="button">Copy</button></div>
<div id="zoom"><img alt=""></div>
<script>
const line=document.getElementById('pickline');
function update(){const parts=[];document.querySelectorAll('.pick').forEach(p=>{const n=p.dataset.name;
const c=p.querySelector('input:checked');parts.push(n+'='+(c?c.value:'?'));});
line.textContent='0645 pick: '+parts.join(', ');}
document.addEventListener('change',update);update();
document.getElementById('copy').onclick=async()=>{const t=line.textContent;try{await navigator.clipboard.writeText(t);}
catch(e){const r=document.createRange();r.selectNodeContents(line);const s=getSelection();s.removeAllRanges();s.addRange(r);
document.execCommand('copy');}document.getElementById('copy').textContent='Copied';
setTimeout(()=>document.getElementById('copy').textContent='Copy',1500);};
const z=document.getElementById('zoom');
document.querySelectorAll('a.zoom').forEach(a=>a.onclick=e=>{e.preventDefault();z.querySelector('img').src=a.href;
z.style.display='block';});z.onclick=()=>{z.style.display='none';};
document.addEventListener('keydown',e=>{if(e.key==='Escape')z.style.display='none';});
</script></body></html>
"""

RELIEF_VERDICT = "(verdict after the renders)"
RELIEF_STAR = "option"
WET_VERDICT = ""
SHADOW_VERDICT = ""
SHADOW_STAR = "matte"
exec(open(os.path.join(HERE, "verdicts.py")).read()) if os.path.exists(os.path.join(HERE, "verdicts.py")) else None
