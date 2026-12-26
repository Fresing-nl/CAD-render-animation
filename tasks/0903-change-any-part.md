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

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start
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

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for a's note and 0887b's green run of the large van (start from its branch, merge a's)
**Area:** `core/vehicles/van_parts/`, `tasks/0903_page/c/`; `van_kit.py` only by additions at the end

As b: first taken apart and looking the same, then the choices. **Bumpers:** grey, half and all painted, with fog lamps, with step, for four-wheel drive with a skid plate · **headlamps:** halogen, LED, LED with light strip; fog and cornering lamps, blank covers · **grilles:** plain, two bars, chrome edges, closed for the battery van · **mirrors:** short, long arm, painted caps, camera · **handles:** grey, painted, with a security lock · **side:** rubbing strips none, narrow, wide, painted; rail cover; side steps and tubes · **wheel arch edges** · **rear:** bumper, step, step with tow bar, lamps standard and LED, plate low or high.
Roof bars, bull bar, work lamps, beacons, light bars: 0887f; test each bumper with them. Page and stop as b.

# 0903d – Presets and random over all parts

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for b, c and 0883f; starts from 0883l's branch or `main`
**Area:** new `core/vehicles/looks_sets.py`; rows in `truck_uses.py` (a new version beside the old one: a number gives the same truck as before)

1. **Presets:** one click sets every slot, the things, wheels and a fitting paint; afterwards each part can still be changed. About 14: plain fleet truck, well-kept owner-driver, show truck with lights all round, northern winter (extra lamps, moose guard), building site, quarry, forestry, heavy haulage, port, town with low bumper, municipal, rescue, old and patched, new from the factory; for vans: plain, builder, parcel, road works, four-wheel drive, craftsman's best, rental, old and patched.
2. **His own presets** are saved with 0883m's "Save as mine…": the whole vehicle, or only its parts and things to put on another.
3. **Random** starts from the use (0883l), takes the presets that go with it, then changes a few single parts: dented or odd parts seldom and only on old ones; both sides alike; a fleet has the same front with small differences.
4. **Prove it:** 10,000 random trucks and 5,000 vans pass a's checks; a table how often each part came; 60 + 48 pictures looked at one by one by one who did not build it: "would somebody buy it like this?"; the odd ones named and mended. Then the line-up for the owner.
