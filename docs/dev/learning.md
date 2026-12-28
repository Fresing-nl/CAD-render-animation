# Guide, function list, test tour, lessons, PC check

Read this for: function list, user guide and its search, learning list, lessons, test tour, PC check. See also: CLAUDE.md section 6 for what a new function brings along.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/functions/** (the function list, task 0124; task 0585d2: ``__init__.py`` = the framework (``Function``, ``fn``,
  ``problems``, ``read_repo``, the workspace tables) and ``<family>.py`` = the entries of one family, ``import_.py``
  for "import"; ``order=`` puts an entry in the side panel's order, ``common=True`` / ``task_ws=(…)`` replace the id
  lists of the task workspaces; one entry per function the owner can see –
  family/panel/fold for 0062, button or setting, guide anchor, tour stops, PC-check lines,
  lesson step; `problems()` + `read_repo()` = the precheck's check that every stop, Full line and
  guide section is named and every entry is linked; media.json `functions` → the site's links;
  task 0062: `workspaces=` per function, else its family's row of `FAMILY_WORKSPACES`)
- **core/learning.py** (task 0208: the learning list and the quiet "next to learn" – the part ``learning`` of the
  usage file: list, use days, turned-down ids, rules; no network import – tested)
- **core/guide_source.py** (task 0537b: the guide's source is docs/guide/ – `text(root)` joins the files in
  order (the one reader: build_guide, the function list's anchors, tests), `split` cuts a whole guide
  into pieces by its anchors, `write`, `keys_of`; tools/guide_carry.py uses it)
- **core/guide_search.py** (task 0537a: the user guide's own search – words, tiers, typo gate, the index
  of every anchor; the page runs the same rules in tools/guide_search.js, a test proves they agree;
  the app's search (0537c) calls it; `read_page_index` reads the built guide's index)
- **pccheck/** – PC check (task 0032): every main function tested on the owner's PC after an update;
  checks.py = the shared helpers + test-model paths + the `line` decorator, loads `lines/<area>.py` (task 0585d1: the
  lines, one file per area – app, importing, looks, lifting, scene, motion, milling, animation, web3d,
  workspaces –, sorted by `order=`), core.py (no Blender: history, speed and
  picture flags, text block, HTML report), runner.py, launcher.py (Start-menu shortcuts,
  Help > Fresing Render PC check…, Cancel), ops.py (Heavy shortcuts, Cancel);
  heavy.py (task 0033: the Heavy lines, sizes, peak memory) + heavy_scene.py (writes the big
  invented machine at run time with OpenCascade; nothing of it is in the repository);
  tour.py (task 0059: mode Tour = the automatic test tour, a picture per stop)
  stress.py + stress_scene.py (task 0315: mode Stress on the invented ~11,000-part topside);
  stress_ship.py (task 0659c: study 0465's invented work vessel, sizes tiny / 25k / 100k;
  FRESING_PCCHECK_STRESS_MODEL=ship-25k | ship-100k, made once and kept in the import cache
  folder's pccheck_models/ by the makers' hash, run key stress+ship-…; neutral names only)
- **docs/** – README-install.txt (shipped to the owner), DEVELOPMENT.md, UPDATES.md (how updates work),
  COMPANY-USE.md (task 0205: for a company's IT/legal reader – what reaches the network, one approved
  version from a network folder, the licence in plain words; keep it true when the network use changes),
  guide/ (task 0537b: the user guide's source – README.md = the notes for the chats and the tooltip
  style guide; one file per chapter `NNN-<anchor>.md`, 4 Motion and 5 Scene & Render a folder of one
  file per section; numbers in steps of 10, a new piece between its neighbours; pictures `img/…`
  as seen from docs/), img/ (its pictures), SEARCH-WORDS.md, TOOLTIPS-TODO.md (tooltips still to do),
  SURROUNDINGS.md (surroundings, props, free 360° photos and how to add them)
- **blender/learning.py ops_learning.py** – task 0208: learn as you go – the declutter question also teaches (guide, test tour, "Add to
  my learning list"), My learning list (Fresing menu), a right-click "Add to my learning list"
  on any button of a function (``UI_MT_button_context_menu``), What's new adds the new
  functions, one "Next to learn" line a session on the What's next card; the use days are
  counted in ``usage.record``
- **blender/lesson.py lessons/** – lessons (task 0230): Show me / Build it yourself on a learning set – a lesson = steps (function
  id, texts, parts, ``do`` = the button's own call, ``done`` = a check on the scene, ``show``);
  where it is = the first step not done (undo, Back, reopen land right); points through
  highlight.py, a card beside the parts (``place_card``), a timer only while a lesson runs;
  ``run`` = View's recipe (the crane hub's and the mill set's builds run it first); one module
  per lesson in lessons/ (crane.py, mill.py); ui_lesson.py = the Lesson panel; the Learn window
  (Fresing > Learn…, View / Show me / Build it yourself per set) in ops_learning.py
- **blender/tour.py tour_sets/** – test tour (task 0059): the framework – `Stop`, `stop(...)`, `@tour_set`, the build, Go
  (`apply`), OK / Problem results (JSON next to the tour), helpers several sets share; task
  0585d3: each set (one small project per test model) in `tour_sets/<set>.py` with its build,
  its stops and the helpers only it uses, `order=` = the place in the tour (read without
  Blender by `core/tour_files.py`); ops_tour.py (Help > Make / Open test tour project, Go, marks, Copy results);
  ui_tour.py (the Test tour panel, only in a tour project, on top of the Fresing tab)

## Learned the hard way

- The PC check had its own boom joint without the tour's axis flip: +30° turned the crane's boom DOWN (older than 0122;
  with the new luffing cylinder it pulled the rod out of its barrel – found by the independent tester). It now uses
  `tour._boom_joint`. Share such set-up helpers instead of copying them.
- `tools/guide_screens.py` draws blank side-panel pictures unless `FRESING_WORKSPACE_START="All functions"` is set in
  the command (its own `setdefault` comes after the app has picked the start workspace; task 0348).
