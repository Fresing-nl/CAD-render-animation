# 0844 – The sea, the wake and sailing vessels on the 3D page (0407, 0844a, b)

**Started by:** owner, 22 Dec 2026 (0597 picks: group G, **"able to toggle off"**) and 29 Nov (0396 pick S7)
**Private vessel:** no.

| Part | Title | Starts |
| --- | --- | --- |
| **0407** | The page draws the app's sea | **now** |
| **0844a** | The wake on the page, with its switches | after 0407, 0838b |
| **0844b** | Sailing vessels and floating things on the page | after 0844a, 0839b, 0840b |

## Off means off (the owner's note; for every part)

| Where | What |
| --- | --- |
| **At Export…** | ticks "Wake" and "Sailing vessels", shown only when the project has them. Off: nothing of it is in the file |
| **On the page** | a button "Wake" beside the Sea button. Off: the page works no harder than one without a wake, and the visitor's choice stays while the page is open |
| **Sailing vessels off** | the ship stands at the place of the page's opening view, on the waves, as on today's page |

A page without a sea stays byte for byte as it is. Test all of it in a real browser: file size, frame time on and off, no script error.

---

# 0407 – The page draws the app's sea

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `core/web3d_env.py`, `blender/web3d_env.py`, `web/fr_math.js`, `web/fr_page.js` (the sea), the page's format number + 1, tests, guide
**Read:** 0396's report, part E and pick S7 · `tasks/0401-sea-one-description.md`, hand-over S7

1. **Today** the page draws 16 waves of the old sea in deep water. Now all 64 of the drawn `Spec`, each with its own period, the sharp crests, the type's colours and white caps, with the height equal to the app's within 1 cm at 1,000 points and moments; `fr_math.js` and Python are twins: one test for both.
2. The ship moves as in the app since 0403.
3. **The detail loop** (about 2 MB, 0404's tiles): loaded only on bigger screens, after the page is usable; a phone keeps the plain ripples. A tick at Export… to leave it out.
4. Fewer waves drawn when the machine is slow, chosen by itself; the ship's motion never changes with it.
5. Under water, cut-away, seabed, weather and the Film button keep working.
6. Pages for phone (390 px) and PC (1280 px): pictures beside the app's; frame time before and after in the browser test, named as a software drawing, not a phone.
7. A project with an old Custom sea exports as before.

# 0844a – The wake on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0407, 0838b · **Branch:** the session's
**Area:** new `core/web3d_wake.py`, `blender/web3d_wake.py`, `web/fr_wake.js` (goes only into a page that needs it), `fr_page.js` (the hook, the button), Export…'s ticks

`tasks/0597/wake/NOTES.md` section 8 and `tasks/0838/WAKE-API.md`: the map as one picture of 512 points, 32-bit, the formulas in the page; a straight course needs no picture. White, turquoise, calm lane, waves along the curve, the narrow V. Not the rooster tail's shape and spray. At most 0.5 MB more. The switches above. Plays in the Film.

# 0844b – Sailing vessels and floating things on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0844a, 0839b, 0840b · **Branch:** the session's
**Area:** `blender/web3d.py` (the motion), `fr_page.js`, Export…'s tick

The keys of 0839 and 0840 go along, thinned. The view can stay where it is or go with the ship: a small choice on the page. Slices, the measuring tool and clicking a part work on a ship that sails. The switches above.
