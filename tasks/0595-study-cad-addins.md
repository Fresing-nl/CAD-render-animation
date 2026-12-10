# 0595 – Study: CAD add-ins – joints and constraints straight from the CAD program, "Send to Fresing Render" and "Update the Fresing Render model" buttons (findings only)

**Who:** worker · **Status:** done – findings (10 Dec); waits for the owner's picks · **Branch:** the session's
**Started by:** lead, 10 Dec 2026 (owner 18:43: "look further into getting constraints and joints from CAD drawing
software through an add-on or such, and how that would affect performance; with this add-on a direct export to Fresing
Render from the CAD app and a button Update Fresing Render model") · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0595-study-cad-addins.md`, `tasks/0595/`,
`tasks/0595_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim,
no app code on `main`.
**Not:** building it; any customer, employer or client model; the Fresing 400; copying code from other add-ins or
exporters (read for facts only, licences named); other vendors' product names in the app, guide, site or pictures –
**in this study's notes they are fine** (an add-in must name its host program: say in the report where that name may
appear and where not, "not legal advice").
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

The owner works in his CAD program every day. Today a model reaches the app as a STEP (import, or ToolBox's hand-over
– tasks 0217 / 0472) and loses every constraint and joint; 0590 finds joints from shapes afterwards. An add-in inside the
CAD program could send the model **with its joints** in one click and later **update** it in place. This study says
what that takes per CAD program, what it costs in time on big assemblies, and what the owner must decide.

## What exists (read only what you need)

- **Study 0104** (`tasks/0104-inventor-constraints-study.md`, `tools/inventor/`): an iLogic rule + a Fusion script that
  write `<STEP>.fresing.json` (format v1) next to the STEP; the app works out free motions from the constraints'
  geometry (null space of constraint rows, `tools/inventor/prototype/motion_plan.py`; Inventor's own DOF only as a
  check); **reviewed but never run in Inventor** (the owner never got to it – it is on his to-do list); ~5 s for 3,000
  parts measured on a prototype.
- **0590** auto joints (shapes + names, fallback when there is no add-in); **0345** model update keeps unchanged
  parts' objects (`reimport.py`); **0341** import speed options; **0468 / 0488** big models – an action touches only its
  own chain; **ToolBox** hand-over (`core/toolbox.py`, `Fresing-nl/toolbox-format` v0.2 – a job folder in the
  receiver's inbox; ToolBox 0.4.0 already sends STEP jobs); **0465**'s 100k test ship generator.

## Do

1. **Per CAD program** – the owner's two first (**Autodesk Inventor Professional 2027**, his main tool, standalone
   licence; **Autodesk Fusion**), then a short table for SolidWorks, Solid Edge, Creo, Onshape (cloud – a different
   route). **Testing (owner 18:4x):** he can test only Inventor and Fusion himself; for SolidWorks / Onshape say what an
   outside tester (e.g. a student on a school licence) could check and whether that licence's terms allow testing a
   commercial add-in (read the terms, "not legal advice"), and what a short paid / trial period near the release would
   cost. Per program: add-in technology (Inventor .NET add-in vs iLogic; Fusion Python / C++ add-in), what its API gives for
   joints / constraints / limits / drive settings / positional representations, the add-in's own ribbon buttons, how
   it is installed and updated (an app store, a signed installer, the app's own installer adding it), licences and
   terms of the stores – read at the source and dated.
2. **What travels:** the STEP (or a faster route – the CAD program's own tessellation as mesh + part ids, compared
   with STEP on import time and look; painted / bare faces must survive – 0340), the joints file (0104's v1 or a v2),
   stable part ids across saves (the key for **Update**: which part is new / changed / moved / gone, renames), via the
   ToolBox folder or directly into a running app (a local socket vs a job folder – safety: never a file outside the
   inbox, as `core/toolbox.py` today).
3. **"Update the Fresing Render model":** only changed parts re-sent and re-imported (0345's path), joints the user
   edited in the app kept (0104 question 5), the project's looks / steps / cameras untouched; what happens to a step
   whose joint vanished.
4. **Performance, measured:** on invented assemblies of ~1k, ~10k, ~100k parts (0465's generator): export time in the
   CAD program (estimated from the API's per-call cost where Windows / the CAD program is not here – say so), file
   sizes, the app's import + joint making, an update of 1 % of the parts. Compare: add-in joints vs 0590's finder vs
   none. **Only the owner's PC has Inventor / Fusion:** write a ≤ 30-min check list for him (the 0104 rule first, it
   exists) and say which numbers it decides.
5. **Report:** In short (plain words), per program table, the data route, the update design, measured numbers, cost in
   worker tasks cut as study 0585 says (API piece first; Windows-only pieces named; who tests them), **Choices for the
   owner** (≤ 5, ★ each – e.g. which program first, add-in vs rule, the route into the app, its licence (MIT like
   Fresing Viewer / toolbox-format, or GPL), store or own installer) as a pick page `tasks/0595_page/index.html` (one
   offline file, Copy bar), "For the lead" (shared files: `reimport.py`, `toolbox.py`, `joints.py`, `props.py`,
   saved fields).

## Done when

- [x] report + pick page as above; numbers measured on the invented models (machine named); the owner's check list
- [x] TASKS.md: this row "done – findings" / "waits for the owner's picks"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 10 Dec 2026, branch `claude/ecstatic-wright-5r6t83` (findings only –
nothing of the app changed). Machine for every number: the 4-core web machine (Intel Xeon, 16 GB, Linux, no graphics
card), app `main` at 0.2.449, Normal quality. **No Inventor, Fusion or Windows here:** every CAD-side number is an
estimate and says so.

### In short

- **It can be done, and most of the app side exists.** The 0104 rule and Fusion script already read constraints and
  joints into a side file; the app's planner turns them into joints; the model update (0345) keeps unchanged parts;
  ToolBox (0217 / 0472) already hands jobs into the app safely. What is missing is the **add-in itself** (two ribbon
  buttons), a **faster update route** and a planner that scales.
- **Where the time goes on a big model, measured:** an update today re-reads the **whole STEP**. On the 100k test ship
  (98,940 parts, 379 MB STEP) with 1 % changed, reading the new revision took **119 s, of which 109 s is only parsing
  the file** – the meshes of 7,617 of 7,647 part shapes were taken from the old revision. On the CAD side the add-in
  must also write that 379 MB STEP again, which users report takes many minutes to over an hour on big assemblies
  (unconfirmed). **An Update that sends only the changed parts avoids both.**
- **Matching parts is not the problem:** pairing old and new parts takes 1.5 s at 100k (0.07 s at 11k). Stable ids
  from the add-in make the update **right** (renames, replaced parts, identical copies), not faster.
- **The 0104 planner does not scale yet:** 3.0 s for ~1k parts, **253 s** for ~11k as written (a search over every
  constraint for every part). With indexes (prototype here, same joints and notes) it is **1.5 s at 1k and 19.6 s at
  11k**; at 100k it still took **over 25 min** (stopped) – one more search over every pair of a level remains. The real task
  must make it fast (target: under 30 s at 100k, done per level in parallel).
- **The joints file is big but packs well:** 208 MB of JSON for 100k parts, **5.1 MB zipped** (2.1 MB → 0.06 MB at
  1k). It goes in the job zipped.
- **Recommended order:** Inventor first (your daily tool), **start with the existing rule** (no install, tests the
  reading on your PC now), then a .NET add-in with the two buttons; the hand-over through the **ToolBox folder**; Update
  sends **the part list with places + only the changed parts as small STEP files**; the add-in under **MIT**, installed
  by Fresing Render's own installer. Fusion second (same app side, a Python add-in). SolidWorks / Onshape later and only
  with a paid trial: no free or student licence allows testing a company's add-in.
- **What only your PC can tell:** whether the rule reads your constraints right (0104's open points), how long Inventor
  takes to walk and export a big assembly, and whether occurrence names survive a rename / replace. The check list
  below takes about 30 minutes.

### 1. Per CAD program

Sources: `tasks/0595/sources_autodesk.md`, `tasks/0595/sources_others.md` (URL + date for every fact). **Vendor sites
did not open from this machine** (help.autodesk.com, solidworks.com, onshape.com, ptc.com refused), so every fact is
from search summaries of the named pages – treat each as **unconfirmed until read**; licence and terms points are not
legal advice.

| | **Autodesk Inventor Professional 2027** | **Autodesk Fusion** |
| --- | --- | --- |
| Add-in kind | .NET add-in (`ApplicationAddInServer` + a `.addin` file); Inventor 2025 moved to .NET 8, **2027 to .NET 10** (built with Visual Studio 2026); runs **inside** Inventor | Python (or C++) add-in: a folder with a `.py` + a `.manifest` (`runOnStartup`); runs inside Fusion |
| Or a rule | **iLogic external rule** – exists (0104, `tools/inventor/FresingMotionExport.iLogicVb`); since 2023 a user can put an external rule on the ribbon by hand (Customize User Commands); a rule cannot add its own button | the 0104 script (`tools/inventor/fusion/`) run from Scripts and Add-Ins |
| Joints / constraints | constraints (Mate, Flush, Angle, Insert …, limits), assembly joints, `GetDegreesOfFreedom` (0104); drive settings `DriveSettings.StartValue / EndValue`; `ActivePositionalRepresentation`; model states (`ActiveModelState`) | `Joint`, `AsBuiltJoint`, `jointMotion`, limits, rigid groups (0104) |
| Its own buttons | `ControlDefinitions.AddButtonDefinition` on a ribbon tab of its own | a command in the Add-Ins panel (Autodesk asks add-ins not to make their own panel) |
| Install | per user, no admin: the `.addin` file in `%APPDATA%\Autodesk\Inventor 2027\Addins\` (or all users: `C:\ProgramData\Autodesk\Inventor Addins\`) – documented up to 2022, to confirm for 2027; Inventor shows a warning for an **unsigned** add-in (a code-signing certificate avoids it) | the add-in folder in `%APPDATA%\Autodesk\Autodesk Fusion 360\API\AddIns\` or an ApplicationPlugins bundle; no admin |
| Store | Autodesk App Store: commission **0 % today** (Autodesk may change it), review ~1–3 weeks per version, Autodesk may refuse or remove; the store installer needs admin rights | the same store; installing without it works |
| Speed of the API | **in-process 2.4 µs per call, out-of-process 0.75 ms** (Autodesk's own blog: 100,000 calls 0.24 s vs 74.8 s) → the add-in or rule must run inside Inventor, never as a separate program | the API runs on Fusion's main thread; Fusion users report slowdowns from ~2,000 parts |
| Meshes | `GetExistingFacets` (the display mesh, fast, single precision) or `CalculateFacets` (any tolerance); `Face.Appearance` per face; native glTF export since 2023 | `meshManager.displayMeshes` (fast) or `TriangleMeshCalculator`; Export Manager: STEP, OBJ, STL, USD |
| Ids for Update | occurrences have **no id**; **reference keys** (`GetReferenceKey` / `BindKeyToObject`) are the documented handle – whether they survive a rename / replace / pattern change is not documented (owner's check, step 5); `DatabaseRevisionId` per part document changes with its geometry; events `OnOccurrenceChange`, `OnNewOccurrence`, `OnDelete` | `entityToken` + `findEntityByToken` (compare the found objects, not the strings; an old defect mixed tokens up); `DataFile.versionNumber` |
| Testing | **you** (standalone licence) | **you**; Personal Use is non-commercial work only but keeps the API |
| Existing products | KeyShot's LiveLinking (Fusion): materials and places on update, **no joints**; Unreal Datasmith reads Inventor files (no joints); no Omniverse connector for either – **none carries the constraints** | same |

| | **SolidWorks** | **Solid Edge** | **Creo** | **Onshape** (cloud) |
| --- | --- | --- | --- | --- |
| Technology | .NET / COM add-in (`SwAddin`), ribbon `CommandManager` | COM add-in | J-Link / "OTK Java Free" (no licence) or Creo TOOLKIT (paid extra for the developer) | **no local add-in**: REST API (API keys / OAuth) – the app itself would fetch the assembly |
| Mates / joints | `GetMates` (IMate2), limit mates (`MinimumVariation / MaximumVariation`) | `Relations3d` (axial, planar …); limits not found | placement constraints; mechanism connections (pin, slider) **not found** in the API | mate types (revolute, slider, cylindrical, planar, ball, fastened) in the assembly API; limit fields to confirm |
| Stable ids | `GetPersistReference3` (a forum report: broke after Save As) | not found | not found | part ids fixed per version + an id-translation call between versions – a good fit for Update |
| Install | **HKLM** registry key → one install **with admin rights** | registration (HKCU / HKLM not found) | an "unlocked" app; end users need no TOOLKIT licence | none (the app calls the API); **API calls capped**: Free / Standard 2,500 a user a year (App Store apps exempt) |
| Free / student licence allows testing a company's add-in? | **No**: education "not for commercial use"; 3DEXPERIENCE "for Makers" blocks third-party add-ins | **No** (Community Edition not for commercial purposes) | **No** (Student Edition personal use, cannot open commercial files) | Free plan: non-commercial, all documents public; **a developer licence is free on request** |
| Cheapest paid route near a release | reseller desktop trial 7–30 days; 3DEXPERIENCE SOLIDWORKS Standard US$846 a quarter (list; whether it loads COM add-ins is unconfirmed) | 45-day trial (length unconfirmed); month-to-month, first month US$1 | 14-day trial; ~US$3,190 a year | free developer licence; Standard US$1,500 a year |

**An outside tester (a student):** none of the school licences allows testing a commercial add-in (the clauses are in
the sources files – not legal advice). What a tester **could** do on a paid trial: install the add-in, press Send on a
small assembly with a hinge, a slide and a cylinder (the 0104 test assembly rebuilt there), press Update after a change,
and send back the job folder. About 2–3 hours of their time per program. Cheapest clean route: **Onshape's free
developer licence** (no cost, but the work is a different route: an API client inside the app, not an add-in), then
**SolidWorks: one paid quarter (~US$850) or a reseller trial**, timed right before its release.

**Product names** (not legal advice): an add-in must name its host – "for Autodesk Inventor", "for Autodesk Fusion" –
in its own files, its folder, its ribbon tab's tooltip and a store listing; that is nominative use of a trademark,
common for add-ins, with the line "Autodesk, Inventor and Fusion are trademarks of Autodesk, Inc." in the add-in's
readme. Keep them **out of** the app's own window texts, the landing page and pictures (the brief's rule): the app says
"your CAD program's add-in", and only the guide's install section may say which programs it works with – the lead or
owner decides that one sentence.

### 2. What travels

| Route | Import (first Send) | Update (1 % changed) | Looks / faces | What the app needs that it gives | Verdict |
| --- | --- | --- | --- | --- | --- |
| **STEP + joints file** (0104) | the app's proven importer | the whole STEP again: CAD export (minutes – hour, unconfirmed) + 119 s reading at 100k | paint by part and face as 0340 handles it | exact round-face axes (`fr_axes`, used by hover, joints, auto joints) | ★ for the **first Send** |
| **Tree + changed parts as small STEP files** (new) | – | only the changed part documents exported (each one a small STEP, seconds), the tree with places and ids as JSON; the app reuses every other mesh | the same as STEP | the same | ★ for **Update** |
| **CAD meshes + tree** (display facets) | file 112 MB at 100k (as the app's cache: meshes 71 MB + tree 41 MB) read in **1.9 s** instead of 139 s; 11k: 28 MB in 0.43 s vs 22.6 s | only changed meshes | per-face appearances must be read face by face (slow in Inventor, unconfirmed) | **no exact axes** unless the add-in also writes each round face's axis – a second importer to keep right | later, only if STEP export proves too slow on your PC |

Hand-over, compared:
- **The ToolBox job folder** (★): exists, works when the app is closed (the job waits), the app already brings itself
  forward for a job (0472), and its rules (`core/toolbox.py`: names checked, sizes checked, never a file outside the job
  folder, no links followed) are the safety we want. A job may carry up to 100 files: the STEP (or the part STEPs), the
  joints file zipped, a small `cad.json` (ids, what changed). Needs a new action `update-cad` and a new type for the
  joints file – a minor change of `Fresing-nl/toolbox-format` (its own task, both leads review).
- **A local socket to the running app:** saves a second at most, but opens a port on the PC (firewall prompts on
  company PCs, anything on the PC could talk to it) and needs the app to be running. Not worth it.

**Stable part ids:** the add-in stamps each occurrence once with its own id (an Inventor attribute set
`Fresing / id`, a GUID; Fusion an attribute too) and keeps it through saves; a copied or new occurrence gets a new one.
The id travels in the tree, and the importer stores it per part (`fr_cad_id`). Then Update knows **exactly**: new (an
unknown id), gone (an id not sent), moved (same id, other place), changed shape (its part document's
`DatabaseRevisionId` changed), renamed (same id, new name) – no guessing by names and places. The STEP path stays as it
is for files without ids (a customer's STEP).

### 3. "Update the Fresing Render model"

1. **In the CAD program:** the add-in compares with what it sent last (a small file next to the assembly: id → part
   document + revision id + place): it sends the whole tree with places (always – cheap), STEP files only for part
   documents whose revision id changed, and the joints file (zipped).
2. **In the app:** a new revision cache is put together from the old cache (unchanged meshes) + the part STEPs read by
   the importer (only those), then 0345's update runs with pairs **by id** (names and places only as the fallback).
3. **Kept untouched:** looks, steps, cameras, labels, decals – already true for kept parts (0345).
4. **Joints:** each joint made from the file keeps a key (its moving and its base occurrence ids) and the values it was
   made with. Inventor changed it and you did not → updated; you changed it in the app → **yours kept**, one line in the
   report (0104 question 5, suggested default); new in the file → added; gone from the file → **kept, marked "no longer
   in Inventor"** in the report (never deleted silently).
5. **A step whose joint vanished:** the step stays and shows its usual "joint missing" state (as after a manual joint
   delete today); the report lists it with the step's name.

Expected effect at 100k, 1 % changed (estimate from the measured parts): CAD side seconds instead of a whole STEP
export; app reading ~5 s (the 30 changed shapes; 4.7 s meshing measured) instead of 119 s; Blender's part unchanged
for now (0345: ~248 s at 100k – deleting old objects, taking the tree apart, kept properties; its own open point).

### 4. Measured

Models: 0465's invented ship generator (`ship_scene.py` on its branch) at three sizes, revision A and B (~1 % of the
parts changed under the same names). The joints file is **invented** by `tasks/0595/gen_sidefile.py` the way a typical
assembly is built (first child grounded, other parts held by three Flush constraints, fasteners by an Insert, the
ship's 10–12 moving joints as Inventor joints with limits). Raw numbers: `tasks/0595/results/`.

| | ~1k | ~11k | ~100k |
| --- | --- | --- | --- |
| Parts placed / part shapes | 947 / 69 | 10,635 / 2,133 | 98,940 / 7,635 |
| STEP size MB (written by OpenCascade, s) – **not** Inventor's export time | 2.6 (2.4 s) | 89.7 (24.2 s) | 379 (94.2 s) |
| Import, reader (parse + structure / meshes / total s) | 0.9 / 1.6 / 2.6 | 16.4 / 5.2 / 22.6 | 110.5 / 23.2 / 138.9 |
| Import, Blender build from the cache (s, 0465 on 0.2.300) | 2.7 | 6.0 | 134 |
| **Update A→B, reader** (shapes reused / total s) | 67 of 69 / 1.2 | 2,124 of 2,145 / 18.5 | 7,617 of 7,647 / **119.1** (parse + structure 109.2) |
| Update A→B, Blender's part (0345 on 0.2.341) | – | 12.8 | 248 |
| Mesh-file stand-in (the app's cache) MB / read s | 7.0 / 0.03 | 28 / 0.43 | 112 / 1.85 |
| Joints file: occurrences / constraints + joints | 1,226 / 2,624 | 11,303 / 31,156 | 101,779 / 278,423 |
| Joints file MB / zipped MB | 2.1 / 0.06 | 22.6 / 0.59 | 208 / 5.1 |
| **Plan, 0104 prototype as written** (s) | 3.0 | 253 (12 joints, 723 notes) | not run (quadratic) |
| **Plan, with indexes** (s; same joints and notes) | 1.5 | 19.6 | > 1,500 (stopped after 25 min) |
| Matching old ↔ new parts (s) / by id (s) | – | 0.07 / 0.005 | 1.52 / 0.08 |
| 0590's finder, no add-in (s; 0.6 s per 1,000 parts measured there) | ~0.6 | 6–7 (measured on the 11k stress model) | ~60 (estimate) |

**Add-in joints vs 0590's finder vs none:** with the add-in the joints are **exact and complete** (what you drew
moves); the finder needs no add-in and works on a customer's STEP but found 36–40 of 43 joints on test models and 0 of 8
on the stress model; none = clicking each joint as today. They are complementary: add-in for your own models, finder
for customers'.

**CAD side, estimated** (no Inventor here): the rule walks each occurrence with ~40 API calls and each constraint with
~50–60 (geometry through proxies). In-process at 2.4 µs a call: **~0.1 s at 1k, ~1–2 s at 11k, ~10 s + ~40 s at 100k**
(occurrences + 278k constraints) – plus `GetDegreesOfFreedom` per constrained part, whose cost is unknown (a solver
call; if it takes 1 ms that is +100 s at 100k: make it a check on a sample of parts above ~5,000). Out of process the
same would take 300 x longer (hours at 100k): never. Opening the assembly fully is the real cost: ~3 GB of memory per
10,000 parts reported (100k: beyond most PCs, fine on your 47 GB only if it scales linearly – unknown); Express mode
opens 3–5 x faster, but whether constraints can be read in it is not documented (check list step 6).

### 5. Cost in worker tasks (cut as study 0585 says: an API piece first)

| # | Piece | Files (new unless said) | Needs | Model · effort | Windows-only / who tests |
| --- | --- | --- | --- | --- | --- |
| **CA0** | **The CAD link API**: the side-file format v2 (v1 + ids, part revisions, "what changed", zipped), reader + checks; `core/cad_motion.py` = the 0104 planner made fast (indexes, vectorised rows, levels in parallel; target < 30 s at 100k) with tests from invented files at 1k / 11k / 100k | `core/cad_link.py`, `core/cad_motion.py`, tests, `tools/make_test_cad_motion.py` | – | Opus · High | no; CI |
| CA1 | **Joints from the CAD file** in the app: at import / from a job, a result list in 4 Motion (joints, cylinders, couplings, left out, checks), joints keyed for the update; PC-check line, tour stop, function entry, guide section | `blender/cad_joints.py`, `ops_cad_joints.py`, `ui_cad_joints.py`; additive: `ui_motion.py`, `core/places.py`, `core/functions.py`, `tour.py`, `pccheck/checks.py`, guide | CA0 | Opus · High | no; CI + you on the 0104 test assembly |
| CA2 | **ToolBox actions** `import-cad` / `update-cad` (a job with STEP or part STEPs + the joints file + `cad.json`); first a **toolbox-format minor version** (new type, its own task in that repository, both leads review) | `core/toolbox.py` (additive: `ACTIONS`), `blender/toolbox_inbox.py` (additive) | CA0 | Sonnet · Medium | no; CI |
| CA3 | **Update from changed parts**: the importer puts a new revision together from the old cache + part STEPs (`step_reader.py --reuse` grows a "parts" mode; `CACHE_VERSION` raised if the cache changes), `fr_cad_id` stored per part, 0345's pairing by id first | `importer/step_reader.py`, `blender/reimport.py`, `build.py` – **shared, a full run**; a saved field `fr_cad_id` (`fields.json`) | CA0, CA2 | Opus · High | no; CI (measure at 100k) |
| CA4 | **Inventor add-in** (.NET 10): the two buttons on its own ribbon tab, the 0104 rule's reading ported, ids as attributes, "what changed" by revision ids, writes the ToolBox job; compiled without Autodesk's interop file (late binding) so GitHub can build it | `tools/cad_addins/inventor/` (or its own repository) | CA0 (format), CA2 (job) | Opus · High | **yes** – an independent review + **you** |
| CA5 | **Fusion add-in** (Python): the same two buttons from the 0104 script | `tools/cad_addins/fusion/` | CA0, CA2 | Sonnet · High | **yes** – review + **you** |
| CA6 | **Install them**: Fresing Render's installer copies the add-ins per user (no admin) when Inventor / Fusion is found; Uninstall takes them away; a code-signing question for Inventor's warning | `installer/*.ps1`, `fresing_render/installer_files/` – shared | CA4, CA5 | Opus · Medium | **yes** – review + Windows CI install part |

Order: **owner's check list first** (it settles the rule's reading and the open points) → CA0 → CA1 ∥ CA2 ∥ CA4 → CA3
∥ CA5 → CA6. About 7 pieces, ~8–11 worker-days; CA0–CA2 alone give "Send" with joints through the rule today.

### The owner's check list (≤ 30 minutes, on your PC – never a client's model or the Fresing 400)

1. **(5 min) The 0104 rule on the test assembly.** Build the small hinge / slide / cylinder assembly of
   `tools/inventor/README.md` (or use one of your own cleared assemblies) and run the rule as the README says. Send the
   `.fresing.json` and any message. *Decides:* whether the rule reads right (0104's open points a–e); if not, a short
   fix task before anything else.
2. **(10 min) The rule on your biggest own (non-client) assembly.** Note the part count (bottom right in Inventor), and
   time the rule with your phone's stopwatch from clicking Run to the "done" message. Send the time and the file's
   size. *Decides:* the estimate above (µs per part) and whether `GetDegreesOfFreedom` must become a sample.
3. **(5 min) Same assembly: File > Export > CAD Format > STEP**, time it; then **File > Export > glTF**, time it. Send
   both times and sizes. *Decides:* whether Update must avoid the whole-STEP export (★ route) and whether a mesh route
   is ever worth it.
4. **(5 min) Fusion:** a small design with two joints, run the 0104 Fusion script (README), send the file. *Decides:*
   whether Fusion can follow Inventor with the same app side.
5. **(3 min) Ids:** in the test assembly, rename one occurrence in the browser, replace one part (Replace Component),
   move one, save, run the rule again; send both files. *Decides:* whether names can serve as the id or the add-in must
   stamp its own.
6. **(2 min) Express mode:** open the big assembly in Express mode (Open > Options), run the rule. *Decides:* whether
   the add-in can read constraints without a full load (much faster opening).

### Choices for the owner

1. **Which program first?** ★ **Inventor first, Fusion second** (same app side, Fusion's add-in is small) / Fusion
   first (easier to change, smaller models) / both at once.
2. **Rule or add-in?** ★ **The existing rule now (you put it on your ribbon by hand), the .NET add-in with its two
   buttons once the rule's file is right** / straight to the add-in / the rule only, no add-in.
3. **The route into the app:** ★ **the ToolBox folder** (works when the app is closed, safety rules exist) / a direct
   connection to the running app / a file next to the STEP, imported by hand.
4. **What Update sends:** ★ **the part list with places + only the changed parts as small STEP files** / always the
   whole STEP (simplest; slow on big models) / the CAD program's own meshes (fastest; no exact round-face axes, a second
   importer).
5. **The add-in's licence and installer:** ★ **MIT, installed by Fresing Render's own installer** (per user, no admin;
   the Autodesk App Store later if you want reach – 0 % commission today) / GPL like the app (needs an extra permission
   for Autodesk's API – not legal advice) / the App Store only.

The pick page: `tasks/0595_page/index.html` (one offline file; the bar at the bottom copies the picks).

### For the lead

- **Shared files:** CA3 edits `importer/step_reader.py`, `blender/reimport.py`, `build.py` (full runs; the Import /
  model-update lane – after 0340-line tasks there are done); `fr_cad_id` is a new saved field (`fields.json`; before the
  baseline: no upgrade step). CA2 adds to `core/toolbox.py` / `toolbox_inbox.py` (additive) and needs a
  `toolbox-format` task first (both leads' review – House Planner's lead via the lead post). CA1 adds to `ui_motion.py`
  and the usual append files; **`joints.py`: no change** (`joints.create` in `joints._batch`, `set_follows`,
  `cylinders.create` as the 0104 prototype). `props.py`: a joint's "made from the CAD file" key is one block (a
  `PointerProperty` group added at its place) – additive. CA6 edits the installer files (`installer/` and the byte
  copy in `fresing_render/installer_files/`, `tests/test_installed_apps.py`).
- **Before CA0:** the owner's check list steps 1–3; without step 1 the format v2 builds on an untested reader.
- **Risks:** Inventor's API facts are from search summaries (vendor pages blocked here); reference keys / ids across
  rename and replace (step 5); Inventor's warning for unsigned add-ins (a code-signing certificate has a yearly cost –
  not checked here); .NET 8 vs .NET 10 builds for 2027 (sources disagree).
- **Product names:** keep "Inventor" / "Fusion" in the add-in package, its readme and the guide's install sentence
  only (section 1).
- **Prototype pieces for CA0:** `tasks/0595/fast_plan.py` (the indexes), `gen_sidefile.py` (invented files at any size)
  – read, do not copy as is. The remaining slow spot at 100k: `motion_plan._level` looks through every pair of a level
  for each pair when it searches cylinders (lines ~527–528) – index pairs by body.
- **Subagents:** two research agents (web search; Autodesk side; SolidWorks / Solid Edge / Creo / Onshape + licences).
  Both could not open vendor pages; every fact is marked in the sources files. No code review agent (no app code).
- Runs: none (findings only, `[skip ci]` pushes). Leftover branch: `claude/ecstatic-wright-5r6t83` (only the task
  files).
