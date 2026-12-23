# 0861 – Sand and soil that move (0861a – f)

**From:** study 0795 (`tasks/0795-study-sand-and-soil.md`, `tasks/0795/HELPER-API.md`). Prototype: branch `claude/festive-galileo-n1bzhb`, `tasks/0795/proto/`. **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** the live level first, for every PC; single grains after the numbers of the owner's card · click the part, tick "Moves the ground", the sand is made by itself · the sand engine comes by itself at the first "Single grains" · a changed movement is worked out again at once · the cloud under water by itself, with a slider for the sight · a trench under water stays open, with a slider "falls in again".

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0861/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

**Looks right, is no calculation** of trench depth, forces or stability: say so in the guide. With 0862 (water): `tasks/0796-study-water-round-moving-things.md` section 8 says who writes what.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (A) | The live ground, no Blender | Opus · High | **now** |
| **b** (B) | In the app | Opus · High | a |
| **c** (C) | The look: five kinds, crumbs, dust, wet, cloud | Opus · Medium | b |
| **d** (D) | Helper program and single grains | Opus · High | b, the owner's test |
| **e** (E) | Final level, bucket that lifts soil | Opus · High | d |
| **f** (F) | The quick drawing trick for milling and coolant | Opus · High | b |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0861a – The live ground, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** `claude/zealous-newton-a6dn3l`
**Area:** new `core/soil.py`, `tests/test_soil.py`, `tasks/0861/SOIL-API.md`

From `soil.py` of the prototype, with its limits taken away:
1. A height ground that a moving part cuts, pushes, heaps up; slopes slide to their natural angle; loose crumbs come off. Five kinds: dry sand, wet sand, gravel, clay, mud. Hard ground below that is not cut.
2. **Tools of several metres** no longer pile up too high (the study's fault); left and right of a trench are equal (5.6 cm apart today); a diagonal trench is as quick as a straight one.
3. **No end to the trench:** tiles come as the tool goes; 1 km at a tool's width costs memory only where it went. Squares fit the tool's size.
4. "Takes soil away" (dredge, suction) and "falls in again" (0 – 100 %, over time).
5. The amount of soil stays the same to 0.1 %, except what is taken away.
6. **The same film from the same input,** also when it is played from the middle: states are kept, a jump gives what playing gives.
7. At most 25 ms a picture for the trencher on the web machine (the prototype: 30 – 58).

**An independent tester:** a column that collapses, a heap's slope, a tool that stands still, turns on the spot, goes twice through its own trench, leaves the ground, moves 5 m in one picture.
**Done when:** the study's checks are tests · the owner gets a short sheet of pictures from the numbers · the note for b.
