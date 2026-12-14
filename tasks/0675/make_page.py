"""Task 0675: the pick page ``tasks/0675_page/index.html`` from the clips (``clips.py``) and ``results/``.

    ~/venv/bin/python tasks/0675/make_page.py <clips folder>

Copies each clip (MP4 480 x 270 + its key-frame strip) into ``tasks/0675_page/clips/`` and the 2560 px stills + 100 %
crops into ``tasks/0675/stills/``, then writes one offline page (no outside links): the moves with a crane clip and a
ship clip each, today's way and its clicks, the four questions with ★, the list of moves to tick, a Copy line."""
import html
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "..", "0675_page")
SRC = sys.argv[1] if len(sys.argv) > 1 else "/tmp/clips0675"

# (key, title, today's way, clicks today, what is new, options, wave)  wave 1 = ★ first build, 2 = later
MOVES = [
    ("orbit", "Orbit", "Camera step › Orbit (or + › Turn around): goes round the model's middle from wherever the camera "
     "already is", "3 (Turn around) – 8", "the height (a person's eye, middle, high), how close, the way round – placed "
     "for you; round a picked part", ["Turn 90 · 180 · 360°", "Height: person's eye · middle · high",
                                      "Distance: close · normal · roomy", "Round: the model · a picked part"], 1,
     ["orbit_middle", "orbit_high", "orbit_eye", "orbit_even"]),
    ("loop", "Loop (closed orbit)", "+ › Turn around, then Make it a curve (ticks Closed loop)", "4",
     "plays on and on without a bump; stays a true circle (today's curve: 7 points, the model grows and shrinks 2.4 %)",
     ["Height", "Distance", "Seconds a round"], 1, ["loop"]),
    ("orbit_part", "Orbit a part", "not possible (Orbit always turns round the model's middle); by hand: Fly a path "
     "through ~8 views + Look at a part + Closed loop", "~25 + 8 view moves", "one click on a part: Fly around this",
     ["Turn", "Height", "Distance"], 1, ["orbit_part"]),
    ("push_in", "Push in / Pull out (reveal)", "two saved cameras from the same side (Frame Model, then Frame "
     "Selection) + Cut to + Move to", "~15", "one click on a part; the aim slides to it; Pull out = the reveal",
     ["How close: a little · half · close-up", "In or out", "From the side · front · above"], 1,
     ["push_in", "pull_out"]),
    ("crane_up", "Crane up / down", "two cameras placed by flying the view (low, high) + Where I look now ×2 + Cut to + "
     "Move to", "~11 + 2 view moves", "starts at a person's eye on the floor / quay and rises above the top",
     ["Up or down", "How high: a little · above the top · drone", "With a little push in: on · off"], 1, ["crane_up"]),
    ("hero", "Hero arc", "camera 3/4 hero low + lens 24 + Cut to + Orbit", "~11",
     "at a person's eye, wide lens, fitted at every point of the arc (the boom stays in)",
     ["Lens 24 · 35 mm", "Turn 40 · 60 · 90°", "Way round"], 1, ["hero"]),
    ("slide", "Slide past (dolly)", "two cameras side by side by panning the view + Cut to + Move to", "~11 + 2 view moves",
     "a straight track along the model's long side",
     ["How far: half · whole length", "Look: at the model · straight ahead", "Side"], 1, ["slide"]),
    ("top_down", "Top-down to side", "Top + Front cameras + Cut to + Move to – Move to flies a straight line, so the model "
     "grows 1.4× in the middle; or Make path from saved cameras through three", "~9", "one even arc from the plan view down "
     "to the side", ["Ends at: front · side · 3/4", "Down or up"], 1, ["top_down"]),
    ("fly_over", "Fly-over", "Fly a path: 4 × (fly the view + Add this view) + Look", "~9 + 4 view moves",
     "in low, over the top, out the other end – along or across", ["Along · across", "How high above the top",
                                                                    "Look: ahead · at the model"], 2, ["fly_over"]),
    ("follow", "Follow a moving part (chase)", "Ride along + Keep level: rides stiffly on the part, from where the camera "
     "already is", "7", "framed on the part; a lag so a swinging hook does not shake the picture",
     ["Lag: none (= Ride along) · soft · loose", "From: the side · behind · above", "Distance"], 2,
     ["follow_ride", "follow_chase"]),
    ("focus_pull", "Focus pull", "two cameras at one spot, each its own sharp spot, + Move to (the sharp distance follows "
     "from one to the next) – not tried", "~16", "one move: pick the near part and the far part",
     ["Near part", "Far part", "When: early · middle · late"], 2, ["focus_pull"]),
    ("shake", "Shake on any move", "not possible", "–", "a turn of a fraction of a degree, the same at every Build "
     "(a seed); the same look on a 3 m crane and a 130 m ship", ["Kind: hand-held · walking · vehicle · on deck",
                                                                   "Strength", "Seed (another shake)"], 2,
     ["push_in_shake"]),
]

