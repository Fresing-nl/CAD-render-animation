# 0903 – Change any part: bumpers, lamps, grilles, mirrors … on trucks and vans (0903a – d)

**Started by:** owner, 25 Dec 2026, his answer to the pages of 0883b (two truck cabs) and 0887b (large van)
**Order:** **a** now · **b** after a's note and 0883b's green run · **c** after a's note and 0887b's green run · **d** after b, c and 0883f
**Beside it:** 0883f (things hung on a truck), 0887f (things on and in a van), 0883m (the page), 0883l (random), 0885 (levels)

## What the owner said

> 0883b: "I like the two. I want more configurability and accessories, like different bumper types, bull bars, headlights, lights around the truck, able to change many kinds of parts. And fully select, or from presets, and randomly generate realistic configuration types."
> 0887b: "I like the overall design." And the same wish, word for word.

(Spelling put right by the lead. What he wants mended on the two: "His answer" in 0883 and 0887.)

| Wish | Part |
| --- | --- |
| Another bumper, headlamp, grille, mirror … on the same cab or van | a (how), b (trucks), c (vans) |
| Bull bars, light bars, beacons, lights all round, things on roof and sides | 0883f trucks, 0887f vans |
| Choose everything myself | 0883m's page, from the fields of a – c by itself |
| From presets | d |
| Random, but realistic | d, on 0883l's uses |

## Rules

1. All rules of 0883 and 0887 hold: like the real ones in build and proportion, our own badge, name, grille pattern and lamp signature; depth by 0885; every page shows **every option of every choice** as a picture, named as in the app.
2. **A part that can be changed is a piece of its own,** shared by all vehicles that have it. Never one mesh per combination: five slots with four choices each would be 1,024 cabs of 5 – 18 s.
3. **Nobody has to choose.** Each cab and van has its standard parts; a new one looks as on the page he liked.
4. What does not go together is refused with a sentence, as everywhere in the frame.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **a** | The way: slots on a cab or van | Opus · High | **now** | – |
| **b** | The parts for the two truck cabs | Opus · High | a's note on `main`, 0883b's green run | pictures |
| **c** | The parts for the large van | Opus · High | a's note on `main`, 0887b's green run of the large van | pictures |
| **d** | Presets and random over all parts | Opus · Medium | b, c, 0883f built | line-up |

---

# 0903a – The way: slots on a cab or van

**Who:** worker · **Model:** Opus · effort High · **Status:** done, `[full run]` green (25 Dec 2026); queues when 0883e and 0887a are on `main`
**Starts from:** `main`, then merge `claude/nice-davinci-nob6wi` (0883e, holds 0883a) and `claude/quirky-euler-9v0vp1` (0887a); queues when both are on `main`
**Area:** new `core/vehicles/slots.py` (classes, rules), new folders `cab_parts/`, `van_parts/`; small hooks at the end of `truck_frame.py`, `van_frame.py`, `modular.py`; tests; `tasks/0903/PARTS-API.md`
**Beside it:** 0885a changes the levels and triangle limits in `modular.py` and `truck_frame.py` (`LEVELS`, `BUDGET`, `pick`). Leave those lines alone; merge its pushes.
**Not:** nice shapes. Plain ones of the right size prove it.

**First, within the first third: `PARTS-API.md` on `main` (`[skip ci]`).** b, c, 0883c, d, 0887c, d, i and later cars and buses wait for it.

1. **A slot** = a named place on a cab or van type, with its outline, its zero and what stands behind it. The type says which slots it has and which part is standard. As a start:

   | Slot | Trucks | Vans |
   | --- | --- | --- |
   | bumper (lower front) | yes | yes |
   | headlamps, left and right as one choice | yes | yes |
   | upper grille, lower grille | yes | one |
   | fog and extra lamps in the bumper | yes | yes |
   | mirrors, or cameras instead | yes | yes |
   | sun visor | yes | – |
   | steps and their lights | yes | side step |
   | wheel arch edges | yes | yes |
   | corner and roof deflectors | yes | – |
   | side: strips, side marker lamps, sliding-door rail cover | markers | yes |
   | rear: bumper or step, rear lamps, plate holder, door handles | rear lamps: `chassis/` has them | yes |
   | bonnet or front hatch | yes | – |

