# What a new function brings along

The rules in full; `CLAUDE.md` section 6 has them as a checklist. Read the ones your task needs: a panel or button, a
Settings row, a step kind; then PC check line, tour stop, function entry, lesson step and guide for anything the owner can see.

## The screen

- UI follows the layout rules at the top of `blender/ui.py`: steps top to bottom, choices
  above their button, details of the selected list item under the list, no cut-off labels at the
  default side-panel width, rarely used settings in folds, a state in every panel header (sub-panels
  too). Since task 0062 also: a `gap()` between the steps of a panel; the numbered how-to is
  `steps(..., key="fr_how_<panel>", used=<the project has one>)` (a fold "How it works"); hints grey
  (`hint()`), red only for a problem; **one blue button per section** (`primary()`: Import STEP…, Sort
  parts into groups, Render image, Build & play, Start queue) – a sub-panel's main button is `big()`;
  `missing()` when the thing a panel needs is not there; one word per action (Remove / Clear / Delete,
  Show in folder, Add / Use as, Back to …, Find, Set-up). Check with `tools/ui_screens.py`
  (`UISHOT_TAB=4` shows one section).
- **A colour of the app's own** (task 0549a): a drawing that picks its own colour (gpu / blf, an icon made in memory, a
  box, a sheet) keeps today's value as the dark one and asks `ui_colours` – `pick(ground, today, light)` or
  `ui_colours.palette()` (once per draw, never stored across draws). `tools/colour_inventory.py` /
  `tests/test_colour_inventory.py` fail on a file with its own colour that has no row: classify it (asks ui_colours / fine /
  out of scope).
- **The panel stays still** (owner, 23 Nov 2026): a warning or state that comes and goes does not push the rows under it
  down. Put it on a row that is always there (next to the value it is about, e.g. "Distance: −17.2 mm  ⚠ Beyond
  limits", the longer text as its tooltip), or keep its line drawn when there is nothing to say. Only when neither is
  possible may it add a line – then at the bottom of the box, never between the value and the settings under it.
- **A new panel** (task 0062): the class says `draw_header` (icon), `draw_header_preset` (state) and
  `draw` (body) – never its own title row, `bl_options` only `DEFAULT_CLOSED` or nothing (`panels.py`
  draws the title and keeps what is open). Add it to `core/places.py` (parent, title, at its place in
  the order: sub-panels show in that order) and name it in a `core/functions.py` entry with the right
  `family` – and `workspaces=` when it belongs to some kinds of work only. A text that names a place in
  the side panel asks `places.where()` / `ui.where()`. Real-app tests and pictures open panels with `panels.open_to()` /
  `panels.show_only()`, never by registering a class again.
- **A new module's classes** (task 0585e): give the module a `CLASSES` tuple (panels of the Fresing tab may go in
  `CLASSES` or `PANELS`) – `blender/registry.py` finds it; never edit `fresing_render/__init__.py`'s class list (there
  is none). Where a panel shows is `core/places.py`'s (Fresing tab) or the left panel's order, not the module's. A module
  whose own `register()` registers its classes says `REGISTERS_ITSELF = True`. Its `register()` hooks (handlers, keys)
  are still called from `__init__.register()` by hand.
- **A new Settings section or preference** (task 0585f): never edit `prefs.py` or `ui_settings.py` for it. A section =
  one line in the feature's OWN module, `SETTINGS_SECTIONS = (Section("general", "<key>", <order>, draw_settings),)`
  (`from ..core.settings_pages import Section`; `draw_settings(layout, context, p)`), with a free order number between
  its neighbours on that page (10, 20, 30 …; `ui_settings.py` names today's numbers); a new tab = a `Page` in a module's
  `SETTINGS_PAGES` (its key is kept in the settings file: never rename one). A preference = an entry in the module's
  `PREFS = {"<name>": BoolProperty(...)}` – its update function defined ABOVE the dict, and never `from . import prefs`
  at that module's top (`prefs.gather` imports it; a name declared twice or a `PREFS` line without a dict stops the start
  with a sentence). `tests/test_settings_sections.py` checks pages, orders and names, and a lane run of a declaring module
  runs it (`ci_groups.LANE_MARKS`). A later move of rows: `~/venv/bin/python tools/settings_rows.py <file>` on `main` and on
  the branch must give the same text (`diff`); say so in the report.
