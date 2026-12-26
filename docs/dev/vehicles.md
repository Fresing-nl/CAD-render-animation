# Vehicles and driving

Read this for: vehicles on their wheels, machines on track sets, driving along a path, trailers. See also: `sea` for ships (and `core/drive_curve.py`, the curve every path uses), `cables` for tracks and belts.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/drive_car.py / drive_trailer.py** (task 0846b: how each kind drives – a vehicle = a list of ``Axle``s
  (place, how far it steers, driven), ``Wheeled`` (car, truck, forklift, crane + crab), ``Tracked``;
  ``wheels(model, track)`` = every wheel's angle and rolling from its own way, ``from_rig`` = 0847's text as a
  model, ``PRESETS``; trailers: ``behind(model, track, trailers)``, ``Follower`` step by step, a largest angle
  per hitch, "folds too far" in words; sizes and their links: tasks/0846/CORE-API.md)
- **core/drive.py + drive_controls.py / drive_fit.py / drive_plan.py / drive_models.py** (the drive tool's core, task
  0846a; hand-over note tasks/0846/CORE-API.md: ``Recorder`` = driving with any timer (30 rows a second kept),
  ``Drive`` = pieces with few points + speed / heading keys, ``fit`` = a take → a Drive (an
  unedited piece keeps its recording and is played by its own clock), ``Planner`` = one row per
  frame in steps that can be stopped, "exact" / "piloted" / ``towed``, ``redrive`` = a stretch
  again; a kind of vehicle = a ``Model`` + ``drive_models.register``)
- **blender/vehicle_rig.py ops_vehicle_rig.py ui_vehicle_rig.py** – task 0847a: **vehicles on their wheels** – core/vehicle_find.py
  (wheels, axles, arms from the shapes alone: ``find`` → ``spec``; ``again`` / ``carry`` for a
  change or a model update), core/vehicle_rig.py (the ONE text of a vehicle, checks in words, the
  plan = joints + followers "by table", ``drive`` = the exact way of the body for a steering
  angle; no Blender) and here the joints (tag ``fr_rig`` = the job, ``by table`` only: nothing runs
  while playing), Forward / Steer / wheel sliders, "moved by", copy, update, remove; a wheel's own
  joint of the user's is used (``fr_rig_own``); what 0836 / 0846 / 0847 read and write:
  tasks/0847/RIG-API.md; ``ops_vehicle_rig.example`` = tests, tour set "vehicles", PC check;
  test models tools/make_test_vehicles.py; 4 Motion > Vehicles on their wheels, Set-up window
- **blender/track_ride.py ops_track_ride.py ui_track_ride.py** – task 0868a: **machines on track sets** – core/track_ride.py (the sets on the
  ground, the frame on its pivots, the way of every track; no Blender), core/track_sets.py (the ONE text of a
  machine, which tracks make a set, checks and results in words) and here the joints (tag ``fr_tset``: per set
  up/down → tilt → side, per track a run joint its track Follows), Try it, the drive's hooks
  (``drive.PLACES``, ``MEASURES``, ``BAKE_HOOKS["*"]``), a machine on a joint of its own (``bake_joints``: keys on
  the joint's motion, nothing runs while playing), another ground = ``GROUNDS`` (0861b);
  ``ops_track_ride.set_up_test`` = tour set "tracksets", PC check; test model
  tools/make_test_tracksets.py; what others read: tasks/0868/TRACKSET-API.md
- **blender/drive.py drive_view.py** – drive_dots.py ops_drive.py ui_drive.py  task 0846c: things that go along a path over the ground
  (``scene.fresing.drives``; 4 Motion > Drive along a path; the step kind ``steps/drive.py``): ``drive.py`` =
  the thing (its feet's middle follows the path), the ground walked along the way (``Underfoot``), the
  plan → a key per frame at Build, its own place kept in ``FRDrive.home`` for Stop, hooks for kinds of
  vehicles; ``drive_view.py`` = lines and dots in the view with no button first, for ANY lane (a
  ``Source``: hover, press-drag, wheel, X, right click, one undo step per edit); ``drive_dots.py`` = the
  drives' ``Source``. Hand-over note tasks/0846/APP-API.md