2. **A part** = one file, found by its line `MODULE =`: which slot, which types it fits (by tag and size, never by a type's name where that can be avoided), its choices, weight in tonnes where it matters, `gives` and `needs`, lamps (0836a), levels, how often it is seen, on which age.
3. **Openings fit.** The outline of a headlamp's opening belongs to the bumper or hatch it sits in. Say in the note how a bumper with another opening brings its own lamps, and what is refused.
4. **Standard = what stands there now:** a truck or van saved before has no word for a slot and comes back the same, to the triangle. Paint, dirt, lamps, picking and "one thing" stay as they are.
5. **Moves with it:** what sits on the tilting cab tilts, what sits on the frame stays (0883b's `fixed=True`). Doors open with their handle and mirror.
6. **Mount points can move:** another bumper gives another place for the plate, the bull bar and the lamps under it (0883f asks for the mount, not for a number).
7. The page needs nothing new: the fields come with group, label and picture name like all others.

**Measure:** 50 trucks with one cab and different parts: time, memory and shapes made, beside 50 alike.
**Independent tester (yes, saved projects are touched):** 5,000 random sets of parts over trucks and vans: none crashes, none has two things in one place, each refusal is a sentence, older texts come back unchanged.
**Done when:** note, tests, one green `[full run]`, report, queued. Nothing for the owner to click yet: no tour stop, no PC-check line.


### Report 0903a (25 – 26 Dec 2026)

**Made.** A cab or van has **slots**: named places with an outline, a zero and what stands behind them. A **part** is one file with a line `MODULE =`, found by itself. Two cabs (long distance round nose, building site) and two vans (large, small city) have their slots; 18 kinds of place are named in `core/vehicles/slots.py`. The parts there now are **plain ones of the right size, never met at random**: they prove the way, 0903b and c bring the real ones. The note is `tasks/0903/PARTS-API.md` (its examples run in a test), what is where `tasks/layout/0903a.md`.

- **Openings belong to the bumper or hatch.** A bumper with other openings brings its own lamps; lamps made for another opening are refused in a sentence; headlamps and rear lamps can never be missing.
- **Standard = nothing written.** Compared with the code before: 600 trucks + 600 vans, text, key, size, weight and pieces 0 different, 63 shapes to the triangle 0 different.
- **Parts tilt with the cab, open with the door, stay on the frame.** Mounts move: the bull bar goes to the steel bumper's own plate.
- **Never one shape per combination:** a changed vehicle is the type without its slots + a slice per slot that stayed + the parts, each shared.
- Two checks for whoever writes a type or a part: `slots.check_type`, `slots.check_part`.

**Measured** (4-core web machine, 50 in one scene, shapes kept on disk):

| | working out + placing | cab and part shapes | meshes | memory |
| --- | --- | --- | --- | --- |
| Building-site truck, 50 alike | 8.1 + 1.1 s | 1 | 4.2 MB | +169 MB |
| the same cab, 49 different sets | 6.5 + 4.8 s | 26 | 7.6 MB | +253 MB |
| Large van, 50 alike | 11.0 + 0.6 s | 1 | 3.7 MB | +293 MB |
| 50 different sets | 10.3 + 3.0 s | 27 | 6.6 MB | +296 MB |

**The independent tester** (a subagent, Opus, had not written the code) made `tests/test_slots_random.py`: 5,000 random sets, no crash, every refusal a sentence, 720 older texts unchanged. He found, and this is mended:
1. **Serious: with other headlamps the road stayed dark at night.** The one light a pair shares stood inside the nose. Now it is worked out from the vehicle as put together. Night pictures, mean brightness: large van with plain lamps 0.0003 → 0.035 (standard 0.034); site truck with the round-lamp bumper 0.008 → 0.035 (standard 0.042).
2. A part that takes the headlamps' place and brings none is refused.
3. A cab part and a van part of one name would have shared one shape: the key names the kind now.
4. A side marker lamp under the wheel arch edge, a step and a tow bar in one place, a bare chassis that got shorter with another bumper, "lamps does not go". 5,000 sets once more after that: green.

**Subagents:** that one. **Model:** Opus · High was right (geometry that has to fit, saved projects touched).
**Runs:** three full runs on GitHub (two more were cancelled by a newer push while building). 51838421871 red: the note's camera example had not followed a change. 51847853572: no test failed, one piece ran into GitHub's 15 minutes, twice. The cause was not here but on `main`: `tests/test_parts_kinds.py` (parts library) takes 356 s and 44.5 was recorded. **Every full run could stop on it**; the real times are in `tools/ci_times.json` now. 51859229493 (commit 85fe837): **green**, 176 pieces, after one piece that hung while fetching the code was run again.

**Taken along from merging 0883e and 0887a** (their own merge meets the same): `van_fit/plain.py` needs its own `lights`; `truck_rig.suspension` must skip axles that do not ask for `"lead"`; `looks.py` `KEYS` conflicts, both sides' rows stay.

**Open, for the next ones**
- 0885a (finer detail levels) was tried together with this one: its thinning broke the cut of a type into slices, mended here; the slots' tests pass on both. Whichever merges second needs nothing by hand.
- 0903b, c: give a part a new `version` when its shape changes, else the shape kept on disk is shown. A random vehicle does not draw a part's own choices yet (0903d).
- Older, not from here: changing the kind of a vehicle text with `change_said(truck, kind="van")` stops with an error (nothing in the app does that).

# 0903b – The parts for the two truck cabs

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start (26 Dec; start from 0883b's branch, merge a's: row in `TASKS.md`)
**Area:** `core/vehicles/cab_parts/`, `tasks/0903_page/b/`; `cab_kit.py` only by additions at the end; from `cabs/long_round.py` and `cabs/site.py` only what is taken out into parts
**Where it runs:** where pictures can be looked at (as 0883b)

First take today's front of both cabs apart into a's slots, looking the same as before (picture beside picture). Then the choices, each after real ones (links in `tasks/0903/REF-parts.md`), with the way of `CAB-WAY.md`:

- **Bumpers:** long distance – smooth, with deep lip and spoiler, high for rough roads, painted, half painted, plastic grey · building site – steel in three pieces, short with free wheels, with tow beam, with plough plate, with step.
- **Headlamps:** halogen, xenon, LED with light strip, LED matrix; clear, smoked surround, guard. **Fog and extra lamps:** round, square, LED row, cornering lamp, blank cover.
- **Grilles:** at least four upper and three lower per cab, body colour, black, chrome edges; closed for the electric one; winter cover.
- **Mirrors:** two-piece, one-piece, long arm for wide loads, chrome or body-coloured caps, cameras · **visor:** none, flat, deep, tinted, body colour, with lamps · **steps:** plastic, aluminium, chequer plate, lit · **wheel arch edges:** narrow, wide, painted · **deflectors:** none, short, long, adjustable roof one.
- **Hatch:** two forms per cab.

Bull bars and everything hung on come from 0883f; test each bumper with them.
**Then "WAITING FOR YOU:"** page: every option of every slot as a small picture on its cab; twelve whole fronts that go together, by day and at dusk with their lamps on; the grey picture; tick, remark, Copy bar.

# 0903c – The parts for the large van

**Who:** worker · **Model:** Opus · effort High · **Status:** built, waits for his look (26 Dec 2026)
**Area:** `core/vehicles/van_parts/`, `tasks/0903_page/c/`; `van_kit.py` only by additions at the end

As b: first taken apart and looking the same, then the choices. **Bumpers:** grey, half and all painted, with fog lamps, with step, for four-wheel drive with a skid plate · **headlamps:** halogen, LED, LED with light strip; fog and cornering lamps, blank covers · **grilles:** plain, two bars, chrome edges, closed for the battery van · **mirrors:** short, long arm, painted caps, camera · **handles:** grey, painted, with a security lock · **side:** rubbing strips none, narrow, wide, painted; rail cover; side steps and tubes · **wheel arch edges** · **rear:** bumper, step, step with tow bar, lamps standard and LED, plate low or high.
Roof bars, bull bar, work lamps, beacons, light bars: 0887f; test each bumper with them. Page and stop as b.

### Report 0903c (26 Dec 2026)

**Made.** The large van has **13 places with 38 parts** to choose from, besides what it has by itself: 4 bumpers, 3 headlamps, 4 grilles, 3 fog lamps (one blank), 3 mirrors, 3 door handles, 3 side steps, 3 rubbing strips, 3 wheel arch edges, 2 rail covers, 4 rear bumpers, 2 rear lamps, 1 plate up on the door. Fog lamps, mirrors, handles (two of the three) and steps go on the small city van too. The plain parts of 0903a are off the van's shelf; they stand in the tests.

- **Taken apart, the same as before:** core + pieces = the whole van to the triangle (`tests/test_slots.py`); before and after side by side on the page. Who chooses nothing gets the van he said yes to.
- **Page:** https://claude.ai/artifact/BQfr5kNhBeNhMooukWS65h (private to him; the same in `tasks/0903_page/c/index.html`) – every choice under the name it has in the app, headlamps, rear lamps and fog lamps lit, twelve fronts by day and at dusk, each bumper with one of 0887f's bars, the grey picture; checked at 390 px.
- **Each part is a piece of its own,** measured against its place: it covers its opening, stays in its room, brings the lamps the place needs. Tried on 5.99, 6.84 and 7.39 m, crew, chassis and four-wheel drive.
- **With 0887f's things** (its branch merged in a scratch copy): its six things for the front stand on all five bumpers without a clash; its step and lift are refused on the two rear bumpers that have a step, its tow bar on the one with a ball, each with a sentence. The step with the tow bar brings the ball: a trailer hangs on it.
- **Mended on the way:** a part could not ask for the van's rear end (it stopped the van); thinning a painted part never ended (`van_kit.fewer`; the parts have one that ends); the rubbing strips stood 3 cm off the longest van's rear.
- **Real ones:** links in `tasks/0903/REF-parts.md`. Not found with a page that shows the build, so drawn from what is common: a fully closed grille, camera mirrors on a van, LED rear lamps, rubbing strips, the plate up on the door.
- What is where: `tasks/layout/0903c.md`; two new words for a slot (`corner`, `must`) in `PARTS-API.md`.

**Left open.** The cornering light burns together with the fog lamp: the app has no switch of its own for it. The rear door's handle stays black whatever is chosen. The van's doors do not open yet, so mirrors and handles stand on the cab (0887i or whoever opens them). The parts do not show in the app before 0836g; presets and random are 0903d. `cab_parts/_plain.py` still holds the vans' plain parts, used by nothing: 0903b takes the file out.

**Tests and runs.** `tests/test_van_parts.py` (18, new), `tests/test_slots.py` and `test_slots_random.py` with every part of the van. One `[full run]` green: run 51879599736 on f5a7166c5 (185 jobs, 54 min: GitHub was full); one before it was replaced in its first minutes, still in the precheck, by a small addition to the page. No lane runs: the parts were tried locally.

**To queue** when 0883a, 0883e, 0887a, 0887b and 0903a are on `main`, and he has said yes to the page: `python3 tools/merge_train.py --queue --task 0903c`.

**Model:** Opus · High: right for the drawing of the parts; the page and the texts would have done with Medium.

# 0903d – Presets and random over all parts

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for b, c and 0883f; starts from 0883l's branch or `main`
**Area:** new `core/vehicles/looks_sets.py`; rows in `truck_uses.py` (a new version beside the old one: a number gives the same truck as before)

1. **Presets:** one click sets every slot, the things, wheels and a fitting paint; afterwards each part can still be changed. About 14: plain fleet truck, well-kept owner-driver, show truck with lights all round, northern winter (extra lamps, moose guard), building site, quarry, forestry, heavy haulage, port, town with low bumper, municipal, rescue, old and patched, new from the factory; for vans: plain, builder, parcel, road works, four-wheel drive, craftsman's best, rental, old and patched.
2. **His own presets** are saved with 0883m's "Save as mine…": the whole vehicle, or only its parts and things to put on another.
3. **Random** starts from the use (0883l), takes the presets that go with it, then changes a few single parts: dented or odd parts seldom and only on old ones; both sides alike; a fleet has the same front with small differences.
4. **Prove it:** 10,000 random trucks and 5,000 vans pass a's checks; a table how often each part came; 60 + 48 pictures looked at one by one by one who did not build it: "would somebody buy it like this?"; the odd ones named and mended. Then the line-up for the owner.
