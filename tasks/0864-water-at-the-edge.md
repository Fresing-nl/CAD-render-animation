# 0864 – The water at the edge (0864a – c)

**From:** study 0646 (`tasks/0646-study-water-at-the-edge.md`, `tasks/0646/FINDINGS.md`; prototype `proto.py`, `proto_rows.py`). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** a wet band on structures that moves with the waves · a lace of foam round parts that go down through the water, none under a machine on the water · mirrored waves in front of real walls · a shore with run-up and wet sand (that is 0842b, c) · the light net on the bottom made from the sea's own waves · see-through where it is shallow · under water: one owner with 0841.

**The study's light net had lines too strong and too even:** pictures for the owner's OK before queueing, at 100 %.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (W1) | The wet band and the lace of foam | Opus · High | 0838b (same file `blender/surroundings.py`) |
| **b** (W2) | Mirrored waves at walls | Opus · High | a |
| **c** (W3) | Clear shallow water and the light net | Opus · High | b, 0841 |

One after the other, and one at a time in `blender/surroundings.py` with 0838b – d, 0839d, 0841, 0842b. The lead writes the parts out when they can start.

---

# 0864a – The wet band and the lace of foam (brief 24 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** running (25 Dec) · **Branch:** the session's
**Area:** new `core/water_edge.py`, `blender/water_edge.py`; one hook in `surroundings.py`, one in `materials.build_nodes` beside `condition.py`'s; `props.py` (adds), tests, tour, PC check, guide. **Not:** the shore (0842b, c), rivers and moving water (0862), what floats (0840b has its own ring and band: agree on one look, keep its files)

Study 0646, W1: `proto.py`, `proto_rows.py`, FINDINGS rows 5 and 8. Prices there: wet band 1.12 × the render time of a quay at Beaufort 5, foam 1.02 ×.

1. **Wet band** on everything that stands in the sea: quay walls, piles, hulls, a machine's legs. It follows the drawn waves at each spot: a shining film where the water just was, darker below, a lighter band up to the highest crest of the last minute, runs and drips under edges. It dries, and does not blink with each wave.
2. In front of a wall that throws waves back it reaches higher, never above the wall's top.
3. **A lace of foam** round what goes down through the surface, thicker on the side the waves come from, torn, drifting off with the current. **None** round a machine that merely floats on or stands above the water, no ring round thin fixed piles (0578's rule).
4. It works on any material the user chose and changes nothing on the dry part; the marine growth looks (0116) keep their own band.
5. Vessel motion, a sailing ship, tide: the band moves with the part and the water, not with the world.
6. Off, or a project from before: pictures as they were.

**An independent tester:** a part that dips in and out, a tilted pile, a hull in heavy sea, a queued render on a second start, 300 parts at the water line.
**Done when:** quay wall, pile and hull in calm, Beaufort 5 and 8, before and after, plus a clip of 6 s **for the owner's OK ("WAITING FOR YOU:")** · render times against the prices above · then `[full run]`, report, queued.


## Report 0864a (29 Dec – `[full run]` green, **waiting for the owner's OK on the look**, then the queue)

**Built:** `core/water_edge.py`, `blender/water_edge.py`, `blender/water_edge_example.py`; the tick **Wet edges and foam** in
Background & surroundings (on when a sea is picked; a project from before keeps its picture); guide, tour set `sea_edge`, PC-check
line `scene.water_edge`. A part that a step lowers into the sea comes up dripping (keys at Build). Notes: `tasks/layout/0864a.md`.

**Pictures:** `tasks/0864a/quay-wall.jpg`, `pile.jpg`, `hull.jpg` (Beaufort 2, 5, 8, before and after), the clip in the private
`Fresing-nl/fresing-render-clips`, `0864a/clip.mp4`; made by `tasks/0864a/shots.py`.

**Render time** (4-core web machine, processor, 480 x 270, 24 samples, Beaufort 5, best of 6, band and foam together):

| View | off | on | |
| --- | --- | --- | --- |
| Quay slope | 6.5 s | 8.5 s | 1.30 x |
| Ship at the quay | 6.8 s | 9.1 s | 1.33 x |
| Quay wall, close | 8.0 s | 10.3 s | 1.29 x |
| Pile | 8.5 s | 9.9 s | 1.16 x |
| Hull | 8.8 s | 10.1 s | 1.15 x |

The study's price was 1.12 x 1.02 = 1.14: the pile and the hull are there, a wall that fills the picture is not. The foam costs
almost nothing (1.00 – 1.04); the cost is the band's sums at every spot where it can lie – a third of the waves saved only a few %.

**Independent tester** (a subagent that did not write it) found 7 faults, all repaired, each with a test: the foam gone after
hide / show; foam lines halfway between two things; foam over a plate under water; Show / Hide steps; the wrong end wet on a
part that turns; the drips gone after the tick off / on in a built film; no edges after a studio scene. Held: tick off = `main`
pixel for pixel (SEA, DECK, QUAY); the same film after a second start; 300 legs: 0.8 s to make, 83 -> 97 ms a frame.

**Round 2 (28 Dec, `tasks/answers/2026-12-28.md`):**
1. *The smooth white patch* was the sea's own white cap (`main` draws it so, also in 0920's clip): near the camera a soft ramp
   with blotches of 2 m. With the tick on a cap is now torn foam with holes, crisp at its edge, up to 80 m from the camera; from
   there to 250 m it goes over into the look of before. Without the tick: as `main`. 0920 gets it when this is on `main` and its
   sea has the tick. A fine sea made at Quality Medium / High keeps its own pattern.
2. *The clip* is 13 s (325 pictures), the same camera. The foam only hugged the hull: now patches let go, go out about 3 m and
   break up, each stretch at its own moment.
Also: a saved scene and a template keep the tick only once it was chosen (`main` had begun to keep every `water_…` setting by
itself). Render time, ship at the quay, Beaufort 5: 8.7 -> 11.6 s, 1.33 x as before round 2 (best of 2; the
other views of the table were not measured again).
**The first full run was red for two things of this task**, both repaired: two tests of the shore did not know the edge's foam
(and one node of it made the water's look be built anew at the tick), and one test group ran over 15 minutes: the foam's search
for the nearest hull went over all 73,729 points of the sea at every frame. A sailing workboat, 4-core web machine: 177 ms a
frame -> 79 ms (without the foam 71), with the same values where foam can lie; it now looks only within 15 m of the hulls.

**Runs:** two full runs. The first was red for the two things above; the second (52416492360, `d3ac139b`) is green: at its first
try 16 Windows jobs gave up after 15 minutes because the build job waited 16 for a free runner; only those were started again.
**Model:** Opus · High, right for this task.

**Left open:** posing with a slider shows wet and foam only at the next change of the surroundings or Build; surf near a drawn
coast and the fine sea's small waves are not in the band's height; at most 40 moving parts have foam; a part without a material
stays dry; with Moving off the water's own ripples and the lace still move (the ripples on `main` too).
