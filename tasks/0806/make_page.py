"""Study 0806: writes the pick page (tasks/0806_page/index.html) from the texts below and the measured numbers in numbers.json."""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "0806_page", "index.html")
N = json.load(open(os.path.join(HERE, "numbers.json")))
R = N["render"]


def clip(key, title, text):
    r = R[key]
    v = "".join(f'<figure><video controls muted loop playsinline preload="metadata" poster="{key}_{t}.jpg" src="{key}_{t}.mp4"></video>'
                f"<figcaption><b>{c}</b></figcaption></figure>" for t, c in (("none", "Without animals"), ("life", "With animals")))
    return (f'<div class="clip" id="clip-{key}"><h3>{title}</h3><div class="row">{v}</div><p class="small">{text} '
            f'<b>Render time:</b> {r["none"]} s a picture without, {r["life"]} s with ({r["ratio"]} ×).</p>'
            '<button type="button" class="both">Play both together</button></div>')


def choice(k, title, what, today, options, advice, before=""):
    o = ""
    for v, name, star, is_, for_, against, when in options:
        o += (f'<label class="opt"><input type="radio" name="q{k}" value="{v}"{" checked" if star else ""}><span class="body"><b>{v} · {name}'
              f'{" <span class=star>★ my advice</span>" if star else ""}</b><span class="l"><i>What it is:</i> {is_}</span>'
              f'<span class="l"><i>For:</i> {for_}</span><span class="l"><i>Against:</i> {against}</span>'
              f'<span class="l"><i>Choose this if:</i> {when}</span></span></label>')
    return (f'<section class="q" data-k="{k}" id="q{k}"><h2>{k} · {title}</h2><p><b>You decide:</b> {what}</p><p><b>Today:</b> {today}</p>'
            f'{before}{o}<p class="adv"><b>Advice:</b> {advice}</p></section>')


WORDS = [
    ("Gull", "the big white and grey sea bird with black wing tips (a herring gull)."),
    ("Shoal", "a group of fish that swim and turn together."),
    ("Monopile", "the thick steel pipe in the seabed that a wind turbine stands on."),
    ("Build", "the moment you press Build &amp; play: the app works everything out once and keeps it. After that the film only plays it back."),
    ("Close", "the animal is big in the picture: you see its eye, its feathers or its hair."),
    ("CC0", "a free model that its maker gave away. You may use it for everything, also in films and apps you sell."),
    ("Distances", "are for a normal 35 mm lens and a Full HD film (1920 wide). In a 4K film an animal must stand twice as far away to look as good."),
]

