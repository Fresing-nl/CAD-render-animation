# 0870 – Cables into the ground (0870a – d)

**Started by:** lead, 23 Dec 2026 · **In the app by 2 January 2027.** The rules of 0868 hold.

A machine drives over land. Cables lie on the ground before it, come up over the machine, each over its own quadrant, and go down together through one guide into the trench behind it. **The cable lies still in the world and the machine moves along under it.** At sea the app does the opposite: the vessel stands still and the seabed moves. That does not fit a beach with a real drive.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | The laid cable, no Blender | Opus · High | **now** |
| **b** | In the app: from the ground, into the ground | Opus · High | a, 0835d (`paths.py`) |
| **c** | A cable lifted from a rack onto a quadrant, no Blender | Opus · High | **now** |
| **d** | In the app: lift, lay in, let go | Opus · High | b, c |

---

# 0870a – The laid cable (no Blender)

**Who:** worker · **Model:** Opus · effort High · **Status:** done (24 Dec) · **Branch:** `claude/gifted-lovelace-v8uvd6`
**Area:** new `core/land_lay.py`, `tests/test_land_lay.py`, `tasks/0870/LAY-API.md`

1. **Input:** the ground before the machine, the machine's place per picture, the path over the machine as `core/paths.py` gives it, the guide's mouth and the depth per picture. **Output:** the whole cable per picture, points and metres along it.
2. **Before the machine** it lies on the ground, on terrain and in bends; it is picked up at a set distance, with a natural curve from ground to first contact.
3. **Behind it** it lies on the slot's bottom where the guide put it down, at the depth of that moment, and never moves again.
4. **A mark on the cable stands still in the world** where it lies, within 5 mm over 200 m. When the depth or the path changes length, the difference is drawn in from the side the user chooses (★ the end before the machine) and said in metres.
5. The machine may begin with the cable already in place, stop, go on, go back 5 m, and end with the cable's end laid.
6. **Bend radius** at every place and moment, with the smallest and where. Wheels turn by the cable that runs over them.
7. **Several at once:** 1 – 8 cables of different thickness in one guide, in a set order (beside or over each other), never through each other, also in the trench.

**An independent tester:** depth 0 to 8 m within 12 m of way, a bend with five cables, a guide narrower than the cables, a machine that drives backwards over its own cable.
**Done when:** the checks are tests · 5 cables, 1,500 pictures under 15 s (web machine) · LAY-API for b.

### Report (0870a)

**What there is.** `core/land_lay.py`: `lay(machine's places, cables, guide, ground, depth)` works out the whole film at once:
the cable on the ground, up over the wheels, down the guide, on the slot's bottom. For 0870b: `tasks/0870/LAY-API.md`; drawings
of the numbers: `tasks/0870/lay_sheet.png`. Nothing to see in the app yet, no version. It looks right, it is no calculation of
forces.

**Measured** (4-core web machine; invented machine; tests in `tests/test_land_lay.py`, 46, and `tests/test_land_lay_break.py`, 33):