QUESTIONS = [
    ("what", "1 · What is a ready-made move?", [
        ("A", "A move that stays a move ★", "A new kind of Camera step ('Ready-made move'): it keeps its move and 2–4 "
              "options and is worked out again – exactly – at every Build, so it fits a changed model by itself. "
              "Want to bend it by hand? 'Make it a curve' (0528) turns it into a Fly a path step.", True),
        ("B", "It fills in a Fly a path step once", "The move only places the points of today's Fly a path step. Simple, "
              "but the options are gone once placed and an arc is never quite round.", False),
    ]),
    ("where", "2 · Where do you pick one?", [
        ("A", "Three places ★", "The Camera step's box gets a 7th choice 'Ready-made ▾' with picture tiles; the + of "
              "6 Animation gets 'Camera moves ▸' (one click adds it after the last step); right-click on a part: "
              "'Fly around this' · 'Push in to this' · 'Follow this'.", True),
        ("B", "A strip of moving tiles", "A row of small looping tiles above the steps in 6 Animation; click one to add it.",
         False),
        ("C", "Only in the Cameras window", "Under 'New camera ▾ › A move…' of the coming Cameras window (study 0580).",
         False),
    ]),
    ("pace", "3 · How fast on a big model?", [
        ("A", "A little slower for big things ★", "The same move takes 6.6 s on the 8 m crane and 8.6 s on the 130 m ship "
              "(+25 % per ten times the size), with Quick · Normal · Calm. Big things move slowly in real films.", True),
        ("B", "The same seconds for every size", "Every move takes its seconds, whatever the model.", False),
    ]),
    ("edit", "4 · When an arc becomes a curve to edit", [
        ("A", "Keep it round ★", "Points every 30° (12 a turn): it strays at most 0.5 % of the distance, and its ends "
              "leave in the arc's own direction.", True),
        ("B", "As today", "Make it a curve's few points (7 for a whole turn): the model grows and shrinks 2.4 % on each "
              "round of a loop.", False),
    ]),
]


