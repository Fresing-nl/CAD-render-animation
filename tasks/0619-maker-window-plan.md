# 0619 – Surroundings W1b: the maker window (Outdoor · Workshop tabs) and your floor plan under the floor

**Who:** worker · **Status:** running · **Branch:** claude/upbeat-tesla-q359a8
**Started by:** lead, 10 Dec 2026 (study 0571 picked 22:22 – picks table at the top of
`tasks/0571-study-surroundings-maker-round-2.md`) · **Model:** Opus · effort High
**Area (only these):** new `fresing_render/core/dxf_read.py`, `core/plan.py`; new `blender/maker_window.py`,
`blender/maker_plan.py`, `ops_maker.py`, `ops_maker_plan.py`, `ui_maker.py`; their tests + a real-app test; additive:
`core/locations.py` (one kind "Surroundings"), `props.py` (the plan's and the window's saved choices), `ui_topbar.py`
(one Fresing-menu entry), `blender/travel_check.py` + `core/travel_check.py` (one kind "floor plan"),
`blender_manifest.toml` + the packaging and set-up files that list wheels (**pypdfium2**), `THIRD-PARTY-NOTICES.md` +
`fresing_render/licenses/`, `docs/COMPANY-USE.md` only if something reaches the network (nothing should); appends to
`tour.py`, `pccheck/checks.py`, `core/functions.py`, `docs/USER-GUIDE.md`, `__init__.py`.
**Not:** `core/workshop.py` / `core/workshop_trace.py` (**0618**, runs beside you – walls, rooms, snaps, walls from a
layer); drawing walls and everything on the Workshop tab below "Plan" (0620); the Outdoor tab's content (0627 …: you
make the tab with one line "Outdoor comes with a later update"); `blender/surroundings.py`, `world.py`.
**Running beside it (10 Dec 22:3x):** 0618 and 0617 – no shared file. **The plan's line format is fixed:** your
`core/dxf_read.py` hands lines on as the prototype's `tasks/0571/proto/dxf_read.py` does (segments in metres with their
layer name) – 0618 reads exactly that; neither task changes it without writing it in its hand-over note first.
`core/locations.py`, `props.py`, `ui_topbar.py` are shared files: add only, whoever merges second merges `main`.
A wheel in the manifest is a packaging change → your finished branch's run is a full run anyway.

## Goal

Fresing > Surroundings maker… opens one window with the tabs **Outdoor · Workshop** and **Simple | More**. On the
Workshop tab the user loads the floor plan of his real workshop – a picture, a PDF page or a DXF – sets its scale with
two clicks and a typed distance, and sees it lying on the floor, ready to draw walls over (0620).

## Background

- Read study 0571's report §2 "Window", §2.1 (the whole table and the three bullets under it), §2.9–2.10, §3 and the
  prototype (`tasks/0571/proto/dxf_read.py`, `plan_trace.py`'s two-click scale, `plan_files.py`, `plan_read.py`,
  `scene.py`'s plan object, `mockup.html`).
- **Owner's picks (10 Dec 22:22):** `window=one` (one window, two tabs), `dxf=own` (our own small reader; it **counts
  and names what it leaves out** – TEXT, HATCH, SPLINE … – so a later task can decide on ezdxf from real numbers),
  `pdf=yes` (**pypdfium2**, Apache-2.0 / BSD-3 – **check both licences at their source** and add the notices; **never
  PyMuPDF**, AGPL), `photo=keep` (the picture as it came; above 5 MB offer "Make it smaller (4096 px)").
- The window is big and stays open – make it like Settings (0271) / the asset picker (0508): `ops_setup.open_window`
  with its own mark, the page in the toolbar region, the 3D view beside it; small forms (Save as…, a typed distance)
  through `form_window` (0282). Size and place kept like the other windows. The owner's rule from 0505's picks holds
  here too: **the window must fit a 1080p screen** (steps fold).
