"""Task 0904h: the owner's page (index.html beside this file) from its texts and the pictures in img/. ``python3 make_page.py``."""

import html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSS = (HERE / "page.css").read_text("utf-8")
JS = (HERE / "page.js").read_text("utf-8")
e = html.escape
R = {"NL": "Netherlands", "DE": "Germany", "FR": "France", "GB": "United Kingdom", "SE": "Sweden (also Norway, Denmark)", "US": "North America", "JP": "Japan",
     "XD": "Desert line", "XH": "Ore and coal line"}
NEAR = {"NL": "As you approved it.", "DE": "Dark stones; a longer, lower machine with two lids.", "FR": "A short machine with a rounded hood.",
        "GB": "The machine lies in a hollow steel sleeper; only a small box stands outside. Concrete long sleepers.",
        "SE": "Concrete long sleepers, sprung clips.", "US": "Dark tarred sleepers, spikes, a low cast machine, a hot-air duct along the rail.",
        "JP": "Rails closer together, straw-coloured cast sleepers, a machine with ribs on its lid.", "XD": "Everything on concrete, pale stones, machine in the sleeper.",
        "XH": "Heavy sleepers, stones red with iron dust, machine in the sleeper."}
WIDE = {"US": "The heating's burner and its gas tank stand beside it.", "XD": "No heating.", "XH": "No heating."}
HAND = {"NL": "Weight and lantern.", "DE": "The same lever; no lantern on this one.", "FR": "A round white weight.", "GB": "A flat box with springs, a short white lever.",
        "SE": "A square weight with a yellow band.", "US": "A switch stand: green and red plate turn with the blades.", "JP": "Weight, and a blue and yellow sign.",
        "XD": "The switch stand.", "XH": "The switch stand."}


def pic(name, title="", words=""):
    head = f"<b>{e(title)}</b>" if title else ""
    return (f'<figure><a href="img/{name}.jpg"><img src="img/{name}.jpg" width="960" height="600" loading="lazy" alt="{e(title + " " + words)}"></a>'
            f"<figcaption>{head}{e(words)}</figcaption></figure>")


def part(n, title, text, body):
    return (f'<section class="d" id="p{n}"><label class="h"><input id="c{n}" type="checkbox" value="{n}" data-id="{e(title)}"><h2>{n} · {e(title)}</h2></label>'
            f'<p>{text}</p>{body}<input id="r{n}" type="text" data-n="{n}" placeholder="A remark on {n} (optional)" aria-label="A remark on {n}, {e(title)}"></section>')


def nine(kind, words):
    return '<div class="nine">' + "".join(pic(f"{kind}_{k}", v, words.get(k, "")) for k, v in R.items()) + "</div>"


def some(*p):
    return '<div class="nine">' + "".join(p) + "</div>"


parts = [
    part(1, "The turnout from 2 m", "The same turnout, the same camera, nine times. Look at the sleepers, the stones, the machine and how the rail is held.", nine("near", NEAR)),
    part(2, "The turnout from 15 m", "From here France looks almost like the Netherlands; the others still differ.", nine("wide", WIDE)),
    part(3, "The crossing from 2 m", "Two tracks that cross. Only sleepers, stones and fastenings differ here; the rails run the same everywhere.", nine("xnear", {})),
    part(4, "The crossing from 15 m", "The same crossing from further off.", nine("xwide", {})),
    part(5, "Moved by hand", "In a yard somebody throws the blades with a lever.", nine("hand", HAND)),
    part(6, "Heating, tram and grey", "What keeps snow away, the grooves of a tram turnout, and two pictures without colour to judge the shapes.",
         some(pic("heat_NL", "Netherlands", "Electric, with a cabinet."), pic("heat_US", "North America", "Hot air, burner with a gas tank."),
              pic("tram_NL", "Tram, Netherlands"), pic("tram_US", "Tram, North America", "Plain rails with a gap beside them, in asphalt."),
              pic("tram_JP", "Tram, Japan", "Closer together, in slabs."), pic("grey_NL", "Without colour, Netherlands"), pic("grey_US", "Without colour, North America"))),
    part(7, "Asked for after the last page", "The second AI wanted to see these from other sides. Four from straight above, all at one scale:",
         some(pic("up_crossover", "Crossover"), pic("up_scissors", "Scissors crossover"), pic("up_single", "Single slip"), pic("up_double", "Double slip"),
              pic("blade", "Blade on the machine's side", "With the light on it."), pic("lever", "Hand lever and its rod"), pic("square", "Steep crossing", "The grooves the wheels run through."),
              pic("behind_rails", "Buffer stops from behind", "Known fault: the stones end in a small pit with a dark edge behind them."), pic("behind_timber", "", "The same pit."), pic("behind_frame", "", "The same pit."),
              pic("behind_block", "", "The concrete block hides most of it."))),
]
LINES = """<section class="lines"><p><b>Meant to reach:</b> a turnout looks like it does in the country you choose, not Dutch everywhere.</p>
<p><b>Reached:</b> nine looks: the Netherlands, Germany, France, the United Kingdom, Sweden, North America, Japan, desert lines, and ore and coal lines. Sleepers, stones, fastening, machine, lever, sign
and heating follow the country. A country without its own takes its neighbour's, and the app says so. Eight new kinds of track came with it.</p>
<p><b>Not part of it, or not right yet:</b> three things from the list are missing. No hand wheel at the blades: no source found. What a road crossing is paved with is noted per country but drawn
later (0904e). The guard rails differ only a little in height. No sand drifts over the desert track. The ground behind a buffer stop shows a pit (part 7). Many shapes and sizes are
estimates: the makers' own sheets could not be opened. Please judge by eye, most of all the UK lever, the Japanese machine and sign, and the desert line.</p>
<p><b>Changed on what you approved before:</b> American wooden sleepers are dark now, as when soaked in tar oil. And the hand lever moved outwards and lies lower: it stood so close that a train would have hit it.</p>
<p><b>Next:</b> after your OK the full test runs, then it goes into the app. The pit behind the buffer stops is mended first if you want it in this round.</p></section>"""
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Turnouts by country</title>
<meta name="claude:search" content="Review page for railway turnouts in nine parts of the world in Fresing Render: the same turnout and the same crossing side by side from 2 m and 15 m, hand levers, heating, tram track. Tick what looks right, write remarks, copy the picks.">
<meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}
.nine{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-bottom:16px}}.nine b{{display:block;font-size:17px;color:var(--ink)}}.nine figcaption{{font-size:15px;line-height:1.45}}
.lines{{margin:0 0 28px}}.lines p{{max-width:85ch}}@media(max-width:900px){{.nine{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}@media(max-width:560px){{.nine{{grid-template-columns:1fr}}}}
</style></head><body>
<header class="band top"><div class="in"><h1>Railway turnouts, as each part of the world has them</h1><p>Tick what looks right to you, write a remark where something is off,
press <b>Copy my picks</b> and paste the line in the chat. Click a picture to see it large.</p></div></header>
<main class="band"><div class="in">{LINES}{''.join(parts)}</div></main>
<div id="bar"><div class="in"><div id="out" aria-live="polite"></div><input type="text" id="note" placeholder="Anything else (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my picks</button></div></div>
<script>{JS}</script></body></html>"""
(HERE / "index.html").write_text(page, "utf-8")
print(len(page), "characters; missing:", [p for p in re.findall(r'src="(img/[^"]+)"', page) if not (HERE / p).exists()] or "none")