ANIMALS = [  # key, name, ticked, scene, does it live there, seen from, feeling, text
    ("gulls-fly", "Gulls in the air", 1, "Ship, quay, harbour, wind farm", "Yes. Big gulls also rest on wind farm foundations.", "10 – 200 m", "●●●", "The most feeling for the least work. Clip 1."),
    ("gulls-stand", "Gulls that stand and fly up", 1, "Quay, deck edge, railing, bollard", "Yes", "8 – 40 m", "●●●", "They react to your machine or a walking person. Clip 2."),
    ("shoal", "Shoal round a steel leg", 1, "Under water, wind farm", "Yes. About 37 times more fish were counted near a foundation than in open water.", "3 – 10 m", "●●●", "Clip 3. Needs the camera under water first."),
    ("cows", "Cows, far off", 1, "Field beside a road or site", "Yes", "25 m and more", "●●", "Clip 4. Gives a landscape its scale."),
    ("sheep", "Sheep, far off", 1, "Field, dike", "Yes", "15 m and more", "●●", "The wool hides the shape, so easier than a cow. Not made yet."),
    ("crows", "Crows or jackdaws", 1, "Field, building site, road", "Yes", "10 – 100 m", "●●", "Our gull's flight in black. Cheap."),
    ("cormorant", "Cormorant with its wings open", 1, "Railing of a foundation, buoy, quay", "Yes, they rest on wind farm foundations.", "10 – 60 m", "●●", "Stands still and dries its wings. Hardly any movement to make."),
    ("seal", "Seal's head above the water", 0, "Quiet harbour, sandbank, wind farm", "Yes, some seals hunt round the foundations.", "20 – 80 m", "●●", "A nice surprise in a quiet shot. Not beside loud work."),
    ("geese", "Geese high up in a V", 0, "Coast, field, autumn", "Yes, in spring and autumn", "100 m and more", "●●", "A few dots in a big sky."),
    ("crabs", "Crabs and starfish", 0, "Seabed, stones round a foundation", "Yes (the exact kinds not checked)", "1 – 3 m", "●", "They hardly move. Free scans of real ones exist. Belongs with the ocean floor (task 0805)."),
    ("horses", "Horses", 0, "Field", "Yes", "30 m and more", "●●", "Everybody knows how a horse moves, so mistakes show at once."),
    ("deer", "Deer", 0, "Edge of a wood, early or late", "Yes, but not beside a working machine", "40 m and more", "●", "Only for quiet landscape shots."),
    ("dog", "Dog on a farm road", 0, "Farm", "Yes", "15 m and more", "●●", "Draws all eyes away from the machine."),
    ("porpoise", "Porpoises, far off", 0, "Open sea", "Yes, but they stay away from piling and busy ships", "100 m and more", "●", "Wrong beside a working ship."),
    ("gannet", "Gannets", 0, "Open sea", "Yes, but most of them avoid wind farms", "50 m and more", "●", "Wrong between turbines. Fine on open sea."),
]