def copy_media():
    os.makedirs(os.path.join(PAGE, "clips"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
    have = set()
    for f in sorted(os.listdir(SRC)):
        if f.endswith(".mp4") or f.endswith("_strip.jpg"):
            shutil.copy(os.path.join(SRC, f), os.path.join(PAGE, "clips", f))
            have.add(f)
    st = os.path.join(SRC, "stills")
    if os.path.isdir(st):
        for f in sorted(os.listdir(st)):
            if f.endswith(".jpg"):
                shutil.copy(os.path.join(st, f), os.path.join(HERE, "stills", f))
    return have


def media(have, model, clip):
    base = f"{model}_{clip}"
    if base + ".mp4" in have:
        return (f'<figure><video src="clips/{base}.mp4" poster="clips/{base}_strip.jpg" autoplay muted loop playsinline '
                f'width="480" height="270"></video><figcaption>{model} · {clip.replace("_", " ")}</figcaption></figure>')
    if base + "_strip.jpg" in have:
        return (f'<figure><img src="clips/{base}_strip.jpg" width="720"><figcaption>{model} · {clip.replace("_", " ")} '
                f'(sharp near → sharp far, Cycles)</figcaption></figure>')
    return ""


def main():
    have = copy_media()
    times = {}
    for f in sorted(os.listdir(SRC)):
        if f.startswith("timings") and f.endswith(".json"):
            for k, v in json.load(open(os.path.join(SRC, f))).items():
                if isinstance(v, dict) and isinstance(times.get(k), dict):
                    times[k].update(v)
                else:
                    times[k] = v
    log = os.path.join(SRC, "render_log_crane.txt")   # the crane's render times (its timings file is a numbers-only run)
    if os.path.exists(log):
        import ast
        for ln in open(log):
            if ln.startswith("[CLIPS] crane_"):
                name = ln.split()[1]
                d = ast.literal_eval(ln[ln.index("{"):])
                times.setdefault("clips", {}).setdefault(name, {}).update(
                    {k: d[k] for k in ("render_s", "still_2560_s", "engine") if k in d})
    json.dump(times, open(os.path.join(HERE, "results", "timings.json"), "w"), indent=1)
    e = html.escape
    rows = []
    for key, title, today, clicks, new, opts, wave, clips in MOVES:
        clipsh = "".join(media(have, m, c) for c in clips for m in ("crane", "ship"))
        rows.append(f'''<section class="move" id="m-{key}">
<h3><label><input type="checkbox" name="mv" value="{key}" {"checked" if wave == 1 else ""}> {e(title)}</label>
<span class="wave">{"★ first build" if wave == 1 else "later"}</span></h3>
<table><tr><th>Today</th><td>{e(today)} <b>({e(clicks)} clicks)</b></td></tr>
<tr><th>New</th><td>{e(new)}</td></tr><tr><th>Options</th><td>{" · ".join("<span class=opt>" + e(o) + "</span>" for o in opts)}</td></tr></table>
<div class="clips">{clipsh}</div></section>''')
    qs = []
    for qk, qt, opts in QUESTIONS:
        items = "".join(f'''<label class="choice"><input type="radio" name="{qk}" value="{k}" {"checked" if star else ""}>
<b>{e(t)}</b><br><span>{e(d)}</span></label>''' for k, t, d, star in opts)
        qs.append(f'<fieldset><legend>{e(qt)}</legend>{items}</fieldset>')
    blur = {k: times.get(k, {}).get("focus_blur_px_2560", {}) for k in ("crane", "ship")}
    page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>0675 – Ready-made camera moves</title>
<meta name="claude:search" content="A pick page for a study of ready-made camera moves in a render app: orbit, loop, push in, crane up, hero arc, slide, top-down, fly-over, follow, focus pull and shake. Each move has looping clips on a small test crane and an invented ship, four questions with radio choices, tick boxes for the moves and a Copy line that collects the picks.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{{font:15px/1.45 system-ui,sans-serif;margin:0;background:#f4f5f6;color:#1d2226}}
main{{max-width:1040px;margin:auto;padding:16px 20px 80px}} h1{{font-size:24px}} h3{{margin:0 0 6px;font-size:18px}}
.move{{background:#fff;border-radius:8px;padding:14px 16px;margin:14px 0;box-shadow:0 1px 2px #0002}}
.wave{{font-size:12px;color:#2e7d32;margin-left:8px}} table{{border-collapse:collapse;margin:6px 0}}
th{{text-align:left;vertical-align:top;padding:2px 10px 2px 0;color:#555;font-weight:600;width:70px}} td{{padding:2px 0}}
.opt{{background:#eef3ee;border-radius:4px;padding:0 5px}} .clips{{display:flex;flex-wrap:wrap;gap:10px}}
figure{{margin:0}} video,img{{max-width:100%;border-radius:4px;background:#ccc}} figcaption{{font-size:12px;color:#666}}
fieldset{{background:#fff;border:0;border-radius:8px;margin:14px 0;padding:12px 16px;box-shadow:0 1px 2px #0002}}
legend{{font-weight:700;font-size:17px}} .choice{{display:block;padding:6px 0}} .choice span{{color:#444}}
#copy{{position:sticky;bottom:0;background:#1d2226;color:#fff;padding:10px 16px;display:flex;gap:10px;align-items:center}}
#line{{flex:1;font-family:monospace;font-size:13px;word-break:break-all}} button{{font-size:15px;padding:6px 14px}}
.note{{color:#555;font-size:13px}}
</style></head><body><main>
<h1>Ready-made camera moves – your picks (study 0675)</h1>
<p>Pick a move, and the camera is placed round your model and plays at once. Each clip below is a prototype on the
<b>test crane</b> (8 m) and an <b>invented 130 m ship</b>, made with the app's own camera maths on the 4-core web machine
(Workbench – the 3D view's look, 480 × 270; not a final render). ★ = suggested. Untick a move you don't want.</p>
<h2>The four questions</h2>
{"".join(qs)}
<h2>The moves</h2>
<p class="note">Clicks today are counted from the app's panels (6 Animation, 5 Scene &amp; Render), not timed with a person.
With a ready-made move every one of them is 2–3 clicks: + › Camera moves › the move (or right-click on a part), then Build &amp; play.</p>
{"".join(rows)}
<p class="note">Focus pull, blur size at 2560 px with a 50 mm lens (worked out, thin-lens rule): crane {e(json.dumps(blur["crane"]))};
ship {e(json.dumps(blur["ship"]))}. On a big model the blur only shows on parts close to the camera.</p>
<label>Anything else: <input id="note" size="60" placeholder="optional"></label>
</main>
<div id="copy"><span id="line"></span><button id="btn">Copy line</button></div>
<script>
function line(){{
  const q=["what","where","pace","edit"].map(k=>k+" "+(document.querySelector('input[name='+k+']:checked')||{{value:"-"}}).value);
  const mv=[...document.querySelectorAll('input[name=mv]:checked')].map(x=>x.value);
  const n=document.getElementById('note').value.trim();
  return "0675 pick: "+q.join(" · ")+" · moves: "+(mv.join(" ")||"none")+(n?" · note: "+n:"");
}}
function upd(){{document.getElementById('line').textContent=line();}}
document.addEventListener('change',upd);document.addEventListener('input',upd);upd();
document.getElementById('btn').onclick=()=>{{const t=line();
  (navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).catch(()=>{{const a=document.createElement('textarea');
  a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove();}});
  document.getElementById('btn').textContent="Copied";setTimeout(()=>document.getElementById('btn').textContent="Copy line",1500);}};
</script></body></html>'''
    open(os.path.join(PAGE, "index.html"), "w").write(page)
    print("page written:", os.path.join(PAGE, "index.html"), len(have), "media files")


if __name__ == "__main__":
    main()
