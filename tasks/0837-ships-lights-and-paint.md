# 0837 – Ships and boats: lights that work, paint, more kinds (0837a – c)

**Started by:** owner, 22 Dec 2026 ("the same for ships, have their light work for the standard ships / boats. And different colours and paint schemes and configurations")
**Private vessel:** no. The app's own ships only: the vessel deck, the vessel at the quay (`core/ship_hull.py`) and the demo's bare ship (`demo_model/vessel.py`). No cable-lay equipment on any of them (CLAUDE.md, section 6).

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Lights on the app's own ships | after 0836a and 0815 |
| **b** | Paint schemes and set-ups of the work vessel | **now** (0815 merged, 0.2.641); beside a (other files) |
| **c** | More ships and boats, drawn from real ones | after b; the kinds' numbers come from 0839c |

One green `[full run]` each, `changes/<part>.md`, pictures for the owner's OK before queueing, report, queued.

# 0837a – Lights on the ships

**Who:** worker · **Model:** Opus · effort Medium · **Area:** new `core/ship_lights.py`, `blender/surroundings.py` (the calls), the demo ship's stage, one row in Weather & time > Night lights, tour, PC check, guide

1. **Navigation lights by the rules** (COLREG 21 – 27, 30; read at the source): the state is chosen or Auto from Vessel at work: under way · at anchor · at the quay · **working and unable to give way** (red – white – red one above the other, as a ship laying cable shows). Heights and spacing from Annex I, by the ship's length.
2. **Deck:** floodlights on the house, masts and crane, the work deck lit, walkway lamps, helideck perimeter if there is one, search light, lit windows (some dark, by a seed), the glow on the water.
3. Auto from dusk, as the floodlights today; each group on its own switch.
4. Lights ride with the ship's motion; reflections on the sea at night in Cycles and EEVEE.
5. Render time of the night quay and the open sea before and after.

# 0837b – Paint and set-ups of the work vessel

**Who:** worker · **Model:** Opus · effort Medium · **Area:** `core/ship_hull.py`, `blender/outdoor_looks.py`, the panel row, tests, guide

1. **Paint:** hull, boot-top, underwater, house, deck, cranes and gear each a colour; eight ready schemes as seen offshore (red, blue, green, orange, black or white hulls with a white or cream house), and the company scheme from the brand kit with logo and an invented name. Draught marks, wear and rust from 0815 stay on any colour.
2. **Set-ups:** house forward or aft, helideck, deck crane, bulwark or rail, cargo rail, lifeboats, funnel shapes, length 40 – 160 m.
3. Choose, **Random**, change later: the same page and words as 0836g if it is there.
4. Today's ship is the start value; older projects are unchanged.

# 0837c – More ships and boats, drawn from real ones

**Who:** workers, one per set · **Model:** Opus · effort High · the lead splits it once b is merged

The way of 0826 (`tasks/0826/FROM-PICTURES.md`): real ships of a class as reference (general arrangement drawings, photos, class sizes), ours a mix that nobody can name. Likely first, for the owner's work: crew transfer vessel, harbour tug, platform supply vessel, multicat, flat barge, jack-up, small work boat and RIB, coaster, pilot boat, car carrier in the distance. Each with 0837a's lights, 0837b's paint and its floating data for 0597.
