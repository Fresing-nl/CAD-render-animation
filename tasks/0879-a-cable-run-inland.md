# 0879 – A cable run from the sea, over the beach, inland (0879a, b)

**From:** the owner, 23 Dec 2026: "Also think of inland beach cable run being laid by this beach trencher. It steers by changing track speeds. Small steering radius."
**Group:** tracked machine (0868 – 0874); the rules of 0868 hold: neutral, invented models, **ready by 2 January 2027**.

One machine lays the cables along one line: in the water, over the beach, through a gap in the dunes and on inland, to the place where the land cable begins. It may start at either end. It steers only by its tracks: slower on one side, or against each other.

**What is there already:** `drive_car.Tracked` steers by track speeds, also on the spot; 0868a gives every track its own way; 0870a lays the cable through bends. **What nobody has looked at: turning while the digging tool is in the ground.** The tool is a long blade in a narrow slot behind the machine. The machine can turn tightly; the tool cannot.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | How tightly it may turn, no Blender | Opus · High | 0868a, 0869a, 0870a |
| **b** | The whole run in the app | Opus · High | a, 0870b, 0873a, 0874 |

---

# 0879a – How tightly it may turn (no Blender)

**Who:** worker · **Model:** Opus · effort High (new geometry) · **Status:** open – **can start** (lead, 24 Dec) · **Branch:** the session's
**Area:** new `core/cable_run.py`, tests, `tasks/0879/RUN-API.md`. Reads `drive_car.Tracked`, `land_lay.py`, `soil.py`; changes none of them

1. **Two smallest turns, worked out from the shapes:** tool up = on the spot, or the machine's own smallest; **tool down** = from the length of the tool and guide in the ground, their thickness, the width of the slot, and how far they sit behind the point the machine turns about. Deeper is longer, so it changes with the depth.
2. **The slot follows the tool, not the middle of the machine:** in a bend it swings out. The line of the slot and of the cables is given, and how far it lies beside the driven line.
3. **Check a whole line:** every place that is too tight for the tool, for a cable (each its own smallest bend) or for the guide; every place where the machine's corner or the crane swings over something (a dune foot, a fence, an older cable). With metre mark and in words.
4. **Mend it:** ★ round the corner until it fits · or lift the tool, turn on the spot, lower it again, with the piece of slot and cable that is then missing said in metres. The user's points stay where they are when he says so.
5. **Track speeds:** left and right along the line, in m/min, for a graph or a label; none above the top speed, so the machine slows down in a bend by itself.
6. **Sections** along the line: in the water · beach · dune gap · inland, each with tool depth, speed, kind of soil.
7. It looks at shapes. **It is no calculation** of forces, grip or strength, and says so.

**An independent tester:** an S-bend with the tool at full depth, a turn right after the start, a line that crosses itself, a depth that changes in a bend, a tool far behind the machine, driving backwards.
**Done when:** the checks are tests · a sheet with six lines, before and after · 2 km worked out within 2 s · RUN-API for b · report, queued (`--no-version`).

---

# 0879b – The whole run in the app

**Who:** worker · **Model:** Opus · effort High · **Status:** open – after 0879a, 0870b, 0873a, 0874 · **Branch:** the session's
**Area:** new `blender/cable_run.py`, `ops_cable_run.py`, `ui_cable_run.py`; hooks in the Drive step; `props.py` (adds), `fields.json`

1. **Draw one line** from the sea inland (or the other way), with 0846c's points. Sections by themselves from the ground under it, each can be changed. A place that is too tight is red in the view with its reason on a row that is always there; one click rounds it, another puts in "lift, turn, lower".
2. **The ground knows where it is:** wet sand, dry sand, a grass cover that is cut and lies torn beside the slot, clay or soil below. Behind the machine the slot is shut, the grass gone.
3. **Turning marks:** tracks that run at different speeds push the sand sideways: small ridges at the outside, a churned patch where it turned on the spot.
4. **The inland end:** a plain open pit with sloping sides where the cables come out and lie ready for the land cable. The sea end: the cables go on along the sea bed.
5. Track speeds and steering as a small label or in the film's caption when asked.
6. A film of the whole run in short pieces: the camera follows, and time may jump between sections, with the slot and cables already there.

**An independent tester** in the real app: undo at each step, the line changed after Build, another depth, a model update, another ground.
**Done when:** the invented machine lays five cables over 300 m from the water through a dune gap to the pit, with two bends and one turn on the spot · tour set, guide, PC-check line · **a clip for the owner's OK ("WAITING FOR YOU:")**, then `[full run]`, report, queued.
