# 0862 – Water that moves round things (0862a – g)

**From:** study 0796 (`tasks/0796-study-water-round-moving-things.md`: sections 2 – 8, faults left for the build). Prototype: branch `claude/intelligent-allen-plxbz0`, `tasks/0796/proto/`. **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** rocks, piles and wheels in rivers and ponds first, live, with foam and spray; hulls right after · worked out on any graphics card inside Blender, on the processor when a card cannot (coarser cells) · real 3D water later, for close-ups, after the owner's test on his card · only a part that is ticked moves the water; a part that stands in water says so in grey · white only where water breaks, gone after about two seconds, a slider Foam.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0862/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

This is for water round rocks, wheels, piles, hooks and hulls in rivers and harbours. A ship on the open sea is 0838 / 0839; falling water is 0850.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (W-A) | The solver, no Blender | Opus · High | **now** |
| **b** (W-B) | The tick "Moves the water", in the app | Opus · High | a |
| **c** (W-C) | The look: foam, ripples, spray | Opus · Medium | b |
| **d** (W-D) | Wheels and tracks, wet tyres | Opus · Medium | b, 0847c |
| **e** (W-E) | Hulls in rivers and harbours, lakes and sea | Opus · High | b, 0839b |
| **f** (W-F) | Hook, pipe, cable; dripping | Opus · Medium | b, 0850a |
| **g** (W-G) | Real 3D water near the part | Opus · High | 0861d, the owner's test |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0862a – The solver, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/moving_water.py` (processor) and its twin for the graphics card in a file of its own, tests, `tasks/0862/WATER-API.md`

From `flowpatch.py` and `flow_gpu.py` of the prototype:
1. A patch of shallow water round the part that lies exactly in the app's river (0.0 mm at its edge); an empty patch stays the river.
2. **The report's list "Left for the build":** here an open hull without a deck, a river edited later, and kept pictures that are never thrown away (a limit on memory), each with a test that failed. The others (undo, names, hidden parts, modifiers, a move without a key) go to b.
3. **Exactly how much of a cell is covered** by a body, so nothing jumps as it moves; hulls open or closed; a thing thinner than two cells makes a ring, never a 35 cm wave (the study's cable).
4. Reads the ground at every picture (a rut fills by itself: 0861), carries the cloud, gives back foam and spray points.
5. The same film from the same input; states kept, a jump gives what playing gives. Steady for tools that race, stop, leave and come back.
6. Known behaviour as tests: rise at a pile, dam break, wave angle, closed box. Say what does not fit (swirls leave too slowly).
7. Processor: at most 25 ms a picture at 10 cm cells on the web machine. The card's twin gives the same water; not tried on a real card is said.

**An independent tester** tries to blow it up: dry bed, a wall of water, a body as wide as the river, a step of 1 s.
