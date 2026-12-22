# 0800 – Grounds that run into each other: sand between the dirt, no straight lines

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running (22 Dec) · **Branch:** `claude/optimistic-einstein-2bkqal`
**Started by:** lead, 22 Dec 2026 (owner: "terrain painting and the lines between the different materials should not be direct lines and there could be grading between them, like sand and dirt. in the dirt sits some sand")
**Area:** `core/ground_looks.py`, `blender/ground_looks.py`, `blender/ground_photo.py`; in `blender/maker_terrain.py` only what writes the drawn shares and the solid view's face colours (`fr_tw0` / `fr_tw1`, `_show_mats`, `_face_slots`). **Not** `ui_maker_outdoor.py` / `ops_maker_terrain.py` (0630b runs there, then 0629c).
**Takes over from 0633:** "edges where materials meet" and 0632's finding F1. The rest of 0633 stays there.

## Goal

Where two painted grounds meet, the border looks like real ground: ragged, with sand lying in the low places of the dirt and thinning out over a metre or two. The user paints as today and does nothing extra.

## Background

- **The technique is called height blending** (height-based texture blending). Each ground has a small height map; near a border the mix follows those heights, so the loose ground fills the gaps first and the clods and stones of the other stay out. A see-through cross-fade, as today, looks like two photos on top of each other.
- **Today, rendered:** `ground_looks.material` mixes eight finished shaders by the painted share alone. The share is stored every 0.5 m, a brush is soft only in its outer quarter, and one noise (from 0.6 m) frays the edge. Picture: `tasks/0632_prep/img/03_site_photo_grounds.jpg` (blobs with a blurred rim).
- **Today, solid view:** each 0.5 m square takes the colour of its strongest ground (`_face_slots`), so a border is a staircase of straight lines.
- **F1 (0632_prep/DESIGN.md):** eight mixed shaders exceed Cycles' limit (96 of 64 closures). ONE Principled, fed by the mixed colour, roughness and height, cures that and is what height blending needs.
- The eight kinds have no plain dirt; mud is the closest.

## Do

1. **Each look gives its colour, roughness and height** instead of a finished shader – the app's looks and the photo grounds (their height picture; none → worked out from the colour). One Principled at the end.
2. **The mix follows the heights** in the border zone. Three groups of ground behave differently: loose (sand, gravel, mud, snow) fills the low places; firm (grass, rock) sticks out; made (asphalt, concrete) keeps its own crisp edge, with loose ground drifting a little way over it.
3. **The border's shape:** frayed at three sizes (metres, decimetres, centimetres), from the world position, so it never moves in an animation and has no seam at tile borders.
4. **A wider zone, for the picture only:** scattered patches of one ground in the other for 1 – 2 m past the painted line. The stored paint does not change: plants, grip and saved projects read it.
5. **Solid view:** no staircase. Find the cheapest way that leaves the rest of the view alone; if there is none, say so with a picture.
6. **Dirt:** propose how plain dry dirt joins the grounds without breaking saved terrains. Show it in the pictures; build it only after the owner's OK.
7. **Pictures for the owner's OK before queueing** (`tasks/0800/`, before beside after, eye height and crane height, a machine in the picture): sand–mud, sand–dirt, gravel–grass, sand on asphalt, mud–rock, and two photo grounds.

## Done when

- [ ] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [ ] a point painted fully with one ground, outside the zone, keeps that ground alone; no step across a tile border; the same picture twice
- [ ] the wet band (0631b), rain and snow, the grey stand-in of the travel check and photo grounds still work, in Cycles and EEVEE
- [ ] no closure warning with eight grounds
- [ ] cost measured with `tasks/0632_prep/measure_blender.py` against today: aim at most 1.25 x; more → say so and offer a lighter level
- [ ] no shimmer in a slow fly-over (a short clip looked at frame by frame)
- [ ] tests in the existing `tests/test_ground_looks.py` / `test_ground_photo_blender.py` (**no new test file**: the job count is at its limit of 152)
- [ ] the guide's ground section and its picture; `changes/0800.md`; full run green, report, queue for the merge train

## Not in this task

A setting for how wide or rough the border is (a follow-up once 0630b and 0629c are in, if the owner misses it) · plants, road edges, horizon (0633) · moving sand (0795) · the 3D web page.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
