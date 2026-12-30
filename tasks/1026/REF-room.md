# 1026p – The sea makes room

**Keep the sea out of the air inside a hull first.** A wave beside the ship will still leave water in the boat. Keep a second, independent record of which openings water has passed through and how far it has travelled. A moon pool needs the opposite treatment from a hold.

Reading of main `b45f854f6` and 0890f `claude/practical-allen-ll88c4` at `e5ac8e806`. Findings from source. All sketches are generic sections, with `~` for water and `!` for sea in air that should be dry. No tests or renders.

## Where the water first goes wrong

```text
Open boat, rim above water         Lowering a deck, walls still clear
   |       |                           |             |
~~~|!!!!!!!|~~~                     ~~~|!!!!!!!!!!!!!|~~~
    \_____/                            |_____________|
```

Look down into the boat, or lower a level deck just below still water with the ends closed. In `fresing_render/blender/surroundings.py:3914–4003`, the outline feeds the bow, wake and foam. The mesh gets horizon, waves in Detailed and shore. There is no inside boundary in that path. The cut behind the stern (4008–4014) is a viewing box. A crest can show up in the middle before any edge is wet.

0890f's `tasks/0890/MOVES-API.md` explicitly leaves the submerged deck to this sea. In `core/ship_moves.py:144–166` the **mean** of four corner heights drives one returning sheet. The minimum is returned separately. Start level, lower only, and the extra height stays zero. In `blender/ship_water.py:344–376` the film and falls get keys, with one lift for the whole film. Neither removes the sea. The visible water on the way down therefore needs a cut even if the sheet on the way up looks right.

**Handoff.** The 0890f round 2 brief already assigns that ship's front, runoff and local disturbance to its worker. Ask for the edge and wet area at each time. Use those in 1026a instead of drawing a second flood on top.

## 1 · Fifteen views to set up

Use still water first, then a passing crest. Left is today's ordinary sea, right is what to look for. `#` means solid, `.` dry air, `*` froth or drops, arrows movement. A line through solid steel is usually hidden by the steel. A line through air can be seen. “Still” below means no response **to this object**. Wind waves, existing wake and shore motion can still play.

Paths below start in `fresing_render/`. Main has two different routes.

- **Sea alone** is the surface above. Motion of a floating thing is worked out from the sea. `core/floaters.py` and `blender/float_wet.py:1–18` do not send its displaced volume back. The ring is foam.
- **Patch** means “Moves the water” with the part included in a window, in a river or on a terrain with sea. `blender/wading.py:109–155,166–209` and `core/wading.py:175–186,322–340` already add a height difference to the sea. `core/moving_water_things.py:552–650` counts submerged columns, including air in a hold until it fills. Yet `core/moving_water.py:820–846` extends the visible surface under obstructions from neighbours. Counting air for flow does not keep a visible cabin dry.

### 1–3 · Look straight down, then from inside

```text
1  Open boat         ~|!!!!|~        ~|....|~
                       \__/            \__/
2  Deep hold          _|  |_          _|  |_
                     ~|!!!!|~        ~|....|~
                      |____|          |____|
3  Empty cargo        |____| floor    |....|
                     ~|~~~~|~        ~|....|~
                      |____| bottom   |____| floor
```

1. **Open boat.** Put the sole below sea level and keep the gunwale high. Sea shows between the seats. No inward rush or outward push. A patch can divert flow already. The new harbour hull option below can also hide the middle.
2. **Hold below the waterline.** Give the box a bottom and a high hatch. Look inside with the lid on, then off. The sea plane is there in both poses even if the lid hides it. Opening above water admits air. There should be no level change until a connected route gets wet. Inland ships already disguise this by keeping the drawn floor at least 12 cm above nominal water (`core/boats/ship_parts/inland_hold.py:43–56,126–138`).
3. **Cargo ship, Hatches open, In the holds → Nothing.** Here a calm view can look dry for the wrong reason. `core/boats/ship_parts/cargo_hatches.py:45–46,94–105,185–187,229–231` raises the floor, shortens walls and limits the opening. Depth 12 m and draught 8 m give water at −4 m relative to deck and floor at −3.85 m. The cargo calculation uses −10.54 m (`core/boats/ship_goods.py:83`). A crest over 15 cm relative to this hull can still show. No independent fill or drain. Restore the visual depth only with the cut, including the walls, hatch opening and ladder.

### 4–6 · Keep the camera just above the floor

```text
4  Shut gate       ~~~||!!!!!|      ~~~||.....|  pumped out
                      ||_____|         ||_____|
5  Side walls       ~|!!!!!!!|~      ~|.......|~  before spill
                     |_______|        |_______|
6  Stern low       ~~~~~!!/          ~~>*.../
                      ___/             ___/       bow high
```

4. **Dock.** Close a model gate across an otherwise wet cut. The ordinary surface continues inside, even with waves. Terrain can already isolate a hollow (`core/wading.py:344–349`, `blender/shore.py:347–366`). A movable plate does not set a stored basin level. A shut wet dock must **keep** its water. Only a dry start or pumping justifies the right picture. Thin ticked walls can leak in a patch.
5. **Sinking deck with side walls.** Lower between deck height and wall top. The open sea takes every low spot immediately. With closed ends there should be none. With open ends admit water there first. Once both wall tops spill, look for `|~>*...*<~|` and then one collision line. See the 0890f trace above.
6. **Stern first.** Trim until the stern sill alone is under. Intersection with the sloping deck can look like advance, but even a sealed sill gives it. Stop lowering. The intersection stops in flat water. A real tongue keeps moving uphill until it loses head, divides round blocks and leaves the bow dry if high enough.

### 7–9 · Follow the connection below

