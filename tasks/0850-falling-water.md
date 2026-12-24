# 0850 – Falling water in the app: waterfalls and weirs (0850a – c)

**Started by:** owner, 22 Dec 2026, on the pictures of 0631e round 2: **"way 1"** = R1, drops worked out from the time.
**Before it:** 0631e (findings, two rounds). Branch `claude/water-animation-0631e-v5x12k`, `tasks/0631e/round2/`: `FINDINGS-2.md`, `r1.py`, `lib2.py`. A design to learn from; it was never app code.

| Part | Title | Starts |
| --- | --- | --- |
| **a** | The fall and the weir: shapes, drops, foam, in the scene | **now** |
| **b** | In the Water step: pick, change, tour, guide | after a |
| **c** | Study: water that reacts to what is in it (wheels, legs, piles) | after a, 0846a, 0847a |

**Not:** R2 (simulated water) · the shore's surf (0842) · the sea.

---

# 0850a – The fall and the weir

**Who:** worker · **Model:** Opus · effort High (new geometry, render time) · **Status:** running (23 Dec) · **Branch:** the session's
**Area:** new `core/falls.py` (no Blender), new `blender/maker_falls.py`, tests; `blender/maker_water.py` only its hook. No button yet, no version

**First push:** `tasks/0631e/` of the branch above, to `main` (`[skip ci]`), so its scripts and findings are kept.

1. **From the river itself:** `core/water.py` already lists where a river drops (`Fall`: place, height, width). Every such place can become a waterfall or a weir; both follow when the river, its level or the ground changes.
2. **Mend what still looked fake in way 1** (the lead's and the worker's own words):
   - it falls too evenly, like heavy rain: **thick ropes, thin places and holes**, that change slowly in place and time;
   - the foot is too quiet: it **heaves, boils and splashes off the stones**, foam breaks into rafts and drifts down the river;
   - no hard line between slope and foam at the weir.
   Way 2's pictures show what is wanted in both places.
3. **Rock and lip:** stones in the lip that split the flow, stones at the foot, dark wet rock beside and behind the water, no gap at the banks. The same number gives the same rocks; Shuffle gives others.
4. **The weir:** a concrete sill with side walls and a plain gate; it holds the level above it.
5. **From 0.3 to 10 m high and 1 to 30 m wide.** A low one is a rapid, not a tiny waterfall. Say where it stops looking right.
6. **No simulation, no bake, no file.** Played from the time by nodes: right at any frame, in the render queue, backwards. What is worked out is not saved, only the choices. Ready in 5 s (the study: 11 – 29 s).
7. **Render time**, against the same picture without falls, web machine, Cycles, 1600 px:

   | | Study, Detailed | Goal, Detailed | Goal, Simple |
   | --- | --- | --- | --- |
   | Whole fall | 3.0 x | 2 x | 1.5 x |
   | Weir | 2.5 x | 2 x | 1.5 x |
   | Foot, close | 7.3 x | 3 x | 2 x |

   Close by, the cost is many see-through layers behind each other: fewer and larger mist puffs, drops that are not see-through, only what the camera sees. A goal that cannot be met without losing the look: show both pictures and the numbers.
8. EEVEE: not black, not thin. Its speed only counts on the owner's PC.
9. An older project with a river looks as before until a fall is added.
10. A subagent tries to break it: a river that bends at the fall, two falls close together, a fall into a lake, a level dragged up until the fall is gone, undo at each step.

**Pictures for the owner's OK before queueing** (`tasks/0850/`): fall 2 m and 6 m, foot close by, weir, a rapid, way 1 of the study beside each; **a 4-second clip** of fall and weir. Then `[full run]`, report, queue with `--no-version`. `FALLS-API.md` for b.

---

## 0850a – third round: river and fall are one water (owner, 23 Dec 2026)

**"Improve the water moving between the river and the waterfall, to make it look more fitting to each other. This should happen automatically when a waterfall is created in the final app."** The fall itself, the rocks and the foot are good; the two places where river and fall meet are not. What the pictures show (lead):

1. **Above the edge** the river lies calm and mirrors the sky up to a straight line, and there the fall begins. In a real river the water feels the edge before it gets there: over a length of about three to six times its depth at the edge it runs faster, sinks, gets thinner, its ripples stretch into long lines towards the gaps between the stones; the stones draw a V in it; then it bends over the edge as a smooth dark tongue and **tears into white only on the way down, at a different height everywhere**.
2. **Below the foot** white and waves end where the fall's own piece ends. They should die out: boil, then foam in lanes that drift off with the river, get thinner and close, waves that run out, then the river's own quiet ripples, over a length that grows with height and amount of water.
3. **One water:** colour, clearness, mirror and small ripples are the same above, on the fall and below. In the weir picture the water above is light blue, below it dark green, and the strip in the wall's shadow looks like another material.
4. **One movement:** what drifts on the river speeds up towards the edge, falls, and slows down after the foot. Nothing slides at another speed on either side of a line, nothing appears or disappears at one.
5. **At the banks** the water meets ground and rock without a cut edge, with a wet band, in the river and beside the fall alike.

**By itself, no button and no setting:** it is part of `MF.add`, for waterfall, weir and rapid; it follows the river's width, bend, depth and speed and the amount of water; it is worked out again when the river, its level or the ground changes; falls that stand already get it. Two falls close together share the water between them. No river before or after (a lake above, a pool below): it still fits.

**Show it from where it is seen:** from upstream over the edge · from the side along the water · from above · from downstream · each before and after, fall 2 m and 6 m and the weir. **A clip of 6 s in which the camera goes along with the river, over the edge and on.** Measured at both seams in a test: height, slope, colour and speed have no jump. The time goals of point 7 stay; say what this round costs.

**The owner's OK on these pictures, then** `[full run]`, report, queue.

---

# 0850b – In the Water step

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0850a · **Area:** `ui_maker_water.py`, `ops_maker_water.py`, functions, places, tour, PC check, guide

1. Where a river drops, a small mark in the view and a row: **Nothing · Rapid · Waterfall · Weir**. The app proposes; it never adds one by itself.
2. First rows: kind, how much water, Simple / Detailed. The rest under More: stones, mist, gate open, Shuffle.
3. Click on a river where there is no drop: **Make a drop here**, with the height.
4. The 3D page: a still picture of the fall or left out with a line that says so.
5. Tour stop, PC-check line, guide with pictures. Every step one undo. Client view: look only.

---

# 0850c – Study: water that reacts to what is in it

**Who:** worker · **Model:** Opus · effort High · **Status:** brief later (lead) – after 0850a, 0846a, 0847a. Findings and pictures only.

The owner asked on 21 Dec whether a vehicle driving through the river does anything to the water (today: nothing), and on 22 Dec for water that moves round objects: a hull, rocks, tyres. To look into: bow wave, wake and foam round wheels and legs · drops thrown up by the wheels, with 0850a's drops · wet tyres and tracks on the bank · a warning when it is too deep · the cost, worked out at Build and only near the vehicle and camera.
