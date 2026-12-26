# 0874 – A machine that drives from the beach into the sea

**Who:** worker · **Model:** Opus · effort High · **Status:** done (26 Dec) – 0868a is in; **starts from the finished branches**: what `main` does not have yet of 0861b (`claude/peaceful-ptolemy-3kq2eg`), 0862b (`claude/jolly-ride-zmcm7u`) and 0873a (`claude/blissful-galileo-iauq7y`), merge into yours first; queue only when all three are on `main` (lead, 24 Dec). The owner said OK to the clips of 0861b and 0862b. Their sessions merge `main` into the three branches right now: read and design first, `git fetch` them again before you merge them, and once more before your `[full run]` · **ready by 2 January** · **Branch:** the session's
**Started by:** lead, 23 Dec 2026 (owner: the deck stays above the water, the rest goes from land through the water)
**Area:** new `core/wading.py`, `blender/wading.py`, `ops_wading.py`; small hooks in `moving_water.py`, `soil.py` (named in the report), `props.py` (adds), `fields.json`; tests, tour, PC check, guide. **Not:** `blender/surroundings.py` beyond one line, hulls and harbours (0862e), the surf (0842b)

Neutral and invented, as all of 0868 – 0874. Each piece exists or is being built: the drive over ground, tilting track sets, live soil, water round parts, the sea. Nobody has yet put them on one spot. This task does.

