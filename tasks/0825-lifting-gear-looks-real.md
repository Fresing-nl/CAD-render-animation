# 0825 – All lifting gear made again: looks real, right sizes (0825a – 0825d)

**Started by:** owner, 22 Dec 2026, on 0813's pictures: "Looks good, but another task should start to make all the lifting tools look more realistic and accurate."
**Written by:** the worker chat of 0813, at the owner's request (the lead may change it)
**Order:** 0813 merged → **0825a** → **0825b** ∥ **0825c** → **0825d**. One owner per file.

## Goal

Every piece between the crane's hook and the load holds up in a close shot, and has the sizes a rigger expects for its rated load.

## Today (looked at 22 Dec: `tasks/img/0544_pictures_256_full.png`, `tasks/0813/`)

All shapes come from `core/lifting_shapes.py`; the 3D view, the gear pictures and the 3D page draw the same ones.

| Gear | What gives it away |
| --- | --- |
| Shackles | the bow has two sharp kinks and flat facets; eyes are plain discs; bolt head, nut and split pin too simple |
| Hooks of chain legs, hoists | a bent bar with a wire as latch; no forged shape. The cranes' new hooks (0807a) beside them show it |
| Links, eye bolt, swivel point | facets; the eye bolt has no collar shape or thread; the swivel is a plain disc |
| Chains | links are fine; no coupling links, no shortening hooks, no tag |
| Wire rope | a smooth bar: no strands; the pressed ferrule and thimble are too simple |
| Round and web slings straight to a lift point | the picture is a plastic ring; a sling round a part (0603) already looks right |
| Spreader beams and frames | a smooth box with eyes: no welds, end plates, stiffeners, bolts, rated-load plate or stripes; soft, smeared shading on the flat sides (`tasks/0813/6-spreader-close.jpg`) |
| Padeyes | round cheek and square foot meet with a step; no weld |
| Beam clamp, chain hoist, lever hoist | boxes and discs |

## Rules for every part

1. **Right sizes, with a source.** Main sizes per rated load (inside width, pin, bar, link length, rope end, eye, thread) from the public standards' tables or free summaries of them, **read at the source, not from memory**, one source per number in `tasks/0825/SIZES.md`. Where the library (`core/lifting_gear.py`) already gives a size, the drawing follows it. A size there that is wrong is **reported** with its effect first; it is changed only when the report shows what moves.
2. **The sums stay.** Ratings, masses, angles and forces as before; where a corrected link or shackle length moves the load, a table says old, new and why (as 0813 did).
3. **What the app counts on stays:** names and arguments of the functions in `lifting_shapes.py`, the seats (`hook_seat`, `link_seat`, `SectionBar`), pin and hole places, `fr_sling*` attributes, saved fields.
4. **0813 stays true:** nothing stands more than 1 mm in another piece; its tests pass with their limits unchanged.
5. **Invented, never a copy:** no maker's shape, name, logo or colours.
6. **Two levels, near and light** (`fr_lod`, as 0813's gear). Report triangles, time to hang and to draw, before and after, machine named. Hanging a load at most 0.1 s slower; a drag of the load as quick as today.
7. **Flat faces look flat, round ones round.** Check in renders at 0.5 m and 3 m, not only in numbers.
8. **Pictures for the owner's OK before queueing**, before beside after, in `tasks/0825/<part>/`, on a real lift at eye height and in a close shot.
9. A subagent that did not write it tries to break it on the smallest and largest size of every kind.

Every part ends the usual way: tests, PC-check line, function entry and guide where the user sees a change, `changes/<part>.md`, one green `[full run]`, report, queue for the merge train.

---

# 0825a – Shackles, hooks, links, eye bolts, padeyes

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start when 0813 is merged · **Branch:** `task/0825a-gear-hardware`
**Area:** new `core/gear_hardware.py` (the shapes; `lifting_shapes.py` hands over to it), the shared pieces b and c need, looks (forged, galvanised, painted steel), tests, `tasks/0825/SIZES.md`
**Not:** the crane's own hooks (`lifting_model/hooks.py`) – use their way of making a forged hook, do not change them · slings, ropes, chains (b) · beams and hoists (c)

1. Bow and D shackles: a smooth bow of one round bar, forged eyes, screw pin with eye, safety bolt with nut and split pin.
2. Hooks: self-locking and eye hook, forged, thinner to the tip, a real latch.
3. Master link, four-leg set, in-line swivel, eye bolt (DIN 580 shape, collar, thread), swivel lift point, padeye with cheek plates and weld.
4. Shared for b and c: weld bead, bolt and nut, rated-load plate, tag, stripes – documented in `tasks/0825/GEAR-KIT.md` with a picture.
5. The shackle on a box without lifting eyes stands 16 – 33 mm in the box today (0813's open point): put a padeye or lift point under it.

# 0825b – Slings, chains and wire ropes

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0825a · **Branch:** `task/0825b-gear-slings`
**Area:** new `core/gear_slings.py`, the leg parts of `lifting_shapes.py`, the sling looks in `blender/finishes.py`, tests
**Not:** slings round a part beyond the fault below (0603 / 0604) · company tables (0657e, which follows this one: same file)

1. Wire rope with strands, thimble, pressed ferrule. Strands by the look, not by geometry, unless measuring shows it is affordable.
2. Chain legs with coupling links, shortening hooks and the tag.
3. Round and web slings to a lift point drawn as 0603 draws them round a part: cover with seams and label, band with sewn eyes.
4. Very wide web slings (8 t) nearly straight down lie 8 – 10 mm in the link (0813's open point).

# 0825c – Spreader beams, frames, beam clamps and hoists

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for 0825a · **Branch:** `task/0825c-gear-beams`
**Area:** new `core/gear_beams.py`, `spreader`, `beam_clamp`, `hoist`, `crane_hook_block` in `lifting_shapes.py`, tests
**Not:** the user's own lifting tools (their STEP model stays as it is) · the cranes' hook blocks (0807)

1. Beam and frame as a welded steel section with end plates, stiffeners, padeyes with welds, rated-load plate, warning stripes at the ends; a believable section for the load and the span.
2. Beam clamp with jaws and spindle; chain hoist and lever hoist with housing, hand wheel or lever, load chain and chain bag.

# 0825d – What the user sees

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** waits for 0825b and c · **Branch:** `task/0825d-gear-visible`
**Area:** `core/lifting_pictures.py` (raise `SHAPES_VERSION`: every gear picture drawn again), guide pictures, tour texts, PC check
The cards and nodes of the Lifting gear window show the new shapes and stay readable at 128 px, dark and light theme.

**Done when (each part):** [ ] owner's OK on the pictures · [ ] sizes with their sources · [ ] sums as before or explained · [ ] nothing in another · [ ] times and triangles measured · [ ] independent tester · [ ] the usual end

---

## Report (each part adds its own section)
