# 0678 – Study: the 3D page round 2 – which of today's features reach it, size and speed (findings only)

**Who:** worker · **Status:** done – findings (14 Dec) (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0678-web-3d-page-round-2`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0678-web-3d-page-round-2.md`, `tasks/0678/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The 3D page (the Web 3D export, one file since 0516) is used a lot (owner). Many features merged since its last
check. Find out:
1. Per feature since 0.2.389 (list them from CHANGELOG): shown on the page / shown wrong / missing, and what it would take
   (data in the page, player code, size). The open rows that already plan some (0579g video on the page – the owner
   decides; 0613 multi-crane clip; 0651 soft parts; 0407 the sea) – note, don't redo.
2. Size and speed: the crane, a workshop with the machine, the 25k ship – page size, open time and frames per second in
   headless Chrome here (say it is not the owner's PC), memory.
3. The units choice and Light mode on the page.
4. Ranked proposals (gain for a sales person / cost), fix rows by file set (`web/` player vs `blender/web3d*.py`).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0678/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0678/`
- [x] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 13–14 Dec 2026 (findings only; no app code changed, nothing merged).

### In short (for the owner)

- **A workshop with a door cannot be made into a 3D page today** – the export stops with an error. Small fix, first.
- **Only imported CAD parts reach the page; most of what the app makes does not**: the workshop (machine and doors float
  in the air), all lifting gear, the cranes' rope, the beam of a two-crane lift, people, props, ground and halls.
- **Works:** lead motions with stops, exploded views, the overhead crane, "Open the doors", the milled block, screens
  (as a still), units. The roller door's curtain stays shut.
- **Pictures bigger than 20 cm (Poly Haven, ambientCG, your texture folders) are lost**: a 1 m chequer came out white.
- **Big models are too slow**: the 25,000-part ship page is small (5.7 MB, opens in 7 s here) but needs ~48,000 draw
  calls a picture – 0.5 a second on this machine (no graphics card). On your PC I *expect* only a few a second.
- Light / Dark of the app does not reach the page; I'd keep the page as it is.

### What was measured where

- Exports: Blender 5.2.3 as a Python module on the **4-core web machine** (no graphics card), test-tour projects built
  by `tour.build_all` on 0.2.523 (`main` 13 Dec 23:5x) and the 0610 two-crane lift of the PC check (`_tandem_beam`);
  texture size 256 for the small pages, the panel's defaults (1024, Live light, Surroundings None) for the ship.
- Pages: **headless Chromium with SwiftShader (software graphics) on the same machine** – frame rates here say nothing
  absolute about a PC with a graphics card; draw calls and triangles per picture are the same everywhere.
- Scripts: `tasks/0678/export_sets.py` (build, export, list what of the shown scene is not on the page),
  `ship_export.py`, `measure_page.js` (open time, fps while turning, draw calls, memory), `texture_scale.py`.
  Results: `tasks/0678/results/`.

### 1. Features since 0.2.389 and the page

Legend: ✓ on the page · ◐ on the page but wrong / partly · ✗ missing · – nothing to show in 3D (app only).
"How seen": **E** = exported and compared object by object, **C** = from the code only.

| Version(s) · task | Feature | Page | How seen | What it would take |
| --- | --- | --- | --- | --- |
| 0.2.427 / .453 · 0572b/e | Lead motions made of lead motions, stops as chips | ✓ | E (crane: 5 sliders, stops) | – |
| 0.2.478 / .512 · 0572c/d | Bars on the slider, shorter menu with ◆ | – (app) | C | bars on the page: player only, small; not needed |
| 0.2.392 / .402 / .420 · 0480f/i/g | Exploded views, each piece its own way, as sliders | ✓ | E (crane, sequence: views as sliders) | – |
| 0.2.448 · 0480h | Trail lines on an exploded view | ✗ | C (`fr_kind` "trail" is not a part) | trails as page lines (data + player), small–M |
| 0.2.449 · 0480j | Screws unscrew as a view comes apart | ◐ expected ✓ | C (keys of the parts) | – (not looked at frame by frame) |
| 0.2.441 · 0575 | Milled block cut on the page | ✓ | C + PC-check line `web3d.milling` | – |
| 0.2.467 · 0610 | Multi-crane: one slider for the lift | ◐ | E: the master slider and both cranes move (7 motions, 8 joints); **the beam (`FR load box`) and both ropes are missing** | B1 below; each crane's share + clip = **P0613 / 0613** (planned) |
| 0.2.502 · 0612 | Plan sheets for a multi-crane lift | – | | |
| 0.2.192 (older) · reeving | Crane rope reeved, sheaves, drum | ✗ | E (`fr_reeved`: 5 objects per crane) | B1 – the rope changes length with the slider: a drawn shape per moment (0142's tube path) |
| 0.2.460 / .464 / .470 / .487–.490 / .500 · 0602–0604 | Slings that look real, slings round a part | ✗ | E (`fr_rigging`: "FR wrap Pipe A/B") | B1 |
| 0.2.466 / .471 · 0606/0607 | Own lifting gear in a plan | ✗ | C (same `fr_rigging` objects) | B1 |
| 0.2.419 / .398 · 0546/0545 | Lifting gear window / canvas | – | | |
| 0.2.465 · 0617 | Overhead crane made by the app | ✓ | E (53 of 61 objects; only the floor helper missing; its slider "Lift and move" on the page) | – |
| 0.2.457 / .473 / .493–.495 / .514 · 0618/0621 | Workshop: walls, rooms, roofs, floors, columns, lamps, looks | ✗ | E (38 of 38 workshop objects missing, `fr_ws_part`) | B2 |
| 0.2.485 / .491 / .492 / .499 · 0622 | Doors that open, "Open the doors" | ◐ **export stops** | E: with a door the export ends in `AttributeError: 'Look' object has no attribute 'file_image'` (F1). With that worked round (study script only): doors ✓ and their slider ✓ (6 joints), **the roller door's curtain stays as at the frame shown** (its shape is drawn by Geometry Nodes) | A (fix), B2 (curtain / sectional panels) |
| 0.2.458 · 0619 | Your floor plan under the floor | ✗ | C (not a part) | with B3 (ground) |
| 0.2.474 · 0627b | The ground round the machine (Outdoor tab) | ✗ | E (16 terrain tiles, 131k triangles; also with Surroundings "As in the project") | B3 |
| 0.2.475 · 0637 | Halls: worked floor, warehouse racks | ✗ | E (quay / hall objects never go; only a vessel deck does, 0106) | B3 |
| 0.2.498 / .515 / .520 / .521 · 0579b/e/c | Screens: video on a display, ready-made screens, shaped corners | ◐ | E (operator set: 3 screens + 2 screen models on the page, as their still picture) | the video = **0579g** (planned; the owner decides on 0579g's video on the page) |
| 0.2.397 / .412 / .434 / .462 / .479 · 0404/0554/0405/0578/0403 | Fine sea, Hs + Tp, sea to the horizon, foam only round what floats, ocean types for vessel and wake | ◐ | E (fine_sea, vessel with "As in the project": the page draws its own older sea, `sea_state` "CALM", no ocean type) | **0407** (planned) |
| 0.2.403 / .477 · 0532b/c | Lay line, tensioners grip the cable | not checked | – | (tracks and cables go since 0142; the `lay` set was not exported) |
| 0.2.425 / .433 / .437 / .522 · 0508–0511 | Assets window: Poly Haven, ambientCG, Blendkit, own texture folders | ◐ | **E: a 1 m chequer (4 × 4 squares) became one plain white tile** – every look is baked as one 20 cm square and repeated | C |
| 0.2.407 · 0364 | No full-size pack file on the page | ✓ | C + its tests | – |
| 0.2.390 · 0526 | Sort parts keeps your own material | ✓ (any Principled material) | C | – |
| 0.2.480 / .493 … .518 · 0536b–k | Units everywhere; 0.2.509 the page in output units | ✓ | E (`units` block on every page; Metric default; the page's unit button) + PC-check line `web3d.units` | – |
| 0.2.513 · 0549b | Look: Dark, Fresing Light, Follow Windows | – | C: the page keeps its own dark buttons on a light ground (plain) or over the sky | optional: follow the visitor's own browser setting (D) |
| 0.2.510 · 0608 | A hole shows its own size | not checked | – | the page measures Ø from its own face data (0135), not from `fr_axis_radii` |
| 0.2.128 (older) · people, 0.2.124 props | People and props for scale | ✗ | E (vessel set: "Person", "IBC tank"; operator set: the operator + tool trolley) | B3 |
| Crane mats (lifting) | Outrigger mats | ✗ | E ("Tour crane mat 1–4") | B1 |

Everything else in 0.2.390 – 0.2.523 (PC check, update window, search, guide, Client view, parts list, PDF, queue,
backups, inner changes) is app-only.

### 2. Size and speed (4-core web machine, headless Chromium, software graphics – not the owner's PC)

| Page | Parts / triangles | Page file | Export | Opens in | Pictures a second while turning (default · Phone · Best) | Draw calls per picture | Chrome memory |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Crane (test tour) | 20 / 7,046 | 1.5 MB | 1.2 s | 0.9–1.5 s | 30 (24 on a busy run) · 10 · 6 | 20 | ~0.65–0.8 GB all processes; JS 6 MB |
| Workshop + mill + doors (walls missing) | 54 / 11,041 | 1.7 MB | 6.7 s ¹ | 1.4–2.0 s | 30 · 10.5 · 6.9 | 61 | JS 7–8 MB |
| Overhead crane in the mill | 61 / 39,241 | 2.1 MB | 2.9 s | 1.1–1.7 s | 22 · 7.5 · 4.5 | 85 | JS 7 MB |
| Two-crane lift (beam, ropes missing) | ~150 / 96,398 (192,796 drawn) | 1.7 MB | 2.7 s | 2.5–3.7 s | 7.5 · 4 · 2.9 | 276 | JS 9–11 MB |
| **25k ship** (`stress_ship.py --size 25k`, Normal, panel defaults) | **23,840 / 5.32 M** | **5.7 MB** (15 MB model inside, packed) | **38 s** (import 70 s; Blender peak 2.7 GB) | **7.1–8.1 s** | **0.5 · 0.4 · 0.3** | **47,680** | **1.2–1.45 GB**; JS 110–132 MB |

¹ with F1 worked round in the study script. "Default" = what a visitor gets: the page finds no graphics card here, says
so in its red bar, takes Phone, switches shadows off and caps at 30 a second. The page file always holds ~1.3 MB of
player code. Sizes are at texture size 256 for the small pages; the ship's at the panel's 1024.

**Reading it:** bytes and open time are fine even for the ship (gzip-packed model, 0175). The frame rate on big models
is set by **draw calls**: 47,680 for the ship (exactly two per part, also with shadows off – parts with two pieces /
materials or the edge lines; not taken apart here), one per part on the crane, ~4,000 on the old demo (0149). 0149's rank 4 ("merge still parts per material, instance copies": ~4,000 → ~450 on the demo) was
never built. *Expectation, not measured:* WebGL in Chrome costs roughly 5–20 µs of the processor per draw call, so
48,000 calls are ~0.25–1 s a picture on a fast PC too – **a few pictures a second on the owner's RTX 3090, at best**;
merged, the ship would need a few hundred calls.

### 3. Units and Light mode on the page

- **Units ✓** (0536i): every page carries the project's Units for outputs (`ST.units`: size, distance, mass …, decimal
  sign, knot); the measure tool, part cards and slice fields write in them; the Measure panel's unit button switches to
  Metric / Imperial for the visit. The Film's captions and labels are written in them at export. Nothing missing found.
- **Light mode –**: the page has no theme of its own; its buttons are dark glass over the picture, the plain page has a
  light ground with dark text. The app's Look (0549b) is the user's screen, the page is the customer's: I'd keep it.
  Optional small task: follow the visitor's browser (`prefers-color-scheme`) for the menu panels only.

### 4. Ranked proposals (gain for a sales person / cost)

| Rank | What | Gain | Cost | Files |
| --- | --- | --- | --- | --- |
| 1 | **A: the export never stops on a material without a Principled BSDF; only used slots are read** | every workshop with a door can be exported again; no wasted bakes | S | `blender/web3d.py` (`Look.__init__`'s early return; the looks loop in `_steps_inner`) + a test |
| 2 | **B1: lifting on the page** – gear (`fr_rigging`), reeved rope / sheaves / drum (`fr_reeved`), box loads, multi-crane spreaders, crane mats; the rope's length follows the sliders | a lift plan the client can turn and play; today the hooks hang in the air | M–L | `blender/web3d.py` `objects()` gets a hook list (each family says `web_objects(scene)`, as screens do since 0579b3); `lifting_rig.py`, `lifting_rope.py`, `lifting.py`, `lifting_multi_sets.py` add theirs; the rope as a drawn shape per moment (`web3d_drawn.py`) |
| 3 | **D: fewer draw calls** (0149 rank 4): merge still parts per material at load, instance copies, keep a part id per vertex for clicking / Slice / fade | big models usable on the page (ship: ~48,000 → a few hundred calls, expected) | L | `web/fr_page.js` (+ `fr_tools.js` picking), `core/web3d.py` (part ids) |
| 4 | **B2: the workshop on the page** – walls, roof, floor, columns, lamps (still objects, their looks), the roller curtain and sectional panels moving with "Open the doors" | the machine in its hall for a customer | M | `blender/maker_workshop.py` / `maker_doors.py` (`web_objects`), `blender/web3d_drawn.py` (curtain / panels per moment) |
| 5 | **C: each look baked at its own size** – a picture material's `size_m` (and the workshop looks' own repeat) as its tile size instead of 20 cm | wood, bricks, sheets, concrete look as in the app | M | `blender/web3d.py` (`Baker.tiles` per look), `core/web3d.py` (`box_uv` per material) |
| 6 | **B3: ground, halls, people and props** as ticks of "As in the project" (Ground, Hall, People and props) | scale and setting for sales pictures | M | `blender/web3d_env.py`, `core/web3d_env.py` (choice keys), `blender/ui_web3d.py`, `props.py` (additive) |
| 7 | D2: page menus follow the visitor's light / dark browser setting | small | S | `web/fr_player.js` (CSS only) |

Planned elsewhere, not redone: **0579g** (video on screens – owner decides), **0613 / P0613** (multi-crane shares +
clip; needs B1 for the beam and ropes to be worth it), **0651** (soft parts), **0407** (the sea: ocean types, fine sea,
wake, foam).

### Choices for the owner

1. **Lifting plans on the 3D page** (rope, slings, the load) – ★ **yes, next after the crash fix**: a lift the client can
   turn and play is the strongest sales use; without the rope the page looks broken.
2. **The workshop on the page** – ★ **yes, after lifting**: the hall around the machine is what the workshop maker is for.
3. **Big models (the 25k ship at 0.5 a second here)** – ★ **a draw-call task before more page features**: every bigger
   machine you send hits it; it is the only fix that scales.
4. **Ground, halls, people and props on the page** – ★ **yes, as ticks that start off**: they add scale, but also size.

### For the lead – proposed tasks (number blank)

| No. | Title | Files owned | Waits for | Model · effort |
| --- | --- | --- | --- | --- |
| | Fix: the 3D-page export stops on a look without a Principled BSDF (a workshop door); read only the slots a part uses | `blender/web3d.py` (`Look`, the looks loop), `tests/test_web3d*.py` (new test with a door) | – (Web 3D lane free; 0585g does not touch it) | Sonnet · Medium |
| | 3D page: lifting gear, the reeved rope, box loads and crane mats (B1) | `blender/web3d.py` `objects()` hook (additive), `lifting_rig.py`, `lifting_rope.py`, `lifting.py`, `lifting_multi_sets.py` (one `web_objects` each), `web3d_drawn.py` (rope per moment), PC-check line `web3d.lifting`, tour stop | the fix above; tell **P0613 / 0613** (their clip assumes beam + ropes) | Opus · High |
| | 3D page: fewer draw calls for big models – merge still parts, instance copies (0149 rank 4) (D) | `web/fr_page.js`, `web/fr_tools.js` (picking by part id), `core/web3d.py` (ids); a Heavy PC-check line on the ship | – (page code only; can run beside B1, which is on the Blender side) | Opus · High |
| | 3D page: the workshop and its doors (B2) | `blender/maker_workshop.py`, `maker_doors.py` (`web_objects`), `blender/web3d_drawn.py` (curtain / panels) | the fix; B1 (shares the `objects()` hook and `web3d_drawn.py`) | Opus · Medium |
| | 3D page: each look at its own size (C) | `blender/web3d.py` `Baker.tiles`, `core/web3d.py` `box_uv` | the fix (same file; one after the other with B1 / B2) | Opus · Medium |
| | 3D page: ground, halls, people and props as surroundings ticks (B3) | `blender/web3d_env.py`, `core/web3d_env.py`, `blender/ui_web3d.py`, `props.py` (additive), `tests/data/compat/fields.json` | B2 | Sonnet · Medium |
| | 3D page menus follow the visitor's light / dark setting (D2, optional) | `web/fr_player.js` (CSS) | D (same page files) | Sonnet · Low |

Side by side: the D row (page JavaScript) can run beside any Blender-side row. B1, B2, C and the fix all touch
`blender/web3d.py`: one after the other (fix → B1 → B2 → C), or B1 first adds the `objects()` hook and the others only
add their `web_objects`. Running tonight: none of 0585g / 0621f / the preps edits `web3d*.py`; P0613's prototype
(`prep/…`) may touch `web3d_lead.py` – check before B1.

### Open points

- Not checked: the `lay` set (tensioners, lay line), 0480j frame by frame, 0608's Ø on the page, the 100k ship.
- Frame rates on a real graphics card: only the owner's PC can say (one line for a later PC-check Heavy: the 25k ship
  page's fps and draw calls).
- Memory: "Chrome memory" sums every Chrome process on the machine during the run (one browser at a time).
- Pictures: `tasks/0678/img/page_workshop_doors.jpg`, `page_two_crane_lift.jpg` (2560 px, the page as it opens here;
  the red bar is the page's own "no graphics card" warning on this machine) and two 100 % crops.
- No branch with code: the F1 workaround lives only in `tasks/0678/export_sets.py` (`FR0678_PATCH=1`), never in the app.
