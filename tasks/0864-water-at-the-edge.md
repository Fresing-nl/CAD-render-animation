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

**Who:** worker · **Model:** Opus · effort High · **Status:** open – after 0841 and 0842b (one task at a time in `blender/surroundings.py`) · **Branch:** the session's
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