| Asked | Measured |
| --- | --- |
| a mark lies still, 5 mm over 200 m | under 0.001 mm, before and behind the machine (depth 2 m, nothing drawn in) |
| 5 cables, 1,500 pictures, under 15 s | 2.5 s to work out, 4.8 s with every picture's cable put together |
| depth 0 to 8 m within 12 m of way, five cables | in one piece, none through another; 10.9 m drawn in, said; at the slot's sharp corner it lies 0.24 m above the bottom and bends to 1.0 m in the guide (2.0 m allowed), said |
| five cables in a bend | none through another. 20 m bend: over 2 m; 10 – 14 m bend: the outer ones 1.8 m (2.0 m allowed); 6 m bend: the guide is dragged sideways and they bend to 0.34 m just behind it. All said |
| wheels turn by the cable | within 5 cm on wavy ground (the test's limit) |
| stop, 5 m back, on again | same place, one line |

**Independent tester** (one subagent, did not write it): six real faults, all fixed, its tests kept: a closed round trip took
the wrong stretch of cable (up to 128 m drawn in); a swing of 1 mrad while the machine stood bent the laid cable; a 5 m bend
flipped the cable under its wheel for three pictures; back further than was laid drew cable that does not exist; back round a
bend made a kink; wheels slipped up to 0.58 m on uneven ground. 21 kinds of wrong input gave a program error, now a sentence.
Looking further with its measures I also changed: the ground line after "back and on another way" had a kink; a swing on the
spot laid cable sideways.

**Left open** (in LAY-API too):
- Back and on along a way that parts by tens of metres: there is one line on the ground, so the cable is picked up from far
  aside. It is said; give that cable a line of its own.
- The cable's end can bend tighter than allowed while it is dragged up over the machine (0.5 m instead of 2 m); said.
- `lay` looks at about ten pictures for cables that go through each other, `gaps(1)` at all of them.
- On a steep way down the cable's arc dips a little below the slot's bottom ahead of the guide's mouth: for 0870b's guide step
  with live ground, 0869a / b.

**Runs:** one lane run and one full run on GitHub, both green (the full one: 172 jobs, 39 min, most of it waiting for machines). **Model:** Opus · High: right (new geometry).

---

# 0870b – In the app: from the ground, into the ground

**Who:** worker · **Model:** Opus · effort High · **Status:** open – after 0870a and 0835d (then 0851e waits for this one: same file) · **Branch:** the session's
**Area:** new `blender/paths_ground.py`, `ops_paths_ground.py`; small hooks in `paths.py`, `ui_paths.py`; `props.py` (adds)

1. Two new cable ends beside "Into the sea": **From the ground** and **Into the ground**. Choices: which drive or joint moves the machine, how far ahead the cable lies, the guide part, depth from the tool or typed.
2. **Copy to the next quadrant:** the second to eighth cable from the first one: click its quadrant, give its thickness. One guide holds them all, order and gaps in a small list.
3. With live ground on, the cable lies in the slot and the soil closes over it; with the ground cut open (0869b) it is seen there. **The way may run from the dry beach into the sea** (owner, 23 Dec): the cable goes on under the water line without a kink, a gap or a jump in its look.
4. Power cable and data cable looks with their real thickness. Bend check, clash check and the film check know the new ends.
5. Save, copy, model update, queue, 3D page: tried; what cannot be done says so.

**Done when:** an invented machine lays five cables of three thicknesses over a bend with a change of depth · set up with clicks in the real app in under 10 minutes, written down as steps · tour set, guide · a clip in the report.

---

# 0870c – A cable lifted from a rack onto a quadrant (no Blender)

**Who:** worker · **Model:** Opus · effort High · **Status:** running (23 Dec) · **Branch:** `claude/friendly-volta-gzj5hz`
**Area:** new `core/cable_lift.py`, `tests/test_cable_lift.py`, `tasks/0870/LIFT-API.md`

A cable lies over a storage rack. A crane takes it at one or more points, carries it over, and lays it in the groove of a quadrant.

1. **Input:** the cable's start shape and length, its fixed or lying ends, supports (rack, rollers, groove, deck, ground), the lifting points and their way per picture. **Output:** the cable per picture.
2. The length stays the same within 0.1 %. It hangs between supports and lifting points with the stiffness of a thick cable, not of a thread: no kink at a hook, nothing under the smallest bend radius without saying so.
3. It leaves a support when it is lifted and lies down on the next one when it gets there, with no jump from one picture to the next (at most 1.5 × what the hook moves).
4. It never goes through a support, the deck or another cable.
5. At the end it lies as `core/paths.py` draws it over that quadrant, so that 0870b goes on from there without a visible change.
6. The same film from the same input, also from the middle.

It looks right; it is no calculation of forces. **An independent tester:** a very short lift, two hooks at different heights, a lifting point near the end, a rack higher than the quadrant, a stop half way.
**Done when:** the checks are tests · 300 pictures under 10 s · LIFT-API, pictures from the numbers.

---

# 0870d – In the app: lift, lay in, let go

**Who:** worker · **Model:** Opus · effort High · **Status:** open – after 0870b and 0870c · **Branch:** the session's
**Area:** new `blender/cable_lift.py`, `ops_cable_lift.py`, a step in `blender/steps/`; `props.py` (adds)

1. Animation step **"Lift a cable over"**: click the cable, the rack, the hook (a crane from the library or one the user set up, 0203), the quadrant. The app proposes the way: hook down, take it, up, over, lay in, let go, hook away. Times and heights can be changed.
2. Up to eight cables one after another with one click more each; a cable that was laid in stays in.
3. The hook hangs plumb, slings or a cable grip are shown between hook and cable (the Lifting library).
4. After the last one, 0870b's cable takes over in the same picture.

**Done when:** three cables from an invented rack to three quadrants with a deck crane, 0 clashes that are not named · tour stop, guide steps, a clip for the owner's OK (**"WAITING FOR YOU:"**).
