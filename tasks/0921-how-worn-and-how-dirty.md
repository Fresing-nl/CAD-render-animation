# 0921 – How worn and how dirty: from brand new to old, per thing, per group, for the whole scene (0921a, b)

**Started by:** owner, 26 Dec 2026, on the Close-up pictures of hoists, beams and workshop things:

> "For the different assets being made there should be different how worn and new they are. They are not always worn or dusty or rusted in real life, so that should be able to change per object and object group or entire scene, with toggling and slide bars."

(Spelling put right by the lead.)

**What there is, and why it is not enough:** `core/condition.py` (0848: New · Slightly worn · Worn out, for a whole machine; numbers on the part, read by one shared node group: the right idea) · vehicles have words of their own (Washed, Dusty, Muddy, Salted, Faded and rusty; 0883k) · a workshop's looks have New · Used · Old · **the new Close-up looks have their chips, rust and dust built in** (`gear_close_looks.py`, `close_looks.py`). Four ways, no sliders, nothing for a group or the scene.

## The rule (for every task that draws a thing, from now on)

1. **Every thing can be brand new:** at 0 no chip, no rust, no scratch, no dust, no stain; clean paint, bright zinc, black rubber. The shape stays as good as it was.
2. **Wear is numbers, never fixed in the drawing.** The shape may say *where* it wears (edges, where a chain rubs); *how much* comes from the six numbers below. No look with built-in wear.
3. **Six numbers, 0 – 1:** paint worn off · rust · faded · dirt and mud · dust · grease. What a thing cannot have it leaves out (a wooden pallet does not rust).
4. **Pictures for the owner show three:** New · Used · Worn.
5. **What is worn in shape** (teeth of a bucket worn short, a split board) is a choice of the thing itself, beside this.

## The choice

| | |
| --- | --- |
| **Ready ones** | Brand new · Nearly new · Used · Worn · Old and rusty · Dusty from the store · Muddy from the site |
| **Sliders** | the six numbers, each with its own tick (off = none of it) and 0 – 100 % |
| **Differences** | one slider: how much things of one kind differ from each other (0 = all alike) |
| **For what** | the picked thing · its group · the whole scene |

- **The nearest one wins:** a thing's own choice, else its group's, else the scene's. The panel says which one counts ("follows the scene") and has one button back.
- **A group:** what is grouped in the app already (a sub-assembly, a set of lifting gear, a rack with its goods, a row of vehicles), or a group of his own made from what is picked, with a name.
- **One tick for the scene, "Show wear and dirt":** off = everything brand new, the choices stay.
- **To begin with:** things from the app's libraries "Nearly new"; imported CAD parts new, as today.

# 0921a – The sliders, and everything that has a Condition today

**Who:** worker · **Model:** Opus · effort Medium · **Status:** built, waits for the owner's OK on the pictures · **Branch:** `claude/wonderful-ride-xpsg1d`
**Area:** `core/condition.py`, `blender/condition.py`, `ops_condition.py`, new `ui_condition.py` (a sub-panel of 3 Looks), tests, tour, PC check, guide. **Not:** the Close-up looks and vehicles (b)

1. **First, on `main` early (`[skip ci]`): `tasks/0921/WEAR-API.md`**, one page: the six numbers, the names a material reads them by, how a thing gets them, how the ten kinds of `condition.KEYS` hang on the six. Four sessions draw looks right now and wait for it (0825c, 0860c, 0860d, 0918).
2. The table above, for the cranes, the lifting gear and any machine of his own. `ROLES` stays: it says where; the sliders say how much.
3. **An older choice gives the same picture:** New, Slightly worn and Worn out are three of the ready ones, to the pixel.
4. **Close-up forms are instances of a shared mesh** (0918, `tasks/0918/CLOSE-API.md`): prove on 0918's shackle that the thing's own numbers reach it there, in Cycles and EEVEE, for two copies with different wear. This is the risk: look at it first.
5. **Dragging a slider is live:** under 50 ms a step for one thing, and for a scene of 11,500 parts the numbers are written once, not a part at a time.
6. The 3D page, the queue, a saved scene, a copy, a model update, undo.

**Measure:** render time of a hoist at Brand new, Used and Old; a scene whose things are all new costs nothing extra.
**Done when:** pictures of one hoist, one crane and one CAD machine at five steps **for the owner's OK ("WAITING FOR YOU:")** · tests, tour stop, guide, PC check · one green `[full run]`, `changes/0921a.md`, report, queued.

## Report 0921a (26 Dec 2026)

