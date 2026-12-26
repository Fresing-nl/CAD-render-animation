# Compatibility test projects (task 0352)

One folder per **project format number** (`fresing_render/core/compat.py` `FORMAT`), never one per release:
`format_<n>/` holds the small invented projects `tools/make_compat_project.py` makes (`<set>.blend`, one per test-tour
set in `COMPAT_SETS`), their `summary.json` (the stored choices) and a tiny reference picture per project
(`<set>.png`). `tests/test_compat_projects.py` opens every folder here in the running version, runs the upgrade
chain, and compares the choices (exactly, or as a chain step says it changes them) and the picture (within
`PICTURE_TOLERANCE`).

**Before the baseline this folder is empty** (CLAUDE.md section 6): the tests make the project in the current
version and open it again instead.

**From the baseline on**, a release that raises `FORMAT`:

1. adds its step to `STEPS` in `fresing_render/core/compat.py` (from the old number to the new one);
2. runs `~/venv/bin/python tools/make_compat_project.py tests/data/compat` – it writes `format_<FORMAT>/`;
3. commits that folder (no bakes; ~12 MB in all, ~9 MB as git keeps it – task 0671a measured). Each project stays
   under ~1.2 MB (`tests/test_compat_projects.py` checks it) except two: **house** (~3 MB: the example house's 30
   textures, packed as the house import packs them) and **maker** (up to 2.5 MB: the workshop with its overhead crane, saw-tooth roof, mezzanine and markings).
   Pictures a project packs as the app packs them stay packed – the light look's picture (~120 KB a project) too: a
   kept project must be what a user's file is, so its picture is the file's, not the code's of the day.

The lead also commits `format_<BASELINE_FORMAT>/` the day the baseline is set. The precheck
(`tools/ci_precheck.py`) fails a push whose `FORMAT` has no folder here or no chain step.

**The user's hand work** (task 0671a): `HAND_WORK` in the maker adds to a set's project what the tour's builds do
not make – keys changed by hand (crane), painted faces, a copy and a removed part (copies), a smaller crane, a saw-tooth roof, a mezzanine and floor markings (maker)
… – with the app's own calls. A choice stored as JSON text is marked `"json": true` in `fields.json`;
`tests/test_compat_projects.py` fails when no kept project holds one that is not empty (the guard sees only the
string, so a change inside it would pass every other test).

**`fields.json`** (task 0416a) is not a format folder: it is the checked format list – every setting a project stores
and every `fr_` key the code writes, marked choice / derived / stamp / name, with the enum numbers and defaults frozen
(`fresing_render/core/compat_fields.py`, `tests/test_compat_fields.py`). A new field: `~/venv/bin/python
tools/compat_fields.py --record`, then mark the new lines (they come in as `guess:<kind>`).
