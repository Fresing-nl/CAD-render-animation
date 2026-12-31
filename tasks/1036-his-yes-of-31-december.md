# 1036 – His yes of 31 December brought in (lead, 31 Dec, 18:00)

**Why:** the owner said OK to twenty finished tasks that waited for his look, some since 24 December. `main` has moved under them: each clashes in a few files. One chat a lot joins them, tests once, and they land together. The old chats of these tasks do nothing more.
**Who:** second AI, one chat a lot, side by side · **Model:** GPT-6.3 Astra · High (d: Medium) · every push `[skip ci]`, only the last one `[full run]` instead · do not queue: the lead does, with `--also`

| Lot | What | Branch | Starts |
| --- | --- | --- | --- |
| **a** | Railways: 0904h, 0905c1, 0905c2, 0905e2 | `task/1036a-railways` | **now**, from `main` |
| **b** | Truck bodies, fire trucks, truck cranes, buses: 0893b, 0894d, 0897a, 0888g | `task/1036b-bodies-and-cranes` | 1019c is green; from its branch, or from `main` when it has landed |
| **c** | Driving: 0847d, 0847f, 0922c, 0884j | `task/1036c-driving` | **now**, from `main` |
| **d** | Two single ones: 0891d, 0843c | `task/1036d-platforms-and-ships` | **now**, from `main` |
| **e** | Close-up, wear, light: 0918, 0921a, 0825c, 0855b, 0860c, 0860d | `task/1036e-close-up-and-wear` | **now**, from `main` |
| **f** | Workshops, sites, yards: 0639b, 0820c, 0860h | `task/1036f-workshops-and-yards` | **now**, from `main` |
| **g** | The houses’ five parts: 1018w1 – w5 | `task/1036g-houses-in-one` | his OK on them, 1018x on `main` |

## Rules for all lots

1. `git fetch --unshallow origin main` first. The tasks' branches are merged into yours, **never pushed to**. One merge at a time, **in the order given**; before the first `python3 tools/merge_train.py --install-driver`, after each `--settle`, then the task's own tests, then a commit.
2. Both sides of a conflict stay unless the lot says otherwise. What one side meant is read in its report, not guessed. Look also for what git joins without a word: a function `main` has renamed or given a new argument, a list that now finds its entries by itself, a second copy of a row.
3. **`main` is newer than all of these.** Where `main` has since made the same thing better, `main`'s stays and the task's goes on top of it. Say which.
4. Nothing new is built here. His remarks on them are tasks of their own (`tasks/1037-his-remarks-of-31-december.md`). A fault you find while joining is mended with a test that failed before.
5. Each task keeps its `changes/<task>.md` (missing: write it from its report, two or three plain lines), its `"next"` stamps, and gets its own row under Done.
6. **Every test file these branches bring needs a recorded time**, or the full run stops in its first two minutes (it did so for three chats today): `python3 tools/ci_status.py --time <files>`, then `python3 tools/ci_precheck.py` until it is quiet.
7. **One `[full run]`**, a second one only after a red one. **One task that will not fit within about an hour:** leave it out, say why in the report's first line, go on.
8. Report here, under "Reports": one line for each clash and how it was settled, and what stayed out. End with "READY FOR THE LEAD: 1036<lot>".

## a – Railways

`claude/fervent-wright-qa0m6c` (0904h), `claude/gifted-gates-abjfkh` (0905c1), `claude/epic-sagan-cjqipb` (0905c2), `claude/gracious-clarke-k68n2l` (0905e2). The first two go in without a clash; 0905c2 meets `blender/vehicles.py`; 0905e2 nine files, `blender/rails.py` the only hard one.
**Try at the end, in the app:** each locomotive with five kinds of wagon on a track of three countries of 0904h, over a turnout and round its tightest bend, by 0905e2's three clicks: wheels on the rail, couplings together, no wagon in another.

## b – Bodies, fire trucks, truck cranes, buses

