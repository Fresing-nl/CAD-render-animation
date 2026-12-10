# 0619 – Surroundings W1b: the maker window (Outdoor · Workshop tabs) and your floor plan under the floor

**Who:** worker · **Status:** open – can start · **Branch:** the web session's branch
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