def main():
    c = N["cost"]
    p = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         "<title>0806 · Animals that bring a scene to life – pick page</title><style>", CSS, "</style></head><body><main>"]
    p.append("<h1>0806 · Animals that bring a scene to life</h1><p>Nothing is built yet. This page shows four trial clips and asks you for "
             "six choices and a list of animals. My advice is marked ★ and already ticked. When you are done, press <b>Copy</b> at the bottom and "
             "paste the line in the lead chat.</p>")
    p.append('<h2>In short</h2><ul>'
             "<li><b>Birds and fish that we make ourselves look real</b> at the distance your films need. Gulls add the most.</li>"
             "<li><b>Our cow is good only from far off</b> (about 25 m or more). Closer, its head and legs look wrong.</li>"
             f"<li><b>They cost little:</b> {R['lo']} to {R['hi']} times the render time in these clips. A moving machine of 11,000 parts plays "
             "about as fast with them as without. Numbers at the bottom.</li>"
             "<li><b>They keep clear</b> of the machine and people, and in the built version also of the cable, the crane's load and the camera.</li></ul>")
    p.append("<h2>Words on this page</h2><dl>" + "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in WORDS) + "</dl>")
    p.append('<h2 id="clips">The four clips</h2><p>Left without animals, right with. Same camera, same light. All models are the app\'s own invented '
             "test models. The clips are small (640 wide) and rendered fast, so there is some flicker in the sea and the grass on both sides. "
             "<b>Small clips flatter:</b> look at the distance pictures in choice 3 before you judge.</p>")
    p.append(clip("ship", "1 · Gulls round a working ship", "18 gulls. They glide, lean into their turns and flap now and then."))
    p.append(clip("quay", "2 · Birds on a quay fly up when a person walks by", "17 gulls. The nearest one goes first, the others follow within a second."))
    p.append(clip("pile", "3 · Fish round a monopile", "520 silver fish and 70 brown ones. The camera under water is a trial from study 0597, not in the app yet."))
    p.append(clip("field", "4 · Cows in a field beside a machine", "10 cows: 6 eat, 2 walk, 2 stand. The feet stand still on the ground while they walk."))

    p.append(choice(1, "What do we build first?", "how big the first step is.", "The app has people that walk, but no animals.", [
        ("A", "Birds first, then the rest", 1, "First gulls in the air and on the quay. Then farm animals far off. Fish when the camera under water is there.",
         "You can use it soon in your ship and quay films. We learn from the birds before we make more.", "Fish and cows come later.", "you want to see it in a real film soon."),
        ("B", "Everything you tick, in one go", 0, "All ticked animals before anything comes to your PC.", "One release, one test.",
         "A long wait. Fish still have to wait for the camera under water.", "you have no film coming that needs birds."),
        ("C", "Nothing", 0, "We stop here.", "No work.", "The scenes stay as still as they are.", "the clips do not add enough for you.")],
        "take A. The ship and the quay are where most of your films are."))
    p.append(choice(2, "Where do the animals come from?", "who makes the models.", "Everything in the app is made by us or free to use.", [
        ("A", "We make them all ourselves", 1, "Every shape is worked out by our own code, like the gull, the fish and the cow in the clips.",
         "No licence questions, now or when you sell the app. Tiny files. Works in this public project.", "Farm animals stay far off. A cow that looks real close up is not something I can promise.",
         "animals pass by in your films and are never the subject."),
        ("B", "Ours, plus free CC0 models where ours are weak", 0, "Birds and fish ours. For cows, sheep and horses we look for a good free model.",
         "Perhaps better farm animals.", "The free farm animals I found look like toys: worse than ours. A moving cow on Sketchfab may be used only if you name its maker in every film, and I could not see how it looks.", "you want better farm animals and accept that we may not find them."),
        ("C", "Bought models", 0, "We buy a set, for example a cow with hair and ready-made movements.", "The best close-up quality.",
         "The shops allow a sold film. They do not allow the model in a public project, and in an app you sell only if nobody can take it out. Our projects can be opened in Blender, so everybody could.",
         "you need one close-up in one film. Then buy it for that film only, outside the app.")],
        "take A. If a film ever needs a close-up, buy one model for that film only."))
    dist = ('<div class="dist"><h3>How close can they come?</h3><p class="small">Cut out of a Full HD picture (1920 wide, 35 mm lens) at real size: this is what your '
            "viewer sees. Scroll each picture sideways to see the farther animals.</p>"
            + "".join(f'<div class="scroll"><img src="dist_{k}.jpg" alt="{a}"></div><p class="small">{a}</p>' for k, a in (
                ("gull", "Gull at 4, 8, 15 and 30 m. Good from 8 m. At 4 m it is smooth, like a good plastic model."),
                ("stand", "Standing gull at 4, 8, 15 and 30 m. Good from 8 m. At 4 m the legs are sticks."),
                ("silver", "Fish at 0.7, 1.5, 3 and 6 m. Good from 3 m. Closer, the fins have hard corners."),
                ("cow", "Cow at 4, 8, 15 and 25 m. Wrong up to about 20 m: the head is too pointed and the front legs bend like rubber. Good from about 25 m, sooner in high grass."),
                ("far", "The simple far gull (20 triangles) at 15, 30, 60 and 120 m. Good from 60 m. Thousands are possible."))) + "</div>")
    p.append(choice(3, "How close may the camera come?", "how much detail we make.", "No animals, so no rule.", [
        ("A", "Two levels: far and passing by", 1, "A very simple shape for far off and a good shape for passing by. The app picks the right one. It warns when an animal is too close to look real.",
         "This is what the clips show. Light and quick.", "No close-ups.", "the machine is always the subject."),
        ("B", "Also close up", 0, "A third level with real feathers and hair.", "A gull on a railing right in front of the lens.",
         "A lot of extra work per animal, heavy to render, and I cannot promise that it looks real.", "you plan shots where an animal fills the picture."),
        ("C", "Only far off", 0, "Just the simple shape, 60 m away and more.", "The least work.", "No birds on the quay. Much less feeling.", "you only want some life in the sky.")],
        "take A.", dist))
    p.append(choice(4, "On or off in a new project?", "whether animals are there without asking.", "Nothing is added to your scene without a click.", [
        ("A", "Off", 1, "You press Add life when you want it.", "No surprise in a technical film, a lifting plan or a film for a client with strict rules.", "You have to think of it.", "a wrong animal in a client's film is worse than none."),
        ("B", "Off, but the app asks", 0, "When you pick sea, quay or field, one quiet line offers Add life.", "You do not forget it.", "One more line in the panel.", "you want to be reminded."),
        ("C", "On for sea, quay and field", 0, "A few animals come with the background.", "Every scene is alive at once.", "Your technical films get birds you did not ask for.", "nearly all your films are for sales.")],
        "take A. In a lifting plan and in the Client view the button stays away altogether."))
    p.append(choice(5, "How do you use it?", "how much you set yourself.", "Plants have a brush. People are placed one by one.", [
        ("A", "One button, one slider, one list", 1, "<b>Add life</b> looks at your scene: sea gives gulls, a field gives cows. The slider goes from a few to many. In the list you untick animals you do not want.",
         "Three clicks and done. The app finds the places and keeps them clear.", "You cannot say \"this bird, there\".", "you want it to be quick."),
        ("B", "The same, and you can move them", 0, "After Add life you can also drag a group to another place, or click where birds must sit.", "Full control for a special shot.", "More buttons and about half as much work again (my estimate).", "you often plan a shot to the metre."),
        ("C", "Only by hand", 0, "You place every group yourself.", "You always know what is where.", "Slow. Easy to put a bird in the crane's way.", "you want only one or two animals per film.")],
        "take A first. B can be added later without doing anything twice."))
    p.append(choice(6, "Do birds fly up when something moves?", "whether animals react.", "Nothing in a scene reacts to anything else.", [
        ("A", "Yes, in the first step", 1, "Standing birds fly up when a person, a vehicle or a moving machine part comes near (clip 2).", "It ties the birds to your machine. This gives the most feeling of all.",
         "A little more work. After you change the motion you press Build again.", "you liked clip 2."),
        ("B", "Later", 0, "First birds that only stand or fly.", "The first version comes a bit sooner.", "Birds that stay put while a truck drives through them look wrong, so the app must keep them far from everything that moves.", "you mainly want birds in the air."),
        ("C", "No", 0, "They never react.", "Simplest.", "As B, for ever.", "you did not like clip 2.")],
        "take A."))

    p.append('<section class="tick" id="animals"><h2>Which animals?</h2><p>Tick what you want. ★ = my advice. Feeling: ● a little, ●●● a lot. '
             "\"Seen from\" is the distance at which I expect it to look good. Only gull, fish and cow have been made and looked at.</p>")
    for k, name, on, scene, lives, seen, feel, text in ANIMALS:
        p.append(f'<label class="opt"><input type="checkbox" value="{k}"{" checked" if on else ""}><span class="body"><b>{name}{" <span class=star>★</span>" if on else ""}</b>'
                 f'<span class="l"><i>Where:</i> {scene}</span><span class="l"><i>Lives there:</i> {lives}</span>'
                 f'<span class="l"><i>Seen from:</i> {seen} · <i>Feeling:</i> {feel}</span><span class="l">{text}</span></span></label>')
    p.append('</section><h2>What it costs</h2><p>Measured on the test machine: 4 processor cores, no graphics card. Your RTX 3090 is many times faster, '
             "so look at the difference, not at the seconds. Your PC has not been measured.</p>"
             '<div class="tbl"><table><tr><th>What</th><th>Measured</th></tr>'
             + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in c) + "</table></div>")
    p.append("<h2>When not</h2><ul><li>A lifting plan: never. The drawing must show only what counts.</li><li>A plain technical film: leave it off.</li>"
             "<li>A client with strict rules: many sites chase birds away. Ask first.</li><li>Under water beside a real survey: people may think that the fish were seen there.</li></ul>")
    p.append("<h2>Sound</h2><p>Gulls, wind and waves can do as much for a film as the picture. There are free recordings that you may use in a sold film "
             "(CC0). It is a small task, not a study: the app can already put music under a film, so it needs a short list of sounds and a volume slider. "
             "My advice: do it after the birds. It is not part of these picks.</p>")
    p.append("<h2>Licences</h2><p>What I could read myself and what I only saw in a search result is in the report, "
             "<code>tasks/0806-study-animals.md</code>. " + N["licence_line"] + "</p>")
    p.append('<h2>Notes</h2><textarea id="notes" aria-label="Notes" placeholder="Anything else you want to say"></textarea></main>'
             '<div id="bar"><code id="line"></code><button id="copy" type="button">Copy</button></div><script>' + JS + "</script></body></html>")
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(p))


