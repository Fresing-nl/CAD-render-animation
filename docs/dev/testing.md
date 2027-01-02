# Writing tests

Read this for: real-app tests, speed checks, tests that failed at random. See also: `ci` for the runs on GitHub.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Responsiveness targets on the owner's PC

Use a 3840 × 2160 window on the Ryzen 9 9900X with RTX 3090 and 48 GB RAM.
Software drawing on Linux is a stand-in. Only a recording on that PC measures the target.

| Action | Good | Never |
| --- | --- | --- |
| Turn, move or zoom in plain view | 60 pictures/s | Below 30 pictures/s |
| The same in Live preview | 30 pictures/s, rough while moving, clean afterwards | A stop over 0.1 s |
| Click, tick, slider or menu | A visible response within 0.05 s | A wait of 0.2 s |
| Longer job | Progress within 0.3 s and the view keeps moving | A frozen window over 1 s |
| Nobody touches the PC | No work | – |

Run `python3 tools/read_speed.py first.zip [second.zip]` for the table. The Full and Stress
PC checks repeat the same movements on the test machine and a 1 km² terrain. Check the actual
window size in the result. A smaller desktop may constrain it. For the callback budget run
`tools/measure_recorder.py`'s `measure()` inside a 3D window region in the app on a fresh project.
It generates synthetic frames in memory. Exit without saving.

## Learned the hard way

- Real-app screenshots: switch `preferences.system.use_region_overlap` off, or the side panel is
  see-through. A panel's open/closed state is kept per panel name once drawn; to picture it in
  another state, register a copy under a new name (`tools/guide_screens.py` does this).
- Blender's own Python has numpy but no Pillow: real-app tools crop and save pictures with numpy
  and ImageMagick.
- Real-app tests: `event_simulate` only queues events. An Esc sent in the same step as a modal
  operator reaches that operator (it cancelled the import); give it a step of its own. A click
  "somewhere in the side panel" lands on whatever button the layout puts there (an open
  drop-down then eats the next click): click a fixed spot such as a section's title row.
  These only showed up on GitHub because its runners start with an empty import cache.
- 16-bit PNGs load as linear values in Blender, 8-bit PNGs as screen values: compare pictures
  of the same bit depth in tests.
- Real-app tests: a mouse-wheel step is one PRESS event (no release); a modal operator should act on
  `event.value == "PRESS"` for the wheel, or a simulated PRESS+RELEASE counts twice.
- GitHub's test machines cannot start EEVEE (no GL context): a test that renders with EEVEE checks something else
  there instead of being skipped – each pytest group allows one skipped test (`ci_pytest_summary.py --max-skipped 1`).
- The demo's checks grew to one file of 35 min on GitHub (a job near the 40-minute limit; task 0145), each check
  paying for the ~5 min make of a file that held them all, and the clash check making it again. Make a shared,
  expensive set-up once per run and hand it to the jobs (`tests/demo_made.py`, an artifact between jobs); split the
  checks into files by topic. A saved project may hold absolute paths (its model files, its cache): unpack such a
  hand-over at the same path it was made at.
- A test that is longer than the others sets the length of every run. Task 0108 split the demo's clash check (13 min on
  one core) into windows of frames in 4 processes (`tests/clash_windows_child.py`). Each window must take the whole
  check's decisions: start overlaps at the animation's first frame, which parts turn in place (held still) and which
  pairs are checked once per turn. A window that decided these alone from its own frames was still right but three
  times slower (it tested a spoked sheave against its rope at every moment). GitHub's 4-vCPU runner gives about 2x for
  4 busy processes, not 4x: share the set-up (read once, hand it over in a file) rather than repeat it per process.
- A queued render in a test costs the app's work per frame (milling, chips, air: 12–17 s per frame for a 270 px draft
  whose picture alone takes 4 s), and the same test takes 290–630 s on different runs: a smaller picture saves little.
- A real-app click lands on a whole pixel: on a face seen at a low angle one pixel spans more than 2 mm. Compare with
  the ray through the clicked pixel (`ui_test_app2.py` stack check), not with the ideal 3D point.
- The STEP writer is not byte-stable (time stamp, entity order): re-running a maker changes the file; copy it to both
  `tests/data/` and `fresing_render/data/` every time (the copy check is byte for byte).
- A test that is near its time box on a 4-core machine times out on a busy GitHub runner: give each piece its own box
  (`tests/test_tour_clash*.py`: one test per tour set, each builds only its own project, task 0127).