`claude/bold-archimedes-en66t2` (0893b), `claude/trusting-allen-i0tsx8` (0894d), `claude/awesome-mendel-hne0yk` (0897a), `claude/keen-sagan-d7uyk8` (0888g).
- 0893b: four body files (`beverage`, `curtain`, `livestock`, `reefer`): 0893b's drawing, with what `main` and 1019c changed in the calls.
- 0897a is six days old: `truck_frame.py`, `truck_space.py`, `van_frame.py`, `van_space.py`: `main`'s and 1019c's frames stay, the crane asks them for its room.
- **0888g was sent back by the train:** with it `tests/test_wheels_rail_fits.py::test_fits[bus-10231-GAS PIPE]` is red, without it green. Its new buses change which bus number 10231 is, so find out first whether that bus really does not fit (then the bus or the guard is mended) or only the number now names another one (then the test names the bus it means, and that bus is tested).

## c – Driving

`claude/loving-turing-21cwm4` (0847d), `claude/wizardly-euler-syo9k8` (0847f), `claude/elegant-planck-vcp4ec` (0922c), `claude/laughing-bell-q8tga1` (0884j).
- 0847d meets `core/roads.py`, `core/terrain.py`, `blender/maker_roads.py`: `main`'s roads and ground have grown a lot since (1015a, 1020b, c, j); bumps, potholes and ruts lie on top of them, off for a road that exists.
- 0847f: the four built-in crane files (`AT-*.step.gz`) are made again from the joined code, never picked from one side; check that no part's name changed.
- **0922c: his word is "OK, this should be well optimized".** Measure a frame of the tracked test machine on flat ground, on rough ground, and with six machines, before and after, on the same machine. The end wheel is worked out only where the ground under the track changed; aim: at most 5 % more than a track without the tensioner. Over it: say what costs it and mend it here.
- 0884j waited for two of the trailer bodies 0884e – h. See which of its moves have their trailer on `main` (none of e – h had landed on 31 Dec: fewer than two, then leave 0884j out and say so); the moves without one stay out of the list the user sees, by asking what is there, not by a fixed list.

## d – Platforms and ships

`claude/amazing-newton-jpvler` (0891d, telehandlers and lifting platforms: three files clash), then `claude/blissful-hopper-xg6u6f` (0843c, ready manoeuvres: eight files, mostly lists). 0843c and 1026d both add to the tour set `drive_sea.py`: keep to your own stop, 1026d comes in after or before you without a loss. Try 0843c's four manoeuvres once with `main`'s sea.

## e – Close-up, wear, light

In this order: `claude/loving-feynman-r6oiq5` (0918, the rule the others follow), `claude/wonderful-ride-xpsg1d` (0921a), `claude/great-newton-7e487b` (0825c), `claude/gifted-brown-dk1c5w` (0860c), `claude/charming-keller-8yllx6` (0860d), `claude/zealous-franklin-uxtsb9` (0855b).
- 0825c, 0860c and 0860d were drawn **clean** and wait for 0921a's numbers (`tasks/0921/WEAR-API.md`): connect them here. At 0 nothing of wear may be left; at "Used" they look as in the pictures he said OK to.
- `main` has its own newer switch between simple and detailed in several places (vehicles, buildings): 0918's switch and theirs must not be two answers to one question. Say how they stand to each other.
- `blender/render.py`, `queue.py`, `clip_file.py`: the edge light (0855b) and the Close-up switch must also hold for Render image, the queue and the server.
- **Two faults he saw in 0860d go right at once, here:** the **pallet truck** does not look like a real one (look up three makers' side views: two forks with rollers near their tips, the tiller on its steering wheel pair, the pump at its foot, the fork's height 85 – 200 mm), and the **mouse's cable** ends in the middle of the desk: every cable in that set ends in a thing, a socket or behind the desk's edge. Look at the other 0860d things for the same: anything that is held by nothing or leads to nothing.

## f – Workshops, sites, yards

