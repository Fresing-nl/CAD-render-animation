# Lifting: cranes, gear, plans

Read this for: lifting plans and checks, the gear window and pictures, loads that swing, the built-in cranes.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/lift_overlay.py** (task 0613d: each crane's share over a video – a panel bottom left as
  ``finish_layout`` items; ``runs`` = frames where nothing shown changes, one strip each),
- **core/lifting.py** (lifting plans, task 0182: the checks C1–C9 of study 0180 – crane use at the
  chart's next longer radius, sling legs 2-leg / 3–4-leg rigid, WLLs, outriggers + mats, crawler
  tracks, forklift load centre, offshore DAF, upending – each a `Result` with inputs, formula,
  status ok / amber / red / not_checked; load charts: lookup, validation, units; `Limits`
  75 % / 90 % / 90 %; the plan's words, never "safe"; SI inside: kg, m, N, Pa)
- **core/lifting_hook.py** (task 0813: what hangs IN the hook – ``measure`` = the hook's steel from its mesh, ``arrange``
  -> ``Plan`` (eye / link / quad / horns / hole, ``drop`` = the hook point to where the legs' length
  starts, the words of a link too small), ``hang_on`` = links, legs, shackles near + far;
  blender/lifting_inhook.py = the same in the scene, blender/lifting_multi_gear.py = more than one crane)
- **core/lifting_path.py** (task 0348: the checks at one moment of a lift – `Checks.at(values)`: C1, C10,
  Set-up (beams, jacks), C5 / C6 from the file's masses + CoGs (`Supports`), backward stability
  above the chart's counterweight, C2–C4 from the hang –; `search` = keys + grid + golden
  section → each check's worst moment, `every` = frame by frame; `propose` = the lift's steps)
- **core/lifting_ship.py** (task 0858a: a crane on a ship's deck, NumPy, no Blender – ``Deck`` = how a point on her moves
  (``still`` / ``sailing`` / ``fixed``), ``active`` / ``passive`` = the winch and the gas-spring unit worked
  out in time (never assumed to keep up), ``swing_lead``, ``Slewing`` = range + no-go areas over 360°;
  ``work_out(lift)`` → ``Numbers``, ``rows(lift, …)`` → the rows C11–C16 of ``lifting.py``; a missing
  input is "not checked"; hand-over note tasks/0858/SHIP-API.md)
- **core/lifting_pictures.py** (task 0544: the gear pictures – `key_of` = the settings that change a
  picture, `parts_of` = the shapes + colours (steel greys; only a round sling has its EN 1492-2
  colour), the view and lights, `raster` = a NumPy drawer for a Blender without graphics,
  SIZES 128 (node) / 256 (gear strip), `SHAPES_VERSION` = raise it when a shape changes, PNG
  read / write, `own_hash` of an own item's model, `mesh_from_cache`)
- **core/swing.py** (task 0803a: loads that swing on the hook – a pendulum in real time under a moving point:
  ``solve`` (the rope's direction per frame from where it hangs and its length), ``STYLES`` Calm 3° /
  Lively 8° with a soft limit, ``guided`` = held by hand in the last metre at the ground, ``turn``)
- **lifting_model/** – the built-in cranes of the Lifting lane (task 0191), no Blender: classes.py (12 invented classes
  AT-40…500 / CC-100…1600 / KB-20…200, their layout, joints and the hook's kinematics), charts.py
  (SAMPLE charts), equipment.py (the equipment file), common.py + mobile.py, crawler.py, knuckle.py
  (OpenCascade: the STEP), make.py; task 0807a: hooks.py (hooks, hook blocks, ball), details.py (the
  shared kit: cab, ladder, winch, tyre, hoses, plates; near + light; tasks/0807/KIT-API.md), cogs.py
  (the 12 classes' centres of gravity as fixed numbers), task 0807d: truck.py (the truck under the KB cranes, all from one
  ``T``), knuckle_mass.py (the old plain solids, only to weigh a made KB crane: its charts stay), mobile_carrier.py + mobile_upper.py
  (0807b), lattice.py (0807c: a lattice boom's pieces), gear a crane carries: stowed.py, extras.py, truck_gear.py, stored_gear.py;
  step_small.py (0848: the ONE STEP writer of the cranes); the files in data/lifting/<class>/ (tools/make_lifting_cranes.py)
- **blender/gear_pictures.py** – task 0544: the gear pictures for the canvas (0545) and the window (0546) – `texture` / `icon_id` /
  `ready` / `stand_in` / `on_ready`; made in a timer step on the graphics card (never blocks the UI),
  PNGs in `<cache_root>/gear_pictures/v<SHAPES_VERSION>/`, an own item's model read by the import's
  reader in its own process (`ImportJob`, draft) and keyed by its content hash
- **blender/gear_rating.py** – task 0833a: the ONE input of a set's rating – ``of(load)`` (mass × contingency, the hang's angles
  and pulls at rest or on the hook, hitches, side pull, own top slings) for the window
  (`gear_nodes.solve`), the sheet's gear list (`lifting_plan.gear_of`) and Put on; ``verdict`` = the
  summary line + its state (a tick only when nothing is assumed or not checked), ``beside`` = the hook's own WLL and
  the CoG beside the middle of 3+ legs (`lifting_set.most_shares`); results kept under
  ``key`` (what they were made from), ``fresh`` / ``again`` / ``settle`` = never an old number; a new
  thing that changes a rating goes into ``of`` AND ``key``. By hand: tests/gear_hand_0833a.py
- **blender/gear_window.py ops_gear.py ui_gear.py** – task 0546: the **Lifting gear window** (mark `fr_gear`, made like an output window): four areas –
  the cards strip (toolbar region of a 3D view, `ui_gear.FRESING_PT_gear_cards`), 0545's canvas
  (`gear_nodes`), the words under it and the load's own 3D view (`parts(win)`); picking lifting
  points there (`look` = hover.look + `_through_hole` for a ray along a hole's axis, `pick_ray`, one
  undo step per point, markers drawn by a POST_VIEW handler, refusals beside the mouse); `put_on` =
  the set read as Rigging's gear (`core/gear_points.as_gear`) and hung on its points; `set_up_example`
  = the IBC on "Hoist + 2 legs" (tour stop lifting_gear, PC check lifting.gear_window); ops_gear.py =
  its buttons (cards, Load a saved set, Save, Use once, Put on / Take off, Remove); core/gear_points.py
  = a round hole's centre / Ø / plate from its face, the points' numbers, which node a click goes to
- **blender/video_lift.py** – task 0613d: each crane's share over the video of a multi-crane lift – the slider's % per frame from
  the keys Build wrote on its joint, the rows from the lift's table (made again in the queue's
  Blender); ``track`` (MP4), ``now`` (camera view), ``add_strips``; the tick ``FRAnimation.fin_lift``
- **blender/swing.py** – loads that swing on the hook (task 0803a): ``FRJoint.swing`` / ``swing_top`` on a hoist joint; Build
  writes keys on ONE object, the hoist joint's frame (its delta rotation + location; the joint, its
  value and its limits stay as they are), after the parts' keys and before the camera, hoses and
  cables; where the rope hangs from comes from the joints' keys (``_from_keys``), or from a pass
  through the frames when a ship, a mechanism or a cylinder moves the crane; ``straight`` = the
  loads hang straight for a moment (the 3D page's sliders)