- Units: every length shown and typed goes through `core/units.py` ("40.3 m", "132 ft"); stored in metres.
- Saving (CLAUDE.md 6): the project keeps the plan's **choices** (file, page, scale, turn, place, fade, show in the
  picture) and the plan **packed** so it opens on a client's PC: a PDF page as its 150 dpi picture, a DXF as its text +
  its drawn picture, a photo as it came. New fields recorded in `tests/data/compat/fields.json`. A plan is the
  company's own drawing: the **travel check** lists it (kind "floor plan", default *leave out*) before a project copy
  or a 3D page leaves the PC.
- The study never tried **a real company DXF**. Test the reader on a few **public sample drawings** (free CAD sample
  floor plans whose licence allows a download for testing – do not commit them unless the licence allows a public
  repository; else keep the numbers only) and on drawings you generate with awkward content: layers named anything,
  blocks in blocks, mirrored inserts, units missing, polylines with bulges, text and hatches to skip, a binary DXF
  (refused in a sentence), DWG (the sentence "Save it as DXF from your CAD program (Inventor: File > Save Copy As >
  DXF)").

## Do

1. `core/dxf_read.py` (next to `core/dxf.py`): LINE, LWPOLYLINE with arcs, POLYLINE, ARC, CIRCLE, INSERT (scaled,
   turned, mirrored, nested), `$INSUNITS`; the layer list with counts; what was left out, by kind. `core/plan.py`:
   the scale and turn from two clicks + a distance, the PDF page's line art for snapping, the size offers.
2. The window: Fresing menu entry, tabs, Simple | More, the Workshop tab's first step **Plan** – Load plan… (picture /
   PDF with a page choice / DXF with its layers ticked), Set the scale (two clicks in the view + a typed distance; a
   DXF lands to scale and the clicks only confirm), Move / Turn handles, Fade, Show in the picture (off), Remove.
   A line of help in the view while clicking; Esc stops.
3. The plan in the scene: one object on the floor, 2 mm up, never lit, not in renders unless asked; fast on a big
   model (no walk over the scene – 0468).
4. The new Locations kind **"Surroundings"** (Mine / Department / Company, in a `.frsetup`) – only the kind and its
   folder now; 0625 saves workshops into it.
5. Tour stop (a made-up plan under the test mill, scaled), PC-check line `maker.plan` with a picture, function entry,
   guide section with pictures of the window at 1920 × 1080.

## Done when

- [ ] picture, PDF page and DXF load, scale (study's numbers: the photo's corners within ~0.1 m on a 40 m hall) and
      show; the awkward and public drawings' table in the report (read / left out / refused), no traceback on any
- [ ] the window fits 1080p; its choices and the packed plan survive save, reopen and a project copy; travel check line
- [ ] pypdfium2 in the Windows build and the test set-ups, notices checked at the source; the app starts and the plan
      tab works **without** the wheel (a plain sentence instead of PDF)
- [ ] tour stop, PC-check line, function entry, guide; Windows-only code reviewed by a helper that did not write it
- [ ] tests green on GitHub, merged with a version (CLAUDE.md 7), report filled in; TASKS.md: 0620 "after 0619" lifted

## Not in this task

Walls, rooms, roofs (0620 on 0618's core); saving a workshop (0625); anything outdoors.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, branch `claude/upbeat-tesla-q359a8`, 10–11 Dec 2026; released as 0.2.458.

**What changed:**
- **Fresing > Surroundings maker…** – one window (mark `fr_maker`, made like the asset picker / Settings): the page in
  the 3D view's toolbar region (380 px at UI scale 1), the floor from above beside it (top-down ortho, framed on the
  plan or the model); tabs **Outdoor · Workshop**, **Simple | More**; size and place kept (`ops_make` key "maker").
  Outdoor shows one line "Outdoor comes with a later update"; Workshop shows **1 Floor plan** and a greyed
  "2 Walls, rooms, doors – a later update" (0620).