CSS = """:root{color-scheme:light}*{box-sizing:border-box}html,body{background:#fff}
body{margin:0;color:#1c2330;font:16px/1.5 system-ui,"Segoe UI",sans-serif;overflow-wrap:anywhere}
main{max-width:1100px;margin:0 auto;padding:16px 16px 150px}h1{font-size:1.5rem;line-height:1.25}
h2{margin:2.4rem 0 .6rem;border-bottom:2px solid #479B29;font-size:1.2rem}h3{font-size:1.02rem;margin:1.2rem 0 .4rem}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}figure{margin:0}video{width:100%;height:auto;display:block;border:1px solid #d5dae1;background:#000}
figcaption,.small{font-size:.88rem;color:#4b5563}.both{font:inherit;font-size:.9rem;padding:5px 12px;cursor:pointer;border:1px solid #479B29;background:#fff;border-radius:5px}
dl{display:grid;grid-template-columns:110px 1fr;gap:4px 12px}dt{font-weight:700}dd{margin:0}
.opt{display:flex;gap:12px;border:1px solid #d5dae1;background:#f5f7fa;border-radius:8px;padding:10px 12px;margin:10px 0;cursor:pointer}
.opt:has(input:checked){border-color:#479B29;background:#eef6ea}.opt input{margin-top:5px;width:18px;height:18px;flex:none}
.l{display:block;margin-top:3px}.l i{font-style:normal;color:#4b5563;font-weight:600}.star{color:#35771d}
.adv{border-left:4px solid #479B29;padding:4px 10px}.scroll{overflow-x:auto}.scroll img{display:block;max-width:none}
.tbl{overflow-x:auto}table{border-collapse:collapse}th,td{border:1px solid #d5dae1;padding:5px 9px;text-align:left;vertical-align:top}
#notes{width:100%;min-height:4em;font:inherit;padding:6px}
#bar{position:fixed;left:0;right:0;bottom:0;background:#fff;border-top:2px solid #479B29;padding:8px 16px;display:flex;gap:10px;align-items:center}
#bar code{flex:1;min-width:0;font-size:.8rem;max-height:3.8em;overflow:auto}#bar button{font:inherit;padding:8px 18px;cursor:pointer;background:#35771d;color:#fff;border:0;border-radius:5px}
@media(max-width:640px){.row{grid-template-columns:1fr}dl{grid-template-columns:1fr}dd{margin-bottom:6px}}"""

JS = """function line(){var q=[],t=[];document.querySelectorAll('.q').forEach(function(d){var r=d.querySelector('input:checked');q.push(d.dataset.k+(r?r.value:'-'))});
document.querySelectorAll('#animals input:checked').forEach(function(b){t.push(b.value)});
var n=document.getElementById('notes').value.trim().replace(/\\s+/g,' ');
var s='0806 pick: '+q.join(' ')+'; animals '+(t.length?t.join(', '):'none')+(n?'; notes: '+n:'');document.getElementById('line').textContent=s;return s}
document.addEventListener('change',line);document.addEventListener('input',line);
document.getElementById('copy').addEventListener('click',function(){var s=line(),b=this;function ok(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy'},1500)}
function fall(){var a=document.createElement('textarea');a.value=s;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove();ok()}
if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(s).then(ok,fall)}else{fall()}});
document.querySelectorAll('.both').forEach(function(b){b.addEventListener('click',function(){b.parentNode.querySelectorAll('video').forEach(function(v){v.currentTime=0;v.play()})})});
line();"""

if __name__ == "__main__":
    main()
