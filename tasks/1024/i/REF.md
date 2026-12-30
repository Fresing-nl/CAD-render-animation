# 1024i – Offshore production ship | drawing reference for 0890e3

## What would fail first

**A turret through solid steel.** O · The ship to compare has yet to be built. The starting type in `core/boats/designs/production_ship.py:5–8` on detached `claude/trusting-clarke-1jattx` at `ef3886b3e` specifies an open deck and a single block 0.52 L long and 26 m high. W · At L = 285 m that is 148.2 m. If centred, its bow face is x = +74.1 m. A 20 m well at one quarter of L from the bow (x = +71.25) would put **12,850 mm** of its diameter under that block. With an uncut 29 m deep hull the riser path also crosses both deck and bottom. Cut a well, reserve a full-height clear bay and split the plant. This is a layout calculation, not a clash reported on a finished mesh.

**A rigid connection across a turning joint.** W · With anchor legs held on the seabed, a pipe fixed to both sides of the bearing tears away at the first change of heading. At radius 4 m the ends separate by 8 |sin(heading change / 2)| m, up to 8,000 mm at half a turn. Carry fluids through coaxial swivels, signals through rotary connections. Give each side its own supports. On a spread-moored alternative keep the risers on the side and remove the free turn.

**A floating factory with no load path.** G · Put heavy drums over real cross-frames. Show the saddle, skid, beam, stool and deep hull web in that order. Weigh permanent plant at its installed centre once and liquid at its changing tank centre. Filling a tank must change immersion without moving the installed plant relative to the deck.

O = opened and read or seen. S = search result only. W = worked out from stated inputs. G = guess for the drawing, including proposed dimensions and motion, never an operating limit.

O · Read both cutter reports, `tasks/0890_page/e3/texts.json`, the earlier 1024a differences, `tasks/0890/REF-ships.md` and `tasks/layout/0890e2.md`. The round-two cutter is the detail target. Keep the rope in the groove, give it a dead end, lead pipes into ports and keep moving parts when simplifying. There is no production ship entry to remeasure in `tasks/1023/FOUND-first.md`.
