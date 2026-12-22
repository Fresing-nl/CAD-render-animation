# 0807 – All crane models made again in more detail (0807a – 0807e)

**Started by:** lead, 22 Dec 2026 (owner: "We should upgrade all crane models, like the crane hooks and the cranes overall."; 20 Nov: "more detailed cranes")
**Order:** **0807a** (hooks and the shared detail kit) first → **0807b** ∥ **0807c** ∥ **0807d** → **0807e**. One owner per file.

## Goal

A crane from the app holds up in a close shot. Today it only works from far away.

## Today (looked at by the lead, 22 Dec)

- **The 12 cranes of 8 Lifting** (`lifting_model/`, AT / CC / KB): a bare box as boom, blocks as cab and engine house, a flat plate as carrier. The hook block is one box with a round disc and a bent bar, without latch, sheaves or bolts; one thin line as rope until the app reeves it.
- **The workshop crane** (`core/workshop_crane.py`, 0617) is the level to reach: `tasks/0617/3_hook.png`. Its own weak spot: round plates and the hook show straight facets.
- The public ship's deck crane (`demo_model/vessel.py`, `deck_crane`) and the test crane of the tour are simple too.

## Rules for every part

1. **What the app counts on stays:** class names, joints and their axes, limits, poses, hook point, rope points, names of the parts and sub-assemblies the app looks up (`HOOK SWING.ASM`, `HOOK BLOCK`, `HOIST ROPE` …), charts and masses. The charts are worked out from the centres of gravity, and those come from the solids (`common.group_cogs`): keep today's centres of gravity as fixed numbers for the 12 classes, so no chart value changes because of a ladder. `tests/test_lifting_cranes*.py` pass with their limits unchanged, except the file size limit.
2. **"Make a crane" uses the same makers** with the user's own numbers. Every detail follows from the numbers, and stays right for the smallest and the largest allowed crane.
3. **Invented, never a copy:** look at how such cranes are built in general; no maker's shape, colours, name or logo, no brochure in the repository.
4. **Real size, one solid per part,** and no part inside another in any pose (bug hunt 0209 row 17: hook block through the cab, wheels through the outrigger beams).
5. **Detail where the camera sees it:** hook, boom head, cab, outriggers, winch, slewing ring. Small bolts only where they are seen. Two levels: near, and a light one for far away and for the 3D page.
6. **Old projects keep the crane they have;** a click brings the new one ("Make again" / Replace already exist).
7. **Pictures for the owner's OK before queueing** in `tasks/0807/<part>/`: whole crane, boom head, cab, hook with a load; before beside after, in the quay background, at eye height.
8. **Size – the owner's pick, 22 Dec: "Good in close shots".** One can film the hook, the cab and the boom head from a few metres. All 12 classes together about 40 MB (12 MB today; raise the limit in `tests/test_lifting_cranes.py` to match, never above 45 MB without asking him), with the light version for far away. Report triangles, file size, and the time to place and to draw each crane, before and after, machine named.

Every part ends the usual way: tests, PC-check line, function entry and guide where something changed for the user, `changes/<part>.md`, one full run green, report, queue for the merge train.

---

# 0807a – Hooks, hook blocks and the shared detail kit

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Branch:** `task/0807a-crane-hooks`
**Area:** new `lifting_model/hooks.py`, new `lifting_model/details.py`; in `lifting_model/common.py` only `hook_block`, `hook_tree`, `sheave_part`; `core/workshop_crane.py` only `_hook`, `_block`, `_sheave`; `data/lifting/` (all 12 made again with the new hook); tests.
**Not:** `mobile.py`, `crawler.py`, `knuckle.py` beyond the call · the rope and its reeving (`lifting_rope.py`: its sheave places must still fit) · slings and shackles (0655, 0656) · `lifting.py` / `lifting_rig.py` (0735) · swinging (0803).

1. **The right hook for the load:** a single hook with latch and nut; a double hook (ramshorn) for heavy cranes; a ball with a small hook for one rope fall. Forged shape that gets thinner towards the tip, not a bent bar.
2. **The block:** cheek plates, as many sheaves as the falls need, guards, pins with keeper plates, bolts, warning stripes, a plate with the crane's own rated load.
3. **The rope's end:** wedge socket and fixed point, where the crane has one.
4. **The detail kit** for b – e: cab with glass, seat and wipers · ladder, steps, handrails · lamps, mirrors, beacon · hydraulic hoses and cylinder ends · winch with grooved drum · tyre with tread and hub · hazard stripes and signs from shapes. Each one a function of a few numbers, documented in `tasks/0807/KIT-API.md` with a picture.
5. Round things look round in a close shot; the workshop crane's hook block gets the same treatment.

**Done when:** [ ] owner's OK on the pictures · [ ] slings, shackles and the hook point still meet, in the lifting plan and in a two-crane lift · [ ] an independent subagent tried the smallest and largest "Make a crane" for each kind · [ ] `KIT-API.md` on `main` · [ ] the usual end

# 0807b – Mobile cranes (AT-40, 100, 250, 500)

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0807a · **Area:** `lifting_model/mobile.py`, `data/lifting/AT-*`
Carrier with frame, both cabs, engine house, mudguards and decks; steered axles; outriggers with cylinders and pads; boom with a rounded lower side, wear pads and a real head with sheaves; counterweight in slabs; luffing cylinder; winch. The four sizes must differ as real ones do: today AT-100 and AT-500 look alike.

# 0807c – Crawler cranes (CC-100, 300, 750, 1600)

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0807a · **Area:** `lifting_model/crawler.py`, `data/lifting/CC-*`
Lattice boom of sections with pin joints, tapered foot and head; pendant ropes or bars; A-frame and mast; winches; cab, machine house, walkways; track frames with rollers, sprockets and shoes that still run (`tracks` in the crane file); jib on 750 and 1600. Lattice bars are the most triangles: measure early.

# 0807d – Knuckle-boom cranes on a truck (KB-20, 50, 100, 200)

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0807a · **Area:** `lifting_model/knuckle.py`, `data/lifting/KB-*`
Truck with a believable cab, chassis, tanks, mudguards and a bed; crane column, folding booms with linkage and hoses, extensions, stabiliser legs, controls.

# 0807e – The ship's deck crane, the test crane, and what the user sees

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for 0807b, c and d · **Area:** `demo_model/vessel.py` (`deck_crane` only), the test crane's maker, guide pictures, tour texts, the crane pictures in the library
The deck crane with pedestal, cab, ladder and hoist from the kit. The test crane keeps its names, joints and size (0259): the lessons, the tour and many tests count on them. New pictures in the guide and in the crane list.
**Not:** new kinds of ship's cranes, A-frames and heave compensation: study 0616.

---

## Report – 0807a (each part adds its own section below)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