- **Why tests failed at random (task 0791, 914 runs of 11–21 Dec 2026).** (1) A real-app test's step timer counts from
  the step's START: a slow screenshot ate the whole wait and the check ran before the window was drawn. Wait for the
  thing itself: the step returns "again" while `ui_wait.more("what", ready)` (`tools/ui_wait.py`; a wait
  that runs out fails the test by itself – a slide that never came to rest passed every check). (2) A new project opened inside a save handler (`save_post`) stopped Blender (exit 139, 10 of 20 runners): the
  scene being saved was freed under it. What must follow a save runs from a timer, or after the save call in a
  background run (`project_name.go_on_pending`). (3) A test that sets an environment variable takes it away again: the
  next file in the same worker fails. (4) Made-up data with a fixed date grows old (the inbox drops jobs after 30 days).
  (5) Random salt in a check "holds no digits" fails by chance: fix the salt. (6) A test waits for a queued render with
  `tests/queue_wait.py`: its limit fits the 15-minute job and the renderer's log says where it stood; every pytest
  piece prints where its threads are 90 s before the job's limit (`tools/ci_shard.py`). (7) The first start of a browser
  on a fresh machine takes 2–42 s, every later page at most 6 s (`web3d_env.wake`). (8) A window or editor known by its
  memory address (`as_pointer()`) is taken for the closed one that stood there: add its screen's `session_uid`
  (`project_name._key`; a user's second Save window kept "Untitled").
  (9) `scene.render.engine = "CYCLES"` on a scene that has it already still waits for a running material preview, and a
  Cycles preview waits for the Python lock: a second import froze the app. Always `render._set` (`tests/test_ci_waits.py`).
- A test that fails "at random" on GitHub but always at the same frame is not a race: it is the processor (task 0184).
  GitHub's runners are a mix (AMD EPYC 7763 / 9V45 / 9V74, several Xeons); the tour's spool stop failed on every EPYC
  7763 and nowhere else. A direction taken from a straight of length nothing (a guide touching the coil) is rounding
  noise and differs per CPU; take it from what has a length (the arc). Find such a case with a temporary workflow that
  runs the case on many runners at once and prints `lscpu` with the numbers (task 0184's branch history), not by
  repeating it locally – here no load, thread count or hash seed changed one bit.
- Blender saves changed preferences when it closes. A real-app test that switches `use_region_overlap` off (or
  changes the UI scale) and does not put it back changes the NEXT test in the same settings folder: its clicks in
  the view, worked out with the overlap on, missed (task 0062: the cables test failed only when it ran after the
  highlight test). Put preferences back in the last step.
- Real-app tests under xvfb: the first click into the side panel after the app started is eaten (it only gives the
  region focus); the click after it works (task 0181: the favourites bar's button was never pressed until the test
  clicked the panel's empty top edge first). A direct operator call worked all along – compare with one when a
  simulated click seems to do nothing.
- `bpy.ops.wm.redraw_timer` draws only the regions that are tagged: a timing loop that does not call
  `region.tag_redraw()` before each redraw measures nothing (study 0481: the side panel's "1 ms" was no draw at all). The
  same for a test that redraws to read pixels (`tools/side_look_shots.py`, the PC check's `panel.side_look`).
- Two real-app tests that import the same model in one piece share the import cache: the second import comes from
  the cache and leaves no undo step of its own, so a Ctrl+Z count that was right went back past the import
  (`ui_test_faces.py` after `ui_test_paint_undo.py`, task 0403's catch-up). A real-app test that counts undo steps
  pushes its own `ed.undo_push(message="Ready")` after its set-up.
- **The steadiest speed check counts (task 1022).** `steady.steps(fn)` counts the loop turns and calls in the app's own
  Python: the same number on every machine, so a limit of 1.5 x today's goes red when the work doubles and never for a slow
  runner. Beside it a wide limit in seconds (~3 x) for what Python does not see (NumPy, Blender). Every speed limit there is,
  and how it is measured: `python3 tools/ci_timed.py` (`--clock`: those a slow machine can turn red).
- **A speed check is written steady (task 0745).** A test piece runs four pytest workers (and their helper programs) on
  four cores of a runner that may be a slower processor, so the clock time of the same work swung 2 x: `main` went red
  on the drum's wind speed (1.64 s against 1.5 s) while the code was as quick as on 4 Dec (0.84 s), and a plan's 0.46 ms
  against 5 % of a step that was mostly a fixed 8 ms sleep. Write a speed check as: (1) count the work where you can
  (passes, calls, points – `liftdrawing` counts passes step by step against the app's own rule); else (2) processor
  time (`time.process_time`; `time.thread_time` in Blender, whose worker threads spin), (3) the best of several tries,
  never one or the median, (4) scaled by the yardstick of `tests/steady.py` (`steady.best`, `steady.scaled`: the
  limit stays seconds on the web machine), and never compare processor work with a sleep's clock time. A real-app wait
  waits for the thing itself with a generous end, not a fixed time. Prove it twice: it still fails with the app made
  slow on purpose, and passes 30 times beside four busy processes. Task 0745b: in Blender time this thread
  (`clock=time.thread_time`, or `steady.own_cpu` = this thread + child programs that ended, e.g. an import's reader) –
  Blender's idle worker threads spin and counted ~1.9 x the clock for a workshop made among 25,000 objects; one-shot work:
  `t0 = steady.start(...)` … `steady.since(t0)`; long work on Blender's threads (a tour set, a clash check): the clock
  on the yardstick (`steady.scaled(clock, steady.yard())`); a ~1 ms effect inside a threaded update cannot be clocked
  steadily – count what makes it cheap instead (the sea view cut). A check that something is *never waited for* keeps
  the clock.