- **A new step kind** (task 0585g) = one file in `fresing_render/blender/steps/` with `KINDS = (Kind(...),)` and its
  hooks, the next free number – never a renumber (Blender stores the number; `tests/data/compat/fields.json` holds them).
  It says with `time_line=OnTimeLine(role, track, …)` what it is on the time line (task 0856a: a state, something that
  plays, a mark; without it `blender/key_states.py` refuses it in words).
  Its settings go in `STEP_PROPS` of the feature's own module in `blender/` (task 0880b; only a list
  or a pointer still goes at the end of `FRAnimBlock` in `props.py`). No `kind ==` branch in `animation.py`, `ui_motion.py`
  or `ops_motion.py`; ask the kind (`steps.get(b.kind)`) or a flag (`steps.ids(motion=True)`).
- **A button that changes the project has an undo step** (task 0722): `bl_options` with `UNDO` (`{"UNDO", "INTERNAL"}`
  for a button without a redo box), or a push of its own (`ops_panels.undo_step`), or Ctrl+Z kept away while a job runs
  (`longjob.swallow_undo`). `tests/test_undo_rule.py` reads every `fresing.*` operator and fails on one that can add or
  remove a datablock, bake or clear keys without a step; a button that only makes something for a moment says why in
  its `EXCEPTIONS` (a stale line fails too). `python3 tests/test_undo_rule.py` prints the path it found.
- **Declared on the operator's class** (task 0585c; never a list in `lock.py` or `form_window.py`): an operator that
  must still work in the Client view says why in its own class body, `fr_client_view = "<why it is safe>"` (no line =
  refused there, as before; `lock.ALLOWED` is built from them at register, `ALLOWED_PREFIXES` stays); a dialog says
  `fr_form = "window"` (its `invoke` ends in `form_window.open`) or `fr_form = "popup"` with the reason in a comment
  (`form_window.WINDOWS` / `POPUPS` are built from them). Any other value fails `tests/test_client_view_frozen.py`;
  that test also holds today's Client view list frozen – a new allowed operator is added to its list too, on purpose.