```text
7  Moon pool      ~|!!|~~|!!|~      ~|..|~~|..|~
                   |__|  |__|        |__|  |__|
8  Caisson         |     |           |     |
                  ~|!!!!!|~         ~|.....|~  sealed base
                   |_____|           |_____|
9  Pile           ~~~##~~~         ~^##~v~~   flow →
                     ##              ##
```

7. **Moon pool.** A clear shaft through the bottom has water today, correctly. Surrounding dry compartments can show the same waves. Keep the centre wet even inside a closed outer outline. The existing surface has no independent shaft oscillation. The generic patch leaves a clear bore open. A small hole can disappear in the harbour approximation below.
8. **Caisson.** Compare a closed shoe to an open foot clear of the bed. The ordinary sea crosses both. Only the vented open one should equalise from below. Seating it can trap water. `moving_water_things.py:200–240,594–595,650` can obstruct flow across a standing bore without emptying it. Air compression and pumps are separate choices.
9. **Pile.** A solid pile hides the intersection. No interior to empty, no reflected hump from the ordinary mesh. Tow through a current or impose flow in a patch and get a cushion, side jets and alternating eddies. A thin deep pile can deliberately have no foam in 0864a (`core/water_edge.py:33–34,142–144`).

### 10–12 · Watch just after crossing

```text
10 Pontoon ↓       [####]             [####]
                 ~~~####~~~         ~^*####*^~
11 Car →           _/[]\_             _/[]\_   *
                 ~~O~~~~O~~~        ~~O~~~~O^*~~
12 Load ↑          [####]             [####]
                                       *  *
                 ~~~~~~~~~~         ~~>\_/<~~
```

10. **Pontoon set down fast.** Key a flat box down, then stop. Sea alone gives the same level as for slow placement, apart from ambient motion. The foam of a floater cannot travel away as a height pulse. A patch can push water and make spray. Look for an outgoing crest, then recovery where water can close in, never a cavity inside a still solid box.
11. **Car entering water.** Follow the bumper into a ford. Without a patch no bow rise. A drive can get wet marks and selected parts can already push, spray and trail water. Water also shows in a low hollow cabin unless excluded. The gap between axles under a high chassis must stay wet. `blender/moving_water.py:335–412,560ff` treats wheels and track groups specially. Whole vehicle selection and detailed tread spray belong to 0862d.
12. **Load lifted out.** On bare sea the waterline drops relative to the load without a closing depression or returning drops. A patch can respond to withdrawal. Wet marks (`blender/wading_machine.py`) and 0864a's keyed shine and drip pattern (`blender/water_edge.py:208–212,798ff` on that branch) do not empty a bucket. Distinguish a flat plate shedding beads from a cup retaining water until tipped.

### 13–15 · Look through gaps

```text
13 Wheel →          .--.               .--.  *
                  ~~(##)~~           ~~(##)^~~
14 Rock → flow    ~~/###\~~         ~^/###\~v~
15 STEP twins     ~|!!|~~|!!|~      ~|..|~~|..|~
                   |__|  |__|        |__|  |__|
```

13. **Wheel.** Rotate a wheel half immersed. No separate rise on sea alone. In a patch `core/moving_water_things.py:377ff` turns the profile into a body to stop the false stream through a rim. Flow and spray respond. A genuinely open spoke gap can be lost. Do not cut the axle's bounding box.
14. **Rock.** Solid hides sea inside. No wave shadow from an ordinary loose prop. A patch responds to current round the shoulders, terrain shore maps can shelter water behind an island. Drown the top. Water above it must return, even if the footprint is unchanged.
15. **Owner's STEP hull, represented by two generic open boxes.** Import as separate solids with a bridge high above them. Ordinary sea remains in both air spaces and the gap. A selected ship may get wake and trim. `core/hull_read.py:1–23` can count overlapping solids and infer a filled hull for draught, without cutting the mesh. Keep water in the gap and under any overhang. A missing plate and a deliberate inlet can look identical to rays. No private model inspected.

### Three branches that change the answer

Read the layout notes on main (0838c, 0862b/c) and the additional ones on these snapshots. Recheck after merge.

- **0862e** `9b1abddf9`, `tasks/layout/0862e.md`. `core/moving_water_hulls.py:620–628` admits a selected hull in terrain sea at a whole-film maximum speed ≤1.5 m/s and either depth ≤3 × max(draught, 0.1 m) or wall distance ≤max(length, 10 m). Open sea keeps the wake. `read_hull:100–152` spans lowest skin to rail, repairs small holes (up to four column areas), and has no individual hold states. A narrow moon pool can be repaired away. `sink:575–604` lowers interior corners and shifts edge corners on the river. Sea gets only the lowering, with all four neighbours over 97% covered. A thin side can still leak visually.
- **Check the height datum before reusing that cut.** On 0862e, `blender/moving_water.py:1101–1115` calls `sink` after `SeaPatch.picture`. `core/wading.py:175–184,229,322ff` gives a sea **offset**, while `patch.app` includes world level. At a covered corner with offset 0, level +5 m and `deep` 1 m, line 588 takes `min(0, 5−1−0.05) = 0`. At zero level it gives −1.05 m. `blender/wading.py:335–341` adds that result to the sea. Same relative pose, different exclusion. This is a calculation from the lines, unverified in Blender. Repeat at −5, 0 and +5 m, including a nonzero crest.
- **0838d** `1d853f721`, `tasks/layout/0838d.md` adds real wake ridges and a fast transom hollow with “Wake waves” then “Fast boat”. Neither classifies air. **0864a** `4a8c4a3db`, `tasks/layout/0864a.md` adds wet steel and nearest-skin foam. A higher wet mark on a wall is separate from reflecting waves (0864b).
