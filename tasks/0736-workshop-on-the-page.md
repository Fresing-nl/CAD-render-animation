# 0736 – The workshop and its doors on the 3D page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running · **Branch:** claude/bold-einstein-65hnmh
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

- [ ] every piece within 1 mm of Blender at 0 / 25 / 50 / 100 % of the doors' slider, as 0735 measured it
- [ ] pictures of the page beside the app: outside, inside, doors half open
- [ ] a page without a workshop is byte for byte as before (apart from its stamps)
- [ ] tests for what is new; `changes/0736.md`; tour stop, PC-check line, function entry and guide section where the owner sees something new
- [ ] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._