1. **The drive goes on under water.** Track sets follow the ground below the water line as above it. No step where the terrain dips under the sea.
2. **The sea moves round legs and tracks.** 0862a's water lies in rivers and ponds; here it lies in the app's sea with its waves, without a seam at its edge. If that cannot be had in this task: foam rings, wash and ripples round what stands in the water, and it is said so plainly in the report.
3. **Digging under water:** the live ground works on through the water line; the slot fills with water where it lies below the sea; a cloud round the tool that drifts and thins (**the cloud is 0861c's work, beside you: call it as `tasks/0861/LOOK-API.md` says; not there in time = leave it out and say so**). Dry sand above, wet sand below, without a line.
4. **Wet and dry on the machine:** wet up to where the water and the waves came, drying slowly after it comes out; sand on the tracks when asked.
5. **How deep can it go** (tried at 2, 6 and 10 m of water)**:** one plain line on the drive: deepest water on this way, the room left between deck and water, and the place where a wave of the chosen sea first touches the deck. It looks at shapes; **it is no stability or strength calculation**, and says so.
6. The camera above water, at the water line and below it; the sea's cut-away shows tracks, tool and slot under water.
7. Build, jump, queue, a saved scene and a second PC give the same film.

**An independent tester** tries: standing half in, turning in the surf zone, driving out again, a very rough sea, a depth that changes while it digs.
**Done when:** an invented machine drives in a film of 20 s from the dry beach into the water and digs there · times on the web machine · **a clip for the owner's OK ("WAITING FOR YOU:")**, then `[full run]`, report, queued.

## Design (24 Dec 2026)

Merged first: 0861b, 0862b, 0873a and 0842b (the surf). No new solver and no second sea.

- **The sea is one more water of 0862b's engine** (the same tick "Moves the water", film, queue, undo). `core/wading.py`:
  `body_of` + `Waters` = the sea among the terrain's waters; `Waves` = the drawn sea asked at points (surf or open sea);
  `SeaPatch(moving_water.Patch)` = the water held to **moving** waves; what comes out is the difference to the sea without the
  machine, 0 at the border. Only where the terrain lies under the sea (a ship on the open sea is 0862e).
- **Drawn without a seam: there is no second surface.** The sea's own mesh gets one more modifier behind its waves, "Moves"
  (`blender/wading.py`): inside the windows its faces are halved until they are as fine as the water worked out, and the
  difference that water made (0 at the window's border) is added; foam comes into the sea's own material by one node. The
  numbers lie on a small object that is never drawn. So the surf (0842b), the cut-away and the look from under water (0841) stay
  what they are.
- **Digging:** 0861b's ground is the bed of that patch (`moving_water.BEDS`): a trench under the still level fills by itself.
- **Wet and dry:** three numbers and a direction per part and picture (`wet_path`), keyed at Build on the parts, read by one
  node group "FR wet" before the look's BSDF. Derived: gone with Stop.
- **How deep:** `how_deep` + one line in 4 Motion > Drive along a path.
- Settings `scene.fresing.wading` in `blender/wading.py` (`SCENE_PROPS`).
- Files: `core/wading.py`, `blender/wading.py`, `wading_look.py`, `ops_wading.py`; hooks in `moving_water.py`, `soil.py`,
  `materials.build_nodes`, `ui_drive.py`.

## Report (26 Dec 2026 – done; the owner said OK to the clip)

**What there is now.** An invented machine (`test_wading.step`: a high deck on four track sets, a tool that digs) drives in a 20 s film
from the dry beach into the sea and digs a trench under water.

1. **Drive:** the track sets follow the ground below the water line as above it; no step.
2. **Sea round legs and tracks:** the sea's own surface moves (no second surface, so no seam): the difference is 0 at the border of
   the part worked out. Small waves, foam, the surf (0842b) stays. Tick: the same **Moves the water**.
3. **Digging:** Live ground goes on through the water line, the sea stands in the trench. **The cloud round the tool is left out**: it is
   0861c's work and was not there.
4. **Wet and dry, sand on the tracks:** written at Build, gone with Stop.
5. **How deep:** one line in 4 Motion > Drive along a path > In the sea, with "no stability or strength calculation". Tests at 2, 6 and 10 m.
6. **Cut the sea open here**; cameras above, at and below the water line are in the clip.
7. **Same film:** a jump = playing, bit for bit; the saved film opened twice gives the same water, trench and wet parts. The render queue
   itself was not run with this film (it prepares the same way, `queue.py`).

**Hooks in others' files:** `moving_water.py` (the sea as one more water, a track as one body, clean-up), `ops_moving_water.py`, `soil.py`,
`materials.py`, `ui_drive.py`, `reimport.py`, `render.py` / `queue.py` / `instructions.py` (order: surf before moving water), `surroundings.py`
(no standing foam ring round what drives through the sea: three lines, more than the one line the brief allows).

**Independent tester** (one subagent, on the session's model) found eleven faults; ten are fixed, with tests for the main ones: film dependent on the picture it
was first looked at, no surf with a machine that starts in the water, wet / sand ticks without effect on a built film, a typed sea level
above the beach, a hollow the sea does not reach, a sea changed after Build (now said), slow sliders (8.5 s → 0.2 s), the place of the first
wave 4.5 m late, things left after Stop, small ones. Left: waves over an open sea bed without the surf's maps get spiky in very shallow
water – only in the core, the app always has the maps there.

**Times (web machine, 4 cores, no graphics card), the 20 s film:** set-up 27 s · Build 7.5 – 11 s · ground and water for the whole film 62 – 97 s ·
a picture 640 × 360, 8 samples: 7 – 20 s. Clash check of the tour film (6 s): 0 rows, most of its ~75 s goes into the sea being
redrawn at every moment (true for every film at sea; a task for the clash lane).

**Not tried:** a real graphics card, Windows by hand, other ocean types than the North Sea with a machine in them, a copy of the machine by Copy
(a deck picked by hand falls back to the automatic one).
**Open:** the track sets drive over the ground as it was before digging. **Runs:** GitHub ran every push in full mode by itself (the merged
branches touch shared files); runs
51698817852 and 51704930568 all green before the clip's OK; then `main` (0.2.688) merged and the one `[full run]` (51972389602) green – after one job was run
again: `test_render_server.py::test_both_cards_share_the_film_and_the_faster_does_more` (0878a), red once on GitHub, 3 of 3 green here, nothing to do
with this task.

**Model and effort:** Opus · High, right for this task (the sea on a moving background, the same film whatever picture comes first).
**For the lead:** 0862e should ask `wading.ground` / `names`; the clash check redraws the whole sea at every moment it reads (0.19 s each).
