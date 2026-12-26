# Settings, Locations, usage, About

Read this for: Fresing Settings and preferences, the user's folders and set-ups, the usage tracker, About, welcome and What's new. See also: `app` for the window itself.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/locations.py** (task 0272: the kinds of folders the app reads – STEP models … lifting
  equipment –, levels Company / Department / Mine, the set-up file ``.frsetup`` (a zip:
  setup.json + content per kind; checks with plain-word refusals, Windows names included),
  merging with badges (same names kept), ``Reach`` = folders looked at in helper threads, never
  waited for, export places, the migration of the old Shared library, "different from standard")
- **core/usage.py** (task 0181: the usage tracker's rules – the file ``<config>/fresing_usage.json``,
  a click counts for ONE function (``BY_PROP`` kind, the panel it was in, ``ALSO``), active
  time per stage with 2 min idle left out (``Clock``), the bar sorted at a start only + pins,
  the declutter question's rules, time saved from ``manual_estimate`` (always "an estimate"),
  profiles; no network import – tested)
- **core/settings_pages.py** (task 0585f: the Fresing Settings window's ``Page`` (key, title, icon,
  order, gap) and ``Section`` (page, key, order, draw(layout, context, prefs), gap), ``ordered``,
  ``problems`` = two keys / one order twice / an unknown page / a bad gap in plain words)
- **blender/ui_settings.py prefs.py** – task 0585f: Fresing Settings' pages and sections are FOUND BY NAME – a module with a line
  `SETTINGS_SECTIONS =` / `SETTINGS_PAGES =` (`registry.declaring`: the texts of blender/ read once a
  start, shared with the CLASSES scan); `draw_page` draws a page's sections in order with its gap;
  `TABS` / `KEYS` / `tab()` / `draw_all` / `draw_general` / `draw_colours` / `draw_joint_arrows` /
  `ARROW_SETTINGS` stay as views. A module's `PREFS = {name: bpy.props …}` is put on
  `FRESING_AP_prefs` by `prefs.gather()` (end of `registry.classes()`, before registration; `OWN` =
  prefs.py's own names, `FROM` = name → module); the settings file keeps every name.
  `tools/settings_rows.py` = every row of every tab as text (a move's proof)
- **blender/files.py** – open a file / show it in Explorer
- **blender/usage.py ops_usage.py ui_usage.py** – task 0181: counting (``panels.install`` wraps every ``fresing.*`` operator's
  invoke/execute via ``usage.wrap``; the panel a click came from is ``context.fr_panel``, set
  by ``panels`` with ``context_string_set``), the session at start, personal hides handed to
  ``workspaces.PERSONAL`` (on top of every workspace but Full access, never what the project
  uses), the favourites bar + declutter question (``FRESING_PT_favourites`` under Workspace),
  My usage (Fresing menu, Help menu), profile export / import. Not counted: background runs,
  FRESING_NO_USAGE, simulated events unless FRESING_USAGE_TEST
- **blender/about.py ext_sync.py** – task 0206: About Fresing Render (Fresing + Help menu; version, © Fresing, GPL, buttons Licence /
  Third-party licences / Using it in a company / Licence texts folder – a copy with the ending
  .txt is opened, Windows has no program for `LICENSE` or `.md`; works offline; core/about.py
  finds the files); ext_sync.py = Blender's own extension repositories do not sync at start (the
  installer sets it, an older install gets it ONCE at its first start – `fresing_ext_sync.json`
  remembers it, a user who turns it on again keeps it)
- **blender/locations.py ops_locations.py ui_locations.py** – task 0272: the user's folders per kind, set-ups (copied / linked,
  updated by id), export places in ``<config>/fresing_locations.json`` (+ ``fresing_setups/``);
  the readers ask ``folders/paths/items/save_choices`` (rule sets, workspaces, decals, brand
  kits, lifting, templates, HDRI, STEP) and every output ``render.default_output_dir(scene)``;
  Settings > Locations / Exports, Save to, the .frsetup file handler, STEP folders in Import's
  file browser. ``library_path`` is read only once, by the migration
- **blender/ops_settings.py ui_settings.py** – task 0271: **Fresing Settings** – one window (made like an output window, screen mark
  ``fr_settings``; the page in the copy's TOOLBAR region – no tab strip there –, made as wide as
  the window with ``ui_left.fit_width``; side panel, header, overlays off; Blender's tool buttons
  hidden there by a ``poll``, ``ops_settings.quiet_panels``) with tabs along
  its top (``ui_settings.TABS``: General, Side panel, Lessons, Backups, Updates, My usage, About;
  ``LATER`` = 0272/0273's pages); last tab in ``prefs.settings_tab``; the properties stay in
  prefs.py (the Add-ons page only has Open Fresing Settings). ``FRESING_OT_presence`` in the
  add-on keymap "Window" (mouse move / click / wheel, PASS_THROUGH) is the usage tracker's only
  sign of the user besides clicks and panel openings (``usage.presence``)
- **blender/welcome.py ui_topbar.py** – task 0199: the welcome of a new user and What's new after an update (the start file
  `<config>/fresing_start.json`, logic in core/start.py; in Blender's splash, else a window
  once the project is open; never with FRESING_NO_WELCOME or simulated events) and the
  "Fresing" menu after Help (appended to TOPBAR_MT_editor_menus, which lock.py's drawing calls too)

## Learned the hard way

- **Blender 5.2.3 does not keep an extension's own preferences over a restart while the app template is on** (task
  0278, measured: a value saved with Save Preferences read back as its default at the next start with
  `--app-template fresing_render`, and as saved without it – Blender takes a template's add-on list, with each
  add-on's preferences, from its defaults when the template folder has no `userpref.blend` of its own). Every
  `FRESING_AP_prefs` setting is affected, not only the left panel's (0260's `left_folded` too). A per-user choice that
  must survive a restart goes into a small file in `bpy.utils.user_resource("CONFIG")` (`fresing_layout.json`,
  `fresing_usage.json`, `fresing_left.json` = the left panel's folds, `ui_left.store`). Test a restart for real: a
  second app in the same settings folder (`tools/ui_test_left_restart.py`, started by `ui_test_left.py`).
- `os.access(folder, os.W_OK)` on Windows says yes to every folder (it reads only a FILE's read-only flag, never a
  share's or NTFS rights): a read-only company share counted as writable (task 0272, found by its independent
  reviewer). Try for real – make and delete a small file (`core/locations.writable`) – and cache the answer.
