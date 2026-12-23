"""Study 0828: writes the pick page (tasks/0828_page/index.html) from the texts below and tasks/0828/numbers.json. The form is study 0806's."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "0806"))
from make_page import CSS, JS, choice  # noqa: E402

N = json.load(open(os.path.join(HERE, "numbers.json")))
OUT = os.path.join(HERE, "..", "0828_page", "index.html")


def pic(name, title, text):
    return (f'<figure><a href="{name}.jpg"><img src="{name}.jpg" alt="{title}" loading="lazy"></a><figcaption><b>{title}</b> {text}</figcaption></figure>')


WORDS = [("Seabed", "the ground under the sea."),
         ("Seagrass", "real grass that grows on sand under water. Weed (wrack, kelp) is something else: it only holds on to stones and steel."),
         ("Sight", "how far you can see under water. The app calls it Clarity."),
         ("ROV", "the robot with a camera and lamps that looks at the cable."),
         ("0805", "the task that makes today's detailed ocean floor (round 4 runs now). This study builds on it.")]

AREAS = [("north-sea", "North Sea and Dogger Bank", 1, "sand, sand waves, shells; weed only on stones and piles", "0805 has the ground. Only water, light and depth are missing."),
         ("baltic", "Baltic", 1, "boulders, clay, mussels, dark weed; soft mud in deep water", "Trial floor on this page."),
         ("gulf", "Persian Gulf", 1, "pale sand, short seagrass, coral heads; muddy sand in deep water", "Trial floor on this page."),
         ("norway", "Norwegian fjord and coast", 1, "rock, dense kelp, white coral from about 40 m", "0805 has rock and kelp. The coral is new."),
         ("us-east", "US east coast", 1, "rippled sand with sand dollars, boulder fields", "Little new to draw."),
         ("taiwan", "Taiwan Strait", 1, "sand and mud, big moving sand waves, murky", "Little new to draw. I found no measured sight."),
         ("mediterranean", "Mediterranean", 1, "clear blue water, seagrass meadows to 24 – 45 m, pink stony balls below", "Reuses the Gulf's seagrass, with longer leaves."),
         ("reef", "Tropical reef", 0, "corals of every shape", "The most beautiful and by far the most work."),
         ("kelp-forest", "Kelp forest, California", 0, "giant kelp up to the surface", "Tall plants that move with the waves: new work."),
         ("antarctic", "Antarctic", 0, "very clear water, long brown straps, stones scraped by ice", "Hardly any cable work there.")]


def main():
    p = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         "<title>0828 · Sea floors of the world – pick page</title><style>", CSS,
         "figure img{width:100%;height:auto;display:block;border:1px solid #d5dae1}.row{margin:12px 0}</style></head><body><main>",
         "<h1>0828 · Sea floors of the world</h1><p>Nothing is in the app yet. Two trial floors show the idea. Then six choices and a list of "
         "areas. My advice is marked ★ and already ticked. When you are done, press <b>Copy</b> at the bottom and paste the line in the lead chat.</p>",
         "<h2>In short</h2><ul><li><b>It works on 0805's floor.</b> The same builder makes the Gulf and the Baltic: other colours, other water, "
         "a few new things to lie on the ground.</li>"
         "<li><b>The water does half the work.</b> Today every sea has the same blue-green. One colour per area makes the biggest difference.</li>"
         "<li><b>Below about 50 m there are no leafy plants anywhere</b> in the areas I looked at. A bare floor with burrows and shells is right there, not unfinished.</li>"
         f"<li><b>Render time:</b> {N['short']}</li></ul>",
         "<h2>Words on this page</h2><dl>" + "".join(f"<dt>{a}</dt><dd>{b}</dd>" for a, b in WORDS) + "</dl>",
         "<h2>The two trial floors</h2><p>The app's own test cable on the seabed, same camera and same light in all four. Click a picture for the full "
         "size (2560 wide). The colours are my estimate from descriptions, not measured.</p>",
         '<div class="row">', pic("gulf_10", "Persian Gulf, 10 m.", "Pale shell sand, short seagrass, a few coral heads, turquoise water."),
         pic("baltic_10", "Baltic, 10 m.", "Boulders, shell and gravel, mussels, bladder wrack and dark red weed, green-brown water."),
         pic("gulf_40", "Persian Gulf, 40 m.", "Muddy shell sand with burrows. No plants."),
         pic("baltic_40", "Baltic, 40 m.", "Soft dark mud with burrows, now and then a stone. In reality you need a lamp here."), "</div>",
         '<div class="row">', pic("gulf_10_wide", "Gulf from farther off.", "You see about 16 m far."),
         pic("baltic_10_wide", "Baltic from the same place.", "You see about 6 m far. This is how it is there; in a film you come closer or make the water clearer."), "</div>",
         '<div class="row">', pic("sand_10", "For comparison: 0805's sand (round 3), 10 m.", "The water colour of today."), "</div>",
         "<p><b>What is not good yet:</b> the coral heads look like round stones and need better shapes and colours. The Baltic could have more stones. "
         "The weed does not move.</p>"]
    p.append(choice(1, "Which areas first?", "the order. Tick the areas themselves in the list below.", "One floor, of the North Sea kind.", [
        ("A", "Where you work, in small steps", 1, "First the area list with North Sea, Baltic and Gulf. Then Norway, US east coast, Taiwan and the Mediterranean. Good-looking areas last.",
         "You can use it soon. Each step comes to your PC by itself.", "No reef for a while.", "your films show cable and wind farm work."),
        ("B", "All work areas in one go", 0, "All seven at once.", "One test for you.", "A long wait.", "no film needs it soon."),
        ("C", "The good-looking ones first", 0, "Reef, kelp forest and Antarctic first.", "The nicest pictures.", "Much more work, and hardly any cable lies there.", "you want one eye-catcher for sales.")], "take A."))
    p.append(choice(2, "How do you choose an area?", "where you click.", "You pick the kind of ground: sand, gravel, boulders, mud, rock.", [
        ("A", "A list, and a place on the map fills it in", 1, "One list <b>Area</b> above the kind of ground. If your project has a real place, the app proposes its area. You can always choose another.",
         "One click. Works without a map.", "One more row in the panel.", "you want it simple."),
        ("B", "Only the list", 0, "No link with the map.", "A bit less work.", "You must know the area yourself.", "you never use real places at sea."),
        ("C", "Only the place on the map", 0, "No list.", "No wrong area.", "No Gulf floor without a place.", "every film is a real project.")], "take A."))
    p.append(choice(3, "What happens when you change the depth?", "whether the floor follows.", "0805 lets the weed fade out with depth. The ground stays.", [
        ("A", "The floor follows, and you can hold it", 1, "Ground, plants and light change with the depth. As soon as you pick a kind of ground yourself, that one stays.",
         "It is right by itself.", "The picture changes when you type another depth.", "you want it right without knowing the seabed."),
        ("B", "Only plants and light follow", 0, "You choose the ground yourself.", "No surprise.", "Boulders and weed ground at 90 m is your own mistake.", "you know what lies at the site.")], "take A."))
    p.append(choice(4, "Does the water get the area's colour and sight?", "whether the Baltic may be green and murky.", "One colour for every sea. You set the clarity yourself.", [
        ("A", "Colour and a clear enough sight", 1, "The area's colour. For the sight the app takes the clear end of what is normal there and says so. Your own number always wins.",
         "It looks like the place and you still see the machine.", "A little prettier than a normal day.", "films for clients."),
        ("B", "As it really is", 0, "Baltic 5 m, Taiwan 3 m.", "Honest.", "You often do not see your own machine.", "films that explain a survey."),
        ("C", "Leave the water alone", 0, "Only the ground changes.", "Nothing to learn.", "All seas look alike. The pictures above lose half of their effect.", "you like today's blue-green.")], "take A."))
    p.append(choice(5, "How dark is it in deep water?", "the light at 40 m and deeper.", "Brighter than real, so that you see the machine.", [
        ("A", "Stay bright; lamps later", 1, "As in the pictures. Lamps on the ROV with a dark sea round them become a task of their own, after the camera under water.",
         "Works now.", "Not how it looks on an ROV's screen.", "the machine must be seen."),
        ("B", "Dark with lamps, now", 0, "First the lamps, then the areas.", "The most real picture of deep water.", "The areas wait. Light through murky water renders slowly (not measured).", "you have an ROV film coming.")], "take A."))
    p.append(choice(6, "Use the free ground maps of Europe?", "whether the app looks up what lies at a place.", "The app does not ask the internet for this.", [
        ("A", "Later, after the areas", 1, "At a real place the app asks a free European map: \"sand, 34 m deep?\" and you say yes or no.",
         "Better than the area's average.", "Only European seas for the ground. A map square is about 100 m and can be wrong.", "you have real sites in Europe."),
        ("B", "Never", 0, "The area list is enough.", "Nothing goes to the internet.", "You type depth and ground yourself.", "you always have the client's survey.")], "take A. A client's own survey always wins from a free map."))
    p.append('<section class="tick" id="animals"><h2>Which areas?</h2><p>Tick what you want. ★ = my advice. They come in this order.</p>')
    for k, name, on, look, text in AREAS:
        p.append(f'<label class="opt"><input type="checkbox" value="{k}"{" checked" if on else ""}><span class="body"><b>{name}{" <span class=star>★</span>" if on else ""}</b>'
                 f'<span class="l"><i>What you see:</i> {look}</span><span class="l"><i>Work:</i> {text}</span></span></label>')
    p.append('</section><h2>What it costs</h2><p>Measured on the test machine: 4 processor cores, no graphics card. Your RTX 3090 is many times faster, '
             "so look at the difference, not at the seconds. Your PC has not been measured.</p>"
             '<div class="tbl"><table><tr><th>Floor</th><th>Draft, 800 wide</th><th>Against plain sand</th><th>Big picture, 2560 wide</th></tr>'
             + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in N["rows"]) + "</table></div>")
    p.append("<h2>How sure am I?</h2><p>The scientific pages are blocked on this machine. I read most facts in search results, not in the whole paper. "
             "What is an assumption is marked in the report, <code>tasks/0828/AREAS.md</code>. Each area is checked again before it is built.</p>")
    p.append('<h2>Notes</h2><textarea id="notes" aria-label="Notes" placeholder="Anything else you want to say"></textarea></main>'
             '<div id="bar"><code id="line"></code><button id="copy" type="button">Copy</button></div><script>'
             + JS.replace("0806 pick", "0828 pick").replace("; animals ", "; areas ") + "</script></body></html>")
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(p))


if __name__ == "__main__":
    main()
