# 0575 – The web page's CNC mill 3D model runs a real cutting program: the block is cut on the page

**Who:** worker · **Status:** can start (7 Dec 2026) · **Branch:** your own (`task/0575-site-cnc-cutting` or the
session's)
**Started by:** lead, 7 Dec 2026 23:5x (owner 23:34: "the cnc mill 3d webpage should also run a little cutting program,
atleast more that the current one"; box 23:4x: **"Cuts a part"** – a short real program, the block visibly cut on the
page; "yes, push") · **Model:** Opus · effort High
**Area:** `tools/make_site_web_models.py` (`ATC_PROGRAM` → a cutting program, the `test_atc` entry), the page's model
card / caption (`tools/build_site.py --web-model`, `site/media/`), **if needed** the web export of machining: a **new**
module (e.g. `blender/web3d_stock.py` + `core/web3d_stock.py`) with **one** call in `web3d.py` and one line in
`ui_web3d.py`'s "Not in the web model" text; tests. **Not:** `gcode.py` (0558 and 0555 change it), `machining.py`'s
cutting itself (read it, call it), the 3D page's player beyond what the stock needs.

## Why

The landing page's "Turn it yourself" CNC model (`site/media/test_atc.page.html`, the invented test mill of
`tools/make_test_atc.py`, made by task 0111 / 0175 / 0250) only runs **four tool changes** – no cutting. The app cuts
stock in Blender (`blender/machining.py`, chips in `chips.py`, coolant), but the web export leaves milling out
(`ui_web3d.py` ~l. 91: "Not in the web model: … milling, chips and coolant (as at the frame shown)"). The owner wants
the page's mill to **machine a part**: a visitor turns the model and sees the block being cut. He also shows the site
at the **Dockwize pitch on Wednesday 9 Dec** – aim to have it on the page by then, but **done well beats done fast**.

## The work

1. **Findings first (≤ 1½ h, in the report):** how can the cut stock travel in the web model (glTF + the page's own
   player, `web3d*.py`, `site/…/player`)? Candidates, each measured on the program of step 2: (a) the stock as a few
   **stages** (one mesh per cut stage, shown / hidden by keyed visibility – glTF has no visibility keys: scale-to-zero or
   the player's own events), (b) **morph targets** on one stock mesh (needs one topology), (c) the player removes
   material itself from a height field (a voxel / dexel stock in JS, tool path in the file), (d) anything better you
   find. For each: page size (today 1.73 MB; aim ≤ ~6 MB, say if more), smoothness at 25 fps on a phone, how true the
   cut looks (walls, floor, the chamfer), work, what it breaks. **Pick one, say why.** Chips / coolant: only if cheap
   (a simple particle look in the player) – else leave them out and say so.
2. **The program:** a short, real, readable G-code (comments in plain words, like `ATC_PROGRAM`) on the test mill's
   tools – about **60–90 s of motion**: face the top (face mill), a **pocket** and an **outer contour** (end mill),
   a **chamfer** round the top edge, a few **drilled holes**, with the double-arm tool changes between them (keep the
   changer's show), rapids up and away at the end. **The loop must close:** the last frame = the first (the stock comes
   back whole at the loop's seam, the tools back in their pots) – or the player stops at the end with a "Play again"
   (say which looks better). The cut must match what the app itself cuts (`machining.py`) – make it with the app's own
   functions, as a user would (G-code step on the timeline), then export.
3. **On the page:** `make_site_web_models.py test_atc` makes it, `build_site.py --web-model` puts it on the page; new
   caption ("An invented test mill machining a part: face, pocket, contour, chamfer, holes, with its double-arm tool
   changer" – plain words); the poster picture made again. Look at it in headless Chrome at 1280 and 390 px (the
   player's controls, the cut at three moments – pictures in the report).
4. **If the app's export changed** (step 1's choice needs it): the Web 3D model window says it ("Milling: the cut
   stock is on the page" instead of "Not in the web model: … milling"), the guide's web section, the function list's
   `changed=`, a PC-check line if the export's time changes much. That part is an **app change** → lane runs, one
   `[full run]`, version claim, release – **CI is jammed tonight (3–4 h per full run, seven green tasks wait for the
   claim)**: if the page would miss Wednesday because of it, ask the lead whether the page may go out first from your
   branch's export (site-only push) and the app change merge after.

## Rules

- **Only the invented test mill** (`make_test_atc.py`) – **never the Fresing 400**, not a look-alike, not its size class.
- The page stays one offline-capable file per model as today (0111's rules); no outside downloads at view time.
- Keep the old tool-change program in the file (a second entry or a flag), so the earlier page can be made again.

## Tests

`tests/test_make_site_web_models*.py` (or what `grep -l make_site_web_models tests/` finds): the program's tool list,
the loop closes (stock + tools), the file size under your budget, the player shows the stock at the first / middle /
last frame (headless). If the app's export changed: its unit tests + the web-model real-app group.

## Done when

- [ ] findings with numbers + the choice (report)
- [ ] the cutting program; the page's model cuts the block; poster + caption; 1280 / 390 px pictures in the report
- [ ] on the published page (site-only push, or merged with the app change) – say which and when
- [ ] report with an **"Owner's check"** line (open the page on PC and phone, turn the mill while it cuts)

## Running beside it (7 Dec 23:5x)

- **0480g** (exploded views on the 3D page – `web3d.py`, `ui_web3d.py`, `web3d_xview.py`, `core/web3d_lead.py`, green
  run in progress): **your call in `web3d.py` and your line in `ui_web3d.py` go in after 0480g merges** – merge `main`
  first; your new module meanwhile.
- **0558**, **0555** change `gcode.py` – you only call it.
- **0574** (site render kit round 3) – `site/render_kit/`, `tools/site_projects/`; later `site/media/` pictures: whoever
  pushes `site/` second merges `main` first. **0576**, **0577** – nothing shared.

## Report (filled in by the chat that did the task)