**What changed.** New panel **3 Looks > How worn, how dirty**: six sliders with ticks, seven ready ones, Differences; for what is picked, its
group (machine, sub-assembly, a group of his own, the lifting gear of a load) or the whole scene; whose choice counts, one button back, "Show
wear and dirt". Library cranes, lifting gear and boxes start nearly new, imported CAD models brand new; both follow the scene once it has a
choice. The row Condition in 3 Looks went into the panel; 8 Lifting plan keeps it for its crane and has it for a load's gear.
How it works: `tasks/0921/WEAR-API.md`, `tasks/layout/0921a.md`.

**The risk (point 4) is gone.** The thing's own numbers reach shared Close-up instances in Cycles and in EEVEE, but only as an *Instancer*
attribute (as *Object* they read 0). Tried on 0918's shackle: three things, one shared form, each its own wear. A test keeps it.

**Older choices:** New, Slightly worn (now Used) and Worn out (now Old and rusty) give the same numbers for every role (test).

**Pictures** (`tasks/0921/steps_hoist.jpg`, `steps_crane.jpg`, `steps_mill.jpg`; tool: `tools/wear_pictures.py`): a chain hoist, the KB-20 and the test
mill at Brand new · Nearly new · Used · Worn · Old and rusty.

**Measured on the 4-core web machine, processor only** (1000 px, 40 samples, seconds a picture):

| | Brand new | Nearly new | Used | Worn | Old and rusty |
| --- | --- | --- | --- | --- | --- |
| Chain hoist, close | 13.6 | 28.3 | 27.1 | 29.3 | 27.7 |
| KB-20 on the quay | 29.7 | 52.4 | 54.1 | 56.6 | 51.0 |
| Test mill | 22.2 | 36.5 | 36.5 | 37.5 | 37.3 |

- All brand new costs nothing extra: the hoist 13.2 – 14.4 s, with the wear taken out of the looks altogether 13.4 – 14.3 s.
- **Any wear costs about 1.7 – 2 times**, a little as much as a lot, and library cranes now start nearly new, so a crane shot renders slower than before
  until he picks Brand new. On his RTX 3090 not measured.
- A slider step: one part 2 – 5 ms, a crane of 333 parts 24 ms. A made-up scene of 11,500 parts: the scene's slider writes only the scene (0.3 ms) and Blender's
  own update takes 80 – 118 ms; one part in it 43 ms; **the whole 11,500-part machine as a group 0.41 s**.

**Tests:** `tests/test_wear_0921a.py` (18: nearest wins, save / open, undo, copy, model update, 3D page, shared forms, library crane, a weld), older ones kept; PC check line `looks.wear`;
tour stop "condition", guide and its pictures. No new tour stop: the tour is at its limit of 320.

**Runs:** two full runs. The first (51986077137) was red on three things of this task, all fixed: a weld made before its paint got wear stayed new
(now it wears with the part and is not made anew for it), the 3D page's test of sling colours (slings are nearly new now), and the guide's search put this panel
before a group's own Wear; one clash-tour piece also ran into its 15 minutes, as in train 0.2.689. The second is 51991403927 on 48a58e85: one runner hung while
fetching the code, before any test; only that job ran again. Model Opus, effort Medium: right. No subagents.

**Open, for 0921b / the lead**
- 0918's and 0825c's Close-up looks still have their own built-in wear; they read `condition.numbers` from now on.
- Half the cost may be saved with a light version of the wear nodes for "Nearly new" (only dust and grease); worth a small task if his PC feels it.
- Bolts from the parts library start brand new. A thing's Normal and Close-up form have the spots in other places (as much of them).

# 0921b – The same sliders for everything else

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – after 0921a, 0918, 0825c, 0860c, 0860d and 0915 on `main`
**Area:** `gear_close_looks.py`, `close_looks.py`, `maker_looks_small*.py`, `props*.py`, the vehicles' materials (`blender/vehicles.py`, `core/vehicles/paint.py`)

1. Lifting gear, workshop things, fittings, props at **every** level (Close-up, Normal, Light): the same thing is as worn near as far.
2. Vehicles and machines: today's five words become ready ones; "salted in winter" and "mud from the site" stay as extras of a vehicle. A recorded vehicle comes out as before.
3. Workshop walls and floors keep New · Used · Old, but follow the scene when he asks for it.
4. A check that goes through every library thing at Brand new and finds what is still worn there.
**Done when:** one picture of a workshop corner with a hoist, a trolley, drums and a forklift at Brand new, Used and Old, and one with a single old thing among new ones, **for the owner's OK** · then as a.

---

## Report (filled in by the chat that did the task)
