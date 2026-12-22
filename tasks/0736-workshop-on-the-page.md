# 0736 – The workshop and its doors on the 3D page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (22 Dec, merge train) · **Branch:** claude/bold-einstein-65hnmh
**Started by:** lead, 22 Dec 2026 (study 0678, B2; the owner's choice 2 ★, 14 Dec)
**Area:** `blender/maker_workshop.py`, `blender/maker_doors.py` (their `WEB_PARTS`), `blender/web3d_drawn.py`, `web/fr_page.js` only if the curtain needs it, their tests
**Not:** new hall shapes and looks (0820a, b run in `core/workshop*.py` and `maker_looks*.py`) · the lifting parts of the page (0813) · each look at its own size (0737) · grounds, people, props (0738)

## Goal

A customer opens the page and sees the machine in its hall, and "Open the doors" opens them.

## Background

- Study 0678 (13 Dec): 38 of 38 workshop objects were missing on the page; hinged and sliding doors and their slider worked; **the roller curtain stayed as at the frame shown**, as Geometry Nodes draw it. The export's stop on a door's look (its F1) has a row of its own: check first that an export with a door runs on `main`.
- **The hook is there (0735):** a module says `WEB_PARTS = web_objects` (`fn(scene)` → its mesh objects) and `WEB_LEFT = web_left_out` (→ words for what cannot go along). `web3d.objects` drops hidden ones. No list to edit.
- Workshop objects carry `fr_ws_part`; the lamps are one point cloud that instances a light (no mesh). Curtain and sectional panels follow their joint through "FR door roll" / "FR door panels" (`maker_doors.py`).

## Do

1. **The hall:** walls, roof, roof steel, floor, columns, mezzanine, stairs, markings, frames and still leaves as still parts with their looks. Runway cranes (0623) with their joints, if they are not on the page already.
2. **Lamps:** their housings as still shapes; say in words that the hall's lamps do not light the page, unless a cheap way shows.
3. **Curtain and panels** move with the slider and in the Film: sectional panels as rigid parts per panel, the curtain as rigid slats or a shape per moment. Take the smaller page and give both numbers.
4. **Seeing in:** from outside, the page must not open inside a closed box. The camera of the page starts where the app's view stands; the app's hidden walls and roof stay hidden on the page.
5. **Size:** page KB, triangles and export time before and after, for the example workshop with the test mill and for a hall of 60 x 30 m. If the hall adds more than 2 MB, share one mesh between equal pieces first.
6. Buildings on terrain (0630b) come along the same way, or are named in `WEB_LEFT`.

## Done when

- [x] every piece within 1 mm of Blender at 0 / 25 / 50 / 100 % of the doors' slider, as 0735 measured it
- [x] pictures of the page beside the app: outside, inside, doors half open
- [x] a page without a workshop is byte for byte as before (apart from its stamps)
- [x] tests for what is new; `changes/0736.md`; tour stop, PC-check line, function entry and guide section where the owner sees something new
- [x] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**Done.** A machine in a workshop made with the Surroundings maker stands in that hall on the web page, and "Open the
doors" opens every door there. All measured on the 4-core web machine, no graphics card; nothing was tried on the owner's PC.

**What goes along:** walls, roof, roof steel, floor, markings, columns, windows, lamps, mezzanine, stairs, frames, still
leaves (`maker_workshop.WEB_PARTS`), the hall's overhead crane, and buildings and yards on a terrain. Named under Export… as
left out: the light of the lamps (Live only) and the terrain itself (0738).

**Doors, curtain, panels:** the page bends the curtain and the panels itself, with the app's own formula
(`core/web3d_doors.py`, twin `web/fr_doors.js`). Both ways compared, unpacked bytes in the example workshop:

| | bent by the page (taken) | rigid pieces with keys (calculated) |
| --- | --- | --- |
| roller curtain o1 | 10.2 KB | 46.5 KB (69 slats) |
| roller curtain o14 | 9.2 KB | 44.4 KB (63 slats) |
| sectional door | 2.0 KB | 5.6 KB (8 pieces) |

**Places:** every door part within 1 mm of Blender at 0 / 25 / 50 / 100 % (Python twin; the curtain and the panels also
in a real browser); the example workshop: 0.04 mm at most.

**Found on the way, fixed:** an overhead crane's hoist rope kept its length on the page (up to 4.8 m off): it is drawn by a
shape key, which the sliders did not carry. It now follows, crane and rope within 0.5 mm.

**Start view:** the page opens where the app's 3D view stands (no view: the scene's camera; neither: from outside, all in
view). Hidden walls and roof stay hidden.

**Lamps:** with baked light the hall's lamps are in the light (`lamp_lights`); with Live only the page says they are not.

**Size** (Live only, looks 512 px, one after another; "before" = only the doors were on the page):

| | page | .glb | triangles | parts | export |
| --- | --- | --- | --- | --- | --- |
| test mill alone, before = after (byte for byte) | 1,710 KB | 462 KB | 11,285 | 44 | 5 s |
| example workshop + mill, before | 3,230 KB | 1,688 KB | 12,381 | 54 | 61 s |
| … after | 3,122 KB | 1,762 KB | 15,775 | 98 | 72 s |
| hall 60 x 30 m + mill, before | 3,221 KB | 1,659 KB | 11,817 | 47 | 65 s |
| … after | 2,708 KB | 1,413 KB | 15,535 | 64 | 53 s |

The pages got smaller because a workshop part no longer brings the looks it does not use. The hall adds less than 2 MB, so
no meshes are shared. Export time is nearly all the baking of the looks. With soft light baked at Draft: 3,379 KB, 109 s.

**Pictures:** `tasks/0736/app-page-live-page-baked.png` (top the app, middle the page with live light, bottom the page with soft light
baked at Draft; outside, inside, door half open). Made with `tasks/0736/measure.py`, `compare.py`, `shots.py`.

**Tests:** `tests/test_web3d_workshop.py` (19), tour stop `doors_page`, PC-check line `web3d.workshop`, function
`web.workshop`, guide section "The workshop and its doors on the page". No independent tester ran (Round 2: the second AI reviews
after the merge). Two full runs on
GitHub: the first red on two jobs – a test of mine that compared the page with the raw script file (fixed), and the lessons
test "side panel closed" (`lessoni`), a time-out 0624 and 0745 also saw; it passed here with this code –, the second green
(170 jobs, 14 min).

**Open:**
- Walls and floor look plainer on the page than in the app: panel joints and dirt larger than 0.2 m are lost (0737).
- The estimate for a light bake is too low inside a hall: in a small trial the bake took 1.7 to 2 times the estimate; the
  example workshop at Normal quality was stopped after 9 min with two exports side by side, against "about 2 min" said.
  Draft took 36 s. The panel should count a hall as slower.
- 0738: the terrain itself.
- `test_web3d_film_blender.py::test_the_page_shows_blenders_camera` fails on a web machine (1.0° off at frame 13; the limit
  is 0.05°), the same on `main` without this task. GitHub skips it, as it has no browser there. Worth a look: the Film.

**Model:** Opus · Medium was right.