- **Floor plan** (`blender/maker_plan.py`, `ops_maker_plan.py`, `ui_maker.py`; pure maths in `core/plan.py`, own DXF
  reader `core/dxf_read.py`): Load plan… (picture / PDF with page choice / DXF with its layers ticked – switched-off and
  frozen layers start unticked, a layer with only texts / hatches is not listed and the step names what was left out),
  Set the scale (two clicks that snap to line ends, middles and lines within 12 px, then the typed distance in a
  function window via `form_window`, units through `core/units.py`, straighten within 10°; a DXF lands to scale from
  `$INSUNITS`), Move / Turn by dragging (Ctrl = 15° steps; Esc / right-click puts it back; Ctrl+Z swallowed while
  clicking), Fade, Show in the picture (a render twin mesh, emission + transparent), Remove, Make it smaller (4096 px)
  for a photo over 5 MB. The plan is ONE image empty 2 mm up: drawn in every shading mode, never selectable, never
  lit, not in renders unless asked; nothing walks the scene (the model's bounds are read once per load).
- Packed in the project: a PDF page as a 150 dpi picture + its line art for snapping (ID property), a DXF as its own
  text (`FR plan.dxf`) + a picture drawn from it, a photo as it came. DXF lines are drawn 1/800 of the picture's long
  side wide (5 px on 4096) – 2 px vanished with the whole 40 m hall in view.
- `props.py`: `FRPlanLayer`, `FRPlan`, `FRMaker` under `scene.fresing.maker` (add only); 37 new saved fields recorded
  and marked in `tests/data/compat/fields.json`.
- Travel check: kind **floor plan**, listed always, left out by choice (unlinked, picture and text blanked in the copy,
  put back after). Locations: kind **Surroundings** (the kind and its folder only).
- **pypdfium2 5.15.2** (BSD-3 / Apache-2.0; PDFium BSD-3, the pdfium-binaries build MIT – checked at the sources,
  texts in `fresing_render/licenses/third-party/`): the Windows wheel in the manifest and `build_release.py`, the Linux
  wheel in `web_setup.sh`, `requirements-dev.txt`, `tests.yml`, `stress.yml`, CLAUDE.md. Nothing reaches the network.
  The app starts and the plan step works without it (a PDF then says so in one line; picture and DXF still load).
- Self-test line "Floor plans (PDF and DXF)"; PC-check line `maker.plan` (PDF + DXF, picture); tour set **maker** +
  stop `maker_plan`; function `scene.maker_plan`; guide section `#surroundings-maker` with two pictures (1920 x 1080
  screen); search words + two guide questions; real-app test `maker` (`tools/ui_test_maker.py`, 23 checks).

**Tested and measured** (web machine, 4 cores, no graphics card):
- `tests/test_dxf_read.py` (24), `test_plan.py` (12), `test_maker_plan.py` (6, bpy), tour (`maker` set: build, Go +
  check, 0 clashes), `test_compat_fields`, `test_functions`, `test_travel_check`, `test_locations*`, `test_places`,
  `test_panels`, `test_user_guide`, `test_ci_tools`, `test_tour_versions`: all green.
- Real app on a 1920 x 1080 virtual screen: window 1506 x 890 (fits), page 396 px, view 1106 px; open + lay-out 2.4 s;
  DXF load 0.49 s; **photo of the 40.3 m hall scaled by two clicks: corners within 0.047 m** (limit 0.1 m); Move +
  Ctrl+Z, Turn + Esc, save → DXF deleted → reopen: plan, layers, fade, Show in the picture all kept. 23/23.
- PC check `maker.plan` (real app): PDF page 0.28 s, DXF 0.62 s, render 0.8 s; tour stop 1.0 s.

**Awkward and public drawings** (own reader; numbers only – the files are not committed: their repositories are MIT
but where each drawing came from is not stated):

| Drawing | Size | Read | Left out (named in the step) | Read + draw |
| --- | --- | --- | --- | --- |
| Ceco.NET architecture plan (bjnortier/dxf test resources) | 524 kB | 8,992 lines on 10 layers, 1,741.0 m (ezdxf: 1,740.96 m) | MTEXT 12, HATCH 8, DIMENSION 6, POINT 4 | 36 + 347 ms |
| floorplan.dxf (bjnortier/dxf) | 1,090 kB | 3,633 lines on 16 layers, 41.5 m (ezdxf 41.49) | TEXT 89, DIMENSION 63, HATCH 13, MTEXT 9, LEADER 6, paper space 3 | 36 + 3 ms |
| blocks2.dxf (nested blocks, no unit) | 20 kB | 49 lines, 2 layers; "no unit given (taken as millimetres)" | MTEXT 3, ELLIPSE 1 | 1 ms |
| circlesellipsesarcs.dxf | 16 kB | 87 lines | ELLIPSE 2 | 1 ms |
| layers.dxf / lwpolylines.dxf / polylines.dxf / squareandcircle.dxf | 15–163 kB | 57 / 10 / 16 / 53 lines | – | ≤ 15 ms |
| ellipticalarcs.dxf, splineA.dxf, issue28.dxf (SPLINE only), texts.dxf | 15–259 kB | 0 lines → **refused**: "… has no lines the app can draw (only ELLIPSE 9)" | ELLIPSE / SPLINE / MTEXT | ≤ 6 ms |
| made-up awkward cases in `tests/test_dxf_read.py`: the study's R12 and R2018 plans, layers named anything, off / frozen layers, blocks in blocks (scaled, turned, layer 0), mirrored inserts, arcs seen from below, array inserts, $INSUNITS missing / metric / imperial / metres, bulges, circles, texts + hatches counted, a block inside itself, paper space, binary DXF / DWG / not a DXF, 160 damaged copies, 26,960 lines (~0.3 s) | – | read, or refused with one plain sentence each | named | – |

No traceback anywhere. ELLIPSE and SPLINE are left out (named) – a follow-up could draw them as polylines.

**Subagents / reviews:** one independent reviewer (general-purpose agent, did not write the code) read the Windows side
(the wheel, pdfium's DLL loading, paths with accents, the PDF file being held open, the self-test's temp folder):
found nothing blocking (the wheel's name and contents, its pdfium.dll loaded by full path so install folders with
spaces and accents work, PDF names with accents) and four smaller points, all fixed: PDFium held a PDF opened by
path (and pypdfium2 left a 0-page PDF open) – the app now reads the bytes itself; the self-test's temporary folder
ignores a virus scan's hold; "is there a PDF reader" is asked once; a file that cannot be read keeps the plan that was
there, and the Page setting stays within the PDF and says why in the window instead of a traceback. Its sixth note
(the full path of the loaded file is kept in the project) is an open point below.

**Runs:** 3 full runs. Run 1 was cancelled after a few minutes by the review's fixes. Run 2 was red on three points
(a list index without a plain name, the new stamps ahead of the branch's version, the left-panel test counting the
maker's page). Run 3 was green. After the claim and the merge of `main` (which had split the test tour into
`tour_sets/` and moved class registration and the window list onto the classes) the run was full, not a catch-up, and
red on two lists `main` keeps frozen (the window list of 0585c, the tour record of 0585d3) – both now name the
scale window and the maker set. Run 5 (full) decided the merge. Waiting for the claim took most of a night: other
tasks merged first.

**Open points / follow-up tasks:**
- ELLIPSE / SPLINE entities are left out (named in the step); a small follow-up could approximate them.
- DWG: refused with "save it as DXF first" (no free DWG reader).
- 0620 reads the plan's lines with `maker_plan.floor_lines(scene)` → `[(layer, x0, y0, x1, y1)]` in world metres (the
  fixed format of `core/dxf_read`; a PDF page's lines have the layer "").
- The project keeps the loaded file's full path (`source_path`, the picture's file path) – a copy for a client shows
  the folder name; the travel check could blank it (Travel check lane).
- On the owner's PC: load a real PDF and DXF of his hall, check the walls are clear at his screen size and that
  Show in the picture looks right in a GPU render.
