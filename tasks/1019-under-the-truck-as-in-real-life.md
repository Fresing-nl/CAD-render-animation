# 1019 – Under the truck, everything is connected and works as in real life

**Started by:** owner, 30 Dec 2026, on 0896a: "all pipes/hoses and such should be checked if they actually go to real places", on 0896b: "all parts should be checked if they actually interact as in real life". Before that, 26 Dec: all vehicles checked from an engineer's view, "cabling, mechanical transfers, hydraulics, sizes".
**Goes on from:** 0896a, 0896b (engines, gearboxes, axles, springs), 0883e (frame), 0886 (the cab's springs), 1017 (the level Full)

| Part | What | Model · effort | Starts when |
| --- | --- | --- | --- |
| **p** | An engineer's reading of what is drawn: every line and every moving part (findings only) | GPT-6.3 Astra · High | **now**, from the two finished branches |
| **a** | Lines with two ends, parts that drive each other: in the data, with a check that finds what is wrong by itself; the faults mended | Opus · High | 1019c on `main`, p's file there |
| **c** | The four truck branches (1017a, 0896a, 0896b, 0903b) made one that builds, with one motor choice and shafts to every driven axle | GPT-6.3 Astra · High | **now** |
| **b** | The same for vans, cars, buses, machines, trailers, trains, cranes | later (lead) | a |

**1017d** (on and under the frame, level Full) starts after **a**: it draws its pipes and cables with a's lines.

---

# 1019p – The reading (findings only)

**Who:** second AI · no test run, no code changed, no branch · **File:** `tasks/1019/REF-connections.md`, to `main` with `[skip ci]` early and again as it grows
**Read:** `claude/clever-cerf-oazsuk` (0896a, `tasks/0896/DRIVE-API.md`), `claude/modest-gauss-jo8um1` (0896b), on `main` `core/vehicles/chassis/`, `truck_rig.py`, `cab_springs` and what the frame carries. Work in a detached copy.

1. **Every line, one row:** pipe, hose, cable, belt, shaft, rod. From where to where in the drawing (measured: distance of each end to the nearest part it should enter), from where to where in reality, right / ends in the air / ends in the wrong part / goes through something / missing. For all engines, gearboxes, electric drives, axle sets and springs, on at least three trucks (4 x 2 tractor, 8 x 4 site, electric).
2. **What is missing altogether** that somebody who knows trucks sees at once: coolant both ways, charge air both ways, fuel there and back, exhaust through its treatment, urea, compressed air from compressor through dryer to tanks to valves to brakes, steering pump and box, starter and alternator cables, the high-voltage way in the electric one. In order of how much it is seen.
3. **What moves with what:** engine – gearbox – shaft – axle – wheel with ratios and directions; both wheels of an axle; through drive; retarder and power take-off; steered axles with their rods and angles; each kind of spring from empty to loaded, with dampers, bellows, rods and shaft joints (do they stay in their eyes? does a shaft get longer than its slide allows?); brakes; the cab's tilt with its lines. For each: what the drawing does, what is right, with the number.
4. **Sizes against sheets:** the twenty that are the furthest off.
5. **A table for the build:** fault · file and line · how bad at arm's length, at 5 m, in a game · how much work.

Say for every fact where it comes from: opened, from a search, worked out, guess. Links only.

---

# 1019a – In the data, checked, mended

**Added 30 Dec, evening:** `tasks/1023/FOUND-first.md`, "Truck with loader crane", holds 12 confirmed faults on `main` (six brake hoses, two lamp cables and a steering hose end in the air; the crane's oil tank stands in its slewing cylinder): mended here. The checker `tools/build_check.py` (1023a) runs in the test.

**Who:** worker · **Status:** waits for 1019c on `main`; `tasks/1007/j/REVIEW-2nd.md`, "Before each starts", 1019a, belongs to this brief
**Area:** `core/vehicles/drivelines/`, `core/vehicles/chassis/`, `truck_rig.py`, new `core/vehicles/lines.py`, tests, `tasks/1019/LINES-API.md`. **Not:** the cab's inside and behind its panels (1017b, c)

1. **A port** is a named place on a part, with a kind (coolant, air, fuel, 24 V, high voltage …), a direction and a size. **A line** has two ports, a kind, a thickness, a smallest bend. Its way is found along the frame in clips, round what hangs there.
2. **The check, a test over all trucks that can be put together** (10,000 by chance): no line with one end; both ends the same kind; it enters its port (≤ 2 mm) along the port's direction; it goes through nothing; it bends no sharper than it may; what a part must have is there (an engine without a way for its coolant is refused, with a sentence).
3. **What drives what** as a chain with ratios: one turn of the engine turns the wheels as the gear says, both sides, forwards and backwards. Tested against sums, in the app's own rig.
4. **Over the whole travel** of springs, steering and cab tilt: hoses are long enough and do not pull off, shafts stay in their slides, dampers and bellows between their real lengths, nothing touches.
5. **p's table mended from the top** until what is seen at arm's length is right; the rest listed.
6. The levels keep their limits (0885); no slower than 1.1 x.

**An independent tester** hangs, swaps and removes parts and looks for a line that ends in the air.
**Page for his OK** (`tasks/OWNER-PAGES.md`): from below, from the side with the cab tilted, three trucks, **each kind of line in its own colour with its two ends named**; a short clip of the drive turning and the axle travelling. Then "WAITING FOR YOU:".

# 1019c – The trucks' four branches made one

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1019c-trucks-in-one`, from 1017a's branch `claude/ecstatic-maxwell-bhkjic` · then merge, in this order: `claude/clever-cerf-oazsuk` (0896a), `claude/modest-gauss-jo8um1` (0896b), `claude/nice-darwin-wvpwht` (0903b). **The owner has said OK to all three; their old chats do not go on:** this branch lands them, the lead queues it with `--also 0896a,0896b,0903b`
**Area:** what the merges touch; else `truck_drive.py`, `truck_space.py`, `truck_rig.py`, `cab_kit.py`, `drivelines/`, `chassis/`, their tests. Not: new shapes, cooling, lines (1019a), inside and behind (1017)
**GitHub is short of test machines (30 Dec: 1,000 pieces waiting).** Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
**The reading is your map:** `tasks/1007/j/REVIEW-2nd.md`: "Detached merge record" says for every clash what to keep; every number to repeat stands there.
1. **It builds:** the three stops (engine's key that cannot be hashed; the room that is asked of `site` and `long_round`; the engine-room values of the three cabs that were replaced). 60 trucks by chance at all levels, nothing thrown.
2. **One motor choice:** "electric axle" and "motor on the axle" are one thing, chosen once, weighed once, at the right place; the four combinations of the reading give the same as the user chose or are refused with a sentence.
3. **Every driven axle has its shaft, and it moves with the axle:** 4x4, 6x6, 8x6, 8x8, 10x8, through drive, both fronts; the shaft's end stays in the flange (at most 2 mm) from empty to full bump, loaded, crossed and steered. The test first says which shafts there must be, then compares.
4. **The differential stays out of the sump** through the whole travel of the 6x6, or the frame or travel says so.
5. **The limits of all levels** (0885, 1017): the rails take 0896a's lower number, Close-up under 300,000 for `long_round` and `site`, tested for every cab.
6. Full shows the whole engine and its cooling below the cab by itself, without changing the saved choice; the tank and hoses that come through the floor go to 1019a, as a row with numbers.
7. What a saved project with a truck of today shows after it: unchanged at Normal unless a new choice is made (stored prints).
**An independent agent** builds and breaks 1,000 by chance. Pictures: three trucks from below and beside, before beside after, `tasks/1019_page/c/`. `changes/1019c.md` in plain words for all four. One `[full run]`, report, "READY FOR THE LEAD: 1019c".

---

## Reports

### 1019c design

The builder owns the integration, implementation, saved Normal prints, travel and budget tests, comparisons and report. The independent tester owns only a scratch harness outside the repository. Use the public vehicle choices, layout, pieces and rig, try to break 1,000 seeded builds and report seeds, coverage and failures to the builder. No changes to the task list or pushes by the tester.
