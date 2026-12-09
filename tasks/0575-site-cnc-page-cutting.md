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

**Result.** The landing page's test mill now machines a part in an 80 s loop: it faces the top, mills a pocket and an
outside contour, chamfers the top edge, drills four holes, and makes six double-arm tool changes between them. The page
shows the block **as the app cuts it**: the same cut mesh as the app's view and renders, read at every frame. This is
also an app feature (version 0.2.441): any project that mills, exported with **Animation** ticked, gets its cut block
on the 3D page.

### Findings (step 1, measured on a first ~120 s program on the test mill, 3,042 frames, 510 straight moves)

The app's own cut (`machining._timeline(scene).mesh_at(frame)`) takes 3.1 ms a frame on average (55 ms at most). The
finished block's mesh has 13,342 triangles.

| Way | Size on the page | Smooth on a phone | How true | Verdict |
| --- | --- | --- | --- | --- |
| (a) **stages**: one mesh per cut stage, shown / hidden | one stage per frame: 10,248 meshes / 973,700 triangles; one every 4th frame: 3,033 / 299,368 → tens of MB, and the cut jumps from stage to stage | heavy (many hidden meshes) | exact at a stage, popping between | rejected |
| (b) **morph targets** on one mesh | not possible: every boolean changes the topology (one target per frame would hold the whole mesh again) | slow on phones with many targets | – | rejected |
| (c) **height field** played by the page: the block's top on a 0.5 mm grid (321 × 241 = 77,361 points), the first frame whole, then only the points each frame changes | 140,000 changes = 727 KB raw, 249 KB zipped | yes: only the changed points are redrawn | walls straight up; floor, pocket, contour and the chamfer's slope within the 0.5 mm grid; removed volume 54.3 cm³ (the program's 54) | **chosen** |

**Why (c):** it is small, it plays forward and back (time bar, loop) at any speed, and it follows the app's own cut
exactly, so the page never shows a cut the app doesn't make. Its limit: it handles cuts from above only. A
4th / 5th-axis block stays as at the frame shown, and the export says so ("the milled block is turned by a rotary
axis…"). An undercut (not possible with these tools) would also not show. **Chips and coolant are left out:** a fake
particle look would not match the app's own chips, and the page stays smaller without them.

### What was made

- **App:** `core/web3d_stock.py` (the grid, heights from the cut mesh, the recorder of changes) and
  `blender/web3d_stock.py` (reads the cut at every frame and puts `extras.fr_stock` on the block's node with the
  cut-face look). One call in `web3d.py` after the motion. On the page: `web/fr_stock.js` (plays the changes) and the
  block in `fr_page.js` (a top, skirt and bottom; the cut faces' own look; deeper cuts drawn a little darker so the
  cut shows under the soft baked light too).
- **Web 3D window:** "Milling: the cut block is on the page as the program plays (with Animation; cuts from above
  only)". Milling is no longer listed under "Not in the web model". The guide's web section has a **Milling** part.
  Function `web.moving` changed. PC-check line **`web3d.milling`**: the slot block is exported and checked for frames,
  whole at the start, and removed volume within 6 %. It took 13.2 s on the web machine (export 9.6 s, block 6.1 s).
- **Program** (`tools/make_site_web_models.py` `CUT_PROGRAM`, made with the app's own functions: the G-code step on
  the timeline, Milling with **Use the CNC machine**, then exported). It is in 7 steps with plain-word comments:
  1. face mill T4 faces the top 1 mm down, three passes
  2. end mill T1: pocket 60 × 40, 5 mm deep (two levels, then its wall)
  3. end mill T1: outside milled to 150 × 110 with round corners, 7 mm down
  4. chamfer mill T5 spots the four holes
  5. drill T3: four holes Ø6, 15 mm, in pecks
  6. chamfer mill T5: a 1.5 mm chamfer round the top edge, outside and in the pocket
  7. back to T1, the head up and home, a 2 s pause on the finished part

  Tool changes: 4, 1, 5, 3, 5, 1. Each tool ends in the pot it started in, and the magazine ends where it started. The
  old tool-change-only page still comes from `make_site_web_models.py test_atc --tool-changes`.
- **The loop closes:** every animated channel ends where it starts (rotation q / −q within 1e-3, the rest within
  1e-4), and the block is whole at frame 0. The spindle was the last channel that did not close: it resumed its rpm
  after the last change, so M5 now comes before the last T1 M6, and the spindle stands at the changer's orient angle.
  **Loop or "Play again":** the loop looks better here. The finished part stands still for 2 s with the head home, then
  a whole block starts again. That cut back is the same as the page's time bar jumping back.
- **Site model:** 2,001 frames (80.0 s at 25 fps).
  - The export took 419–472 s on the web machine (4 cores). The soft light bake is ~290–342 s of that, and reading
    the block 41.9–50.2 s.
  - The block: 125,863 changes, 666 KB raw.
  - The glb is 2.38 MB and the **page 2.95 MB (was 1.73 MB; budget ~6 MB)**. 83,931 triangles.
  - New caption: "An invented test mill machining a part: face, pocket, contour, chamfer, holes, with its double-arm
    tool changer".
  - A saved view **Cutting** (close on the block) is the first chip on the page. The page still opens on the whole
    machine.
  - Poster: made again at 62 s in the Cutting view. The old poster had the red "no graphics card" bar of a headless
    browser, so posters are now made with `soft=0`.

### Pictures (headless Chromium, the page as published, Cutting view, at 8 / 34 / 78 s)

1280 px: `tasks/img/0575-page-1280-three-moments.jpg`. 390 px phone: `tasks/img/0575-page-390-three-moments.jpg`. In
both, the controls are complete and the cut grows from the faced top to the pocket and contour, then the chamfered,
drilled part.

### Tests

- `tests/test_web3d_stock.py`: 9 tests of the grid, tops, recorder, frame lookup, and the JavaScript twin against the
  Python one (forward, back, forward).
- `tests/test_web3d_stock_blender.py`: the slot block of `test_machining.py` exported. Checks: removed volume = the
  slot within 6 %, half way at the middle, the last frame equals the app's own mesh point for point, nothing without
  the animation or with milling off.
- `tests/test_site_cnc_cutting.py`: the program's tools, steps and changes; each tool back in its pot; page < 6 MB,
  caption, 60–90 s; the loop closes; ~54 cm³ removed, pocket floor 6 mm and outside 8 mm deep; the page's own block at
  the first, middle and last frame (headless Chromium where it starts, else the page's `fr_stock.js` in node, which is
  what GitHub's Linux runners use).
- `tests/test_site.py`: the model's 80 s.

### Runs

- 1 lane run, red for reasons since fixed: the version stamps, two browser skips in one group where 1 is allowed, and
  the poster stub.
- `[full run]` 1 (47950166903): red on one test only. The saved-field list (`tests/data/compat/fields.json`) did not
  name the new `fr_stock` key; it is now marked "derived". The run was left to finish its other groups (all green
  but 9 and 10, still queued), then the fix was pushed.
- `[full run]` 2 (47979619896): green.
- First claim (0.2.426, 8 Dec 13:37, after ~6 h of tries): merge `main` + version. That run (48062093621) was a full
  run (`main` brought core shared files). It went red on one flaky timing test on a slow runner
  (`test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan`, passed locally); the re-run of the failed jobs
  went green, but meanwhile the claim ran out and 0566 took it over at 14:39.
- Tries every 10 min until 21:00 (others took 0.2.427 – 0.2.440 first).
- Second claim: 0.2.441, 9 Dec 10:42. Merge `main` (conflicts: CHANGELOG, the two version lines, `MIN_LINES_FULL` =
  main's 238 + 1 = 239), stamps set to 0.2.441, `[full run]` 48274088337: green.
- `main` moved twice after that with documents / site files only (other models' media of 0574, guide pictures of
  0481b): merged twice, two docs runs green (the last 48280682190 on 67e7d7f4).
- `--check` OK, fast-forward of `main` to 67e7d7f4, reuse run 48281410065 published the release.

In all: 1 lane run, 3 full runs on the branch (one red on the saved-field list, one red on a flaky timing test then
re-run green, one green), 2 docs runs, 1 reuse run on `main`.

No subagents. The independent review was skipped: there is no Windows code.

### Published

The page went out with the app release: merged to `main` with version 0.2.441 (9 Dec 2026), released, and the
landing page published by the Pages workflow. Date and time: 9 Dec 2026, 11:32 Amsterdam (release run 48281410065,
every job green; the page built from that commit draws the block whole at 0 s and cut at 40 s and 79 s: 77,361 points
cut, the height sum falling 1,267,405,263 → 1,153,441,350 → 1,148,864,587).

### Open points

- 4th / 5th-axis blocks stay as at the frame shown (the export says so). That would need a full 3D stock, not a height
  field.
- The site export takes ~7–8 minutes, mostly the soft light bake. Reading the block adds ~45 s.

**Owner's check:** open https://fresing-nl.github.io/CAD-render-animation/, scroll to "Turn it yourself", and pick the
CNC mill. On your PC: press **Cutting** (the first chip under the model) and turn the mill with the mouse while it
cuts. The block should get faced, pocketed, cut round, chamfered and drilled, and come back whole when the loop starts
again. Drag the time bar back and forth: the cut should follow. Do the same on your phone (turn with a finger).