`claude/cad-render-task-0639b-sbjjkm` (0639b), `claude/modest-mayer-sp1me1` (0820c), `claude/cool-cray-35l3tm` (0860h).
- 0820c has two red tests of its own (`tasks/answers/2026-12-30.md`, "Night"); mend them first. Its numbers (1, 20 and 200 buildings) are measured again after the merge: `main` has new buildings since.
- 0860h: the first yard in a project took twice the time: measure it again, nothing more here.

## g – The houses' five parts

`task/1018w1-windows-doors`, `task/1018w2-roofs`, `task/1018w3-walls-steps-fences`, `task/1018w4-shops-awnings-terraces`, `task/1018w5-looks`, onto `main` with 1018x. None changes what a user sees yet: `--no-version`.
- They were made apart from the same start. Look where two change the same choice list, the same piece or the same drawing; every new kind keeps its number; a stored house keeps its pieces and looks as before (test over the 45 kept houses of 1018u).
- **1018x plans neighbours apart and did not know the new kinds:** count its five walks again. Most of what was left alike (windows on the plain street above all) must go now; what is left stands in the report by cause.
- Together they may cost no more than 1.15 x of 1018u's street of 40 houses in triangles, memory and time at Normal; Close-up is measured. One page with the six streets, all parts on, before and after.

## Reports

### d – Platforms and ships · 31 December 2026

Both included on `task/1036d-platforms-and-ships`. First 0891d (`56debfab6`), then 0843c (`2cab72bad`), from main `2222be5e6`. The lead can take 1036d with `--also 0891d,0843c`. No queue or merge to main here.

**Clashes**
- 0891d · `vehicle_rig.py` lists and checks both main's parts hung on an axle and the machine's steering rack.
- `machine_parts/places.py` keeps main's version 3 closed cab and adds the telehandler cabin and canopy with their own limits.
- `modular.py` keeps main's Full level and sharing rules. Its triangle limit now accepts a function of the piece's values too.
- `test_machine_tools.py` keeps main's forklift group. The two new files call the shared checks on the other machines only. The broom and plough ground check runs once.
- 0843c · `TASKS.md` keeps main's newer ship and wake rows. The three tasks here each have one Done row.
- `tour_sets/drive_sea.py` keeps both released stops intact and adds just the manoeuvres set and stop. No 1026d edits.
- `pccheck/lines/scene.py` keeps the released ship check and adds the manoeuvres check with its own “next”.
- `compat/fields.json` keeps main's road fields and adds the derived tow-line key.
- `pccheck_dump_0585d1.json` rebuilt with both ship checks.
- `tour_dump_0585d3.json` rebuilt with both sets.
- `steps_0585g/dump.json.gz` keeps main's snapshot. Settlement flagged 11 unrelated crane curves. Rebuilding the two crane sets on the unmodified main code reproduced all 11 local differences exactly.

**Checks** · 1,650 passed across 39 machine files, plus a focused run of 51 rig and fork checks. All 55 ship tests and five tour checks passed. With main's sea and Blender 5.2.3 as a module the workboat came alongside, pushed on a pile, turned, held place and towed a barge. The PC check measured 4.04 cm to the quay and a 178° turn. The guide built with one manoeuvres anchor. Local precheck passed, with releases unavailable.

**Timing and limits** · Ran `ci_status.py --time`. Kept main's recorded times and the 35 new machine times from 0891d. Added both new ship test times. The standalone Blender 5.2.3 download returned 403. For the window test I used Blender 4.3.2 under Xvfb with local registration and property compatibility changes outside the repository. The default cube blocked the path on the first attempt. Starting empty as in the app gave 11/11 in 153 s, used for planning. That older Blender lacks the point shader for the path overlay. The packaged app, overlay and Windows remain for GitHub. One final full run requested. This workspace has no Actions result access.

**Scope** · Nothing left out of either approved branch. The machine library retains its original visibility settings pending the machine page. No 1037 work. No subagents. The brief specified GPT-6.3 Astra · Medium. The session identifies itself as GPT-6 Codex and does not expose the effort setting. Medium fits this integration.

READY FOR THE LEAD: 1036d
