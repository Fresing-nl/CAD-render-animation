# Saved projects: baseline, saved fields, format number, upgrade chain

Read this before a task changes what a project stores (`CLAUDE.md` section 6 has the short rules).

- **Old projects – the baseline (owner 25 Nov 2026 22:4x).** There are no real user projects yet. **Full backward
  compatibility starts at the baseline: the first version that has the Fresing assets pack's groundwork in it** (0344's
  invisible groundwork – pack format, the asset registry with code fallback, looks copied into projects). The lead
  writes that version number here when it is released. Until then:
  - a project from an older version only has to **open without a crash**; where something cannot be carried over, say
    so in one plain line ("Made with an early test version – re-import the model to get <what>"), never a traceback;
  - do **not** add new upgrade / conversion code or new old-project tests for projects older than the baseline, and
    don't keep an old path alive only for old projects – a brief's "old project opens / builds the same" item means
    "opens without a crash" until the baseline;
  - old upgrade code and old-project tests are removed **per lane, by small cleanup tasks (0350a, b …) when the lane is
    free** – never as a side job in another task;
  - unchanged: a project never changes its look by itself, the app runs without the pack, a project opens on a
    client's PC – these are user-friendliness rules, not backward compatibility.
  From the baseline on, every saved project must keep opening and keep its look in every later version.
  **Before the baseline** (owner 25 Nov 22:5x) – whatever changes what a project stores: the import lane 0340 → 0342 →
  0341 → 0287; **0345** (parts keep their identity through a model update); **0352** compatibility kit; **0353**
  format number on outputs; 0344's groundwork; the build tasks of **0305** (animation panel, exploded views) and
  **0286** (libraries) after the owner's picks. New features that only add data may come after the baseline.
- **A new saved field** (a setting of a property group on a saved datablock, or an `fr_` key written in code; task
  0416a): `python3 tools/compat_fields.py --record` (the venv's Python), then mark it in `tests/data/compat/fields.json`
  as choice / derived / stamp / name – before your `[full run]`. The file also freezes every enum's item numbers (Blender
  stores the number) and every default (Blender does not store one): new items only at the end; a changed number or
  default is re-recorded before the baseline and needs a chain step after it (`tests/test_compat_fields.py`).
- **Keep saved data small (owner 25 Nov 22:5x).** A project stores the user's choices and work (model link, joints,
  keys, looks picked, settings); everything that can be worked out again – bakes, caches, meshes made by the app,
  liquid, cable shapes, baked lights – is rebuilt from those choices, never upgraded. New saved data gets a name in the
  project's format list (0352) and an upgrade step when it changes; derived data gets none.
- **Project format and the upgrade chain (task 0352).** Every save stamps each local scene with `fr_format`
  (`core/compat.FORMAT`) and `fr_app_version` (the app version; `fr_saved_by` before task 0416a, still read) – plain custom
  properties, readable by any version.
  **From the baseline on:** a change in what a project stores (a new, renamed or re-meant choice) = raise `FORMAT` by
  one + ONE step in `core/compat.STEPS` (from the old number to the new one; it runs once per file with the scenes
  below it, touches shared data once, is safe to run again – the chain stops at a failing step and retries at the next
  open –; `changes=` names the summary paths it changes on purpose) + the test project of the new number
  (`tools/make_compat_project.py`, end of this file). Derived data never gets a step. **No new load-time upgrade outside the
  chain** once the baseline is set – the chain runs first in `load_post` (`blender/compat.py`), before every other
  Fresing load handler. A project from a newer app opens look-only (`compat.blocked()`): anything new that writes the
  project or a copy of it (a save path, an export that saves, a background job) asks `blocked()` first. A new function
  family says in `core/compat.FAMILY_DATA` whether a project stores its choices; one that does must be in the test
  project's sets (`COMPAT_SETS`; a test says so). `BASELINE_FORMAT` is None until the lead writes the baseline here.

## A release that raises `FORMAT`

**A release that raises `FORMAT`** (from the baseline on, task 0352): add its step to `core/compat.STEPS`, run
`~/venv/bin/python tools/make_compat_project.py tests/data/compat` in that version and commit `tests/data/compat/format_<n>/`
(the projects, `summary.json`, the pictures) in the same push – the precheck fails without them. Before the baseline
nothing is kept.