- **Tooltips:** every button and setting has one (operator docstring/`description`, property
  `description`): first what it does, then how to use it or what happens next, in plain words
  ("Puts the ticked parts in a new group named after your search. Then pick its material
  below."). Style guide: `docs/guide/README.md`. Check with
  `tools/tooltip_report.py`; `docs/TOOLTIPS-TODO.md` lists what each lane still has to do, with
  suggested texts (delete your rows when done).

## What comes with it

- **PC check line** (owner's rule, task 0032): a task that adds something the owner can see adds its line to
  `fresing_render/pccheck/lines/<area>.py` in the same task (task 0585d1: the area's own file – a new area, a new
  file; a helper two areas use goes into `pccheck/checks.py`) – `@line("area.name", "Title", "next", (F,), order=<a free number between its neighbours: the lines are numbered 10, 20, 30 … in run order>)` (the third
  argument is its `since`: `"next"`, the land step writes the number – task 0584c), testing the feature on a test model in `fresing_render/data/` the way a user would,
  raising with a plain reason when it does not work; a render adds `ctx.picture(...)`, a speed `ctx.metric(...)`.
  No count to raise (task 0585a): the judge wants every line id the code declares. A feature whose speed depends on
  load (big models, long animations, 4K, memory) also gets a **Heavy** line in `pccheck/heavy.py` (`modes=(H,)`, with
  `expected`, `shows`, `not_shown`; sizes from `heavy.sizes()` so the scaled-down form works). **Taking a line out
  on purpose** (or renaming it): add its old id to `tools/pccheck_removed.txt` (append only, with the task in a
  comment) – the precheck refuses a Full / Heavy line or tour stop that is gone since the branch left `main` otherwise. The owner runs the check after each update and sends
  back its text block; GitHub runs it at every push.
- **Test tour stop** (owner's rule, task 0059): a task that adds a function the owner can see adds its stop to the
  test tour in the same task – one `stop(...)` entry in its set's file `fresing_render/blender/tour_sets/<set>.py`
  (title, "what you should see", where in the side panel, the set it lives in, `shot` or `animation`, a number `check`,
  `order=` a free number between the stops it goes between – task 0585d3), set up in that set's build function
  (another test model: a new `@tour_set(..., order=)` in a new file `tour_sets/<set>.py`; a helper two sets use goes
  into the framework `fresing_render/blender/tour.py`). No count to raise (task 0585a); a stop taken out goes into
  `tools/pccheck_removed.txt` as `tour.<stop id>`; `tests/test_tour_go_*.py` run its Go and check.
  **Every tour animation gives 0 clashes** (task 0067): `tests/test_tour_clash*.py` (one test per set, task 0127)
  builds and checks every animation of every set by itself (only the clash model keeps its 6.0 mm). A new set that
  fails it has a fault in its test model or its set-up (a part left standing that the motion runs through, a shape
  in the way): fix that, do not loosen the test.
  **Version fields** (task 0199, What's new after an update; task 0584c): a new `stop(...)` says `since="next"` (and
  `changed="next"` when what it shows changed), a new `@tour_set(...)` `added="next"`. A set whose build, stops, own
  helpers or test model changed needs **nothing by hand**: the merge train (`stamps.stamp`; `tools/stamps.py --land` on
  the claim path) finds it by its fingerprint and
  writes its `changed=` and `tests/data/tour_versions.json` (no `--record` on a branch; the precheck's note says which
  sets it will stamp). A function entry says `since="next"` (and `changed="next"` when it got visibly better).
- **Function list and guide anchor** (task 0124): a task that adds a function the owner can see adds its entry in
  `fresing_render/core/functions/<family>.py` (task 0585d2: the file of its `family=`, `import_.py` for "import"; `order=` a free
  number between its neighbours – the entries are numbered 10, 20, 30 …; `common=True` / `task_ws=("sales", …)` put it in the
  task workspaces' lists, never a line in `__init__.py`; a new family is a new file + a key in `FAMILIES`) (id, title, family, panel, fold, button or setting, guide anchor, tour stops,
  PC-check lines, `since="next"` – task 0584c) and `<a id="…"></a>` above its guide section, in the same task. The precheck refuses a tour
  stop, Full PC-check line or guide section no entry names, and an entry whose anchor, panel, fold, button, setting, stop
  or line does not exist (its message says what to fix). A picture, video or 3D model on the site names its functions
  in `site/media/media.json` (`"functions": [...]`): the page links them to the guide. (The lesson rule follows with the
  lessons task, study 0123.)
- **Lesson step** (owner's wish, study 0123, task 0230): a task that adds a function the owner can see on a learning set
  that has a lesson (`fresing_render/blender/lessons/<set>.py`: today `crane`, `mill`) adds its step(s) to that lesson
  in the same task: `Step("<function id>", title, say, more=, parts=, select=, do=, done=, show=)` – `do` = the
  button's own call (`bpy.ops.fresing.…`), or for a click on the model the function the click ends in; `done` = a
  check on the scene that is **false on the plain import and true however the user did it** (compare with the import:
  it already makes a camera); the set's build in `tour.py` runs `lesson.run(scene, "<set>")` first, so View, Show me
  and Build it yourself make the same project (`tests/test_lessons.py` compares them) – and every existing stop's
  check must give the same numbers. Link it: `lesson="<set>:<step>"` on the function's entry. Run it once in Show me.
  The precheck refuses a `lesson=` that names no step or another function's step, and a step whose function is not in
  the list. A new lesson: a module in `blender/lessons/`, imported in its `__init__.py`.
- **Counts** in labels and messages: `core/words.plural(n, "part")` gives "1 part" / "3 parts"
  (`verb()` for the verb that goes with it): never "1 parts".
- **User guide:** a task that changes what the owner sees updates its file in `docs/guide/` (its chapter;
  in 4 Motion and 5 Scene its section's file – task 0537b) in the same commit; a new chapter or section is a new file
  named after its anchor, numbered between its neighbours (`docs/guide/README.md`), and replaces the pictures of its panels
  (`tools/guide_screens.py`, test crane only). The guide is built into the release by
  `tools/build_release.py` (needs `markdown`); it opens from Help > Fresing Render user guide.
  **Its search (task 0537a):** a new section whose everyday word is not in its title adds a line to
  `docs/SEARCH-WORDS.md`; a new function adds a question to `tests/data/guide_questions.json` (it must come in the top 3).
