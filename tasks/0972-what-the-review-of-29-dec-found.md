# 0972 – 0975 – What the large review of 29 December found, mended; and the next review

**Started by:** lead, 29 Dec 2026, from `tasks/0970/a`, `b` and `c/REVIEW-2nd.md`. The numbers below are the findings' numbers there; steps, files and lines stand there and are not copied here.
**Holds for all builds:** read your section and only the findings it names. **Repeat each one first;** one that does not happen on today's `main` goes in the report with what you saw. A test that fails before for each. Look once in the same function for its brothers. Only the files of your section.
No new look, so no OK of the owner needed: one green `[full run]`, `changes/<task>.md`, report at the end of this file under your number, queue (second AI: "READY FOR THE LEAD:" instead).
The lead read the lines of the ones marked •; the others are the second AI's word with its steps.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0972 | Lift a cable over: nothing is lost, no green without the cable's weight | **second AI builds** · GPT-6.3 Astra · High, the lead checks | now |
| 0973 | A stopped update never costs the good version | worker · Opus · High | now |
| 0974 | Trains: a refused change leaves the locomotive whole, the right logo, true numbers | **second AI builds** · GPT-6.3 Astra · Medium, the lead checks | now |
| 0975 | Large review: what else landed on 29 December | second AI · GPT-6.3 Astra · a and b High, c Medium | now |

Elsewhere: 0970b 5 and 6 (the preview of a print) → 0949a, the same files.

# 0972 – Lift a cable over (the second AI builds)

**Branch:** `task/0972-lift-over-keeps`. **Files:** `blender/cable_lift.py`, `ops_cable_lift.py`, `ui_cable_lift.py`, `paths_ground.py`, `paths.py`, of `ui_lifting.py` and `lifting.py` only the chart's and line pull's words; guide `060-cables.md`; tests. **Not:** `lifting_rig.py`, `winch_sea.py` (0928), `lifting_path.py`, `lifting_plan.py`, `lifting_zones.py` (0858e). 0970a, all eight:

- **1 • first, work is lost:** new picks are checked on a copy; the step, its rows and the guide's "Lies behind" change only when all of it is right.
- **3 • a wrong number that reads as right:** the crane's chart and line pull never say "Within entered limits" while a cable hangs on the hook and its weight is not in the sum. Where the cable has a weight per metre, the length that hangs counts, with slings and grip; where it has none: "cable's weight not in it", never green. Rows that have nothing to do with a cable lift stay as they are, to the last digit.
- **5 • a hidden clash:** only the rack used by the step that is built is left out.
- 2 •, 4, 6, 7, 8 as they stand. For **4**: work the groove out again from the scaled wheel; when that cannot be done, say so and ask for the picks again. Never a cable through the wheel without a word.

**Done when** also: 200 random orders of pick, pick again (right and refused), add, remove, move up and down, copy, disable, undo and Build: no row lost, no Python error, times and list agree · the film of the ready example is the same as before, picture for picture.

# 0973 – A stopped update never costs the good version

**Who:** worker · **Model:** Opus · effort High (a wrong step costs the user his app) · **Files:** `update_helper.py`, `core/updates.py`, `blender/updates.py`, both copies of `COMPANY-USE.md`; `tests/test_update_end_0944.py`, `test_updates_blender.py`
0970b 1 •, 2 •, 3 •, 4 •, 7.

- **1:** the note "a safety copy exists, the installed version may be half" is written **before** the installer starts and goes only when the new version, or the old one put back, is proved whole. Every next start (update, Install.bat, the app itself) reads it first and mends. A good copy is never deleted for a tree that is not proved whole.
- **2:** whole means the content is the same, not size and time.
- **3:** a print that is being made or put in its folder counts as running work, at both checks.
- **4:** every request asks whether the app may go online, a redirect too.
- **7:** the network list names the host a ZIP may come from.

**Done when** also: the review's sweep (stopped at every counted step, then the next attempt, with an installer that works and one that fails): after the next attempt there is always one whole version, and the window's words are true. **Independent check: yes** (a subagent that did not write it tries to end without a whole version). The hardest three stops go into the Windows job.

# 0974 – Trains (the second AI builds)

**Branch:** `task/0974-trains-keep-whole`. **Files:** `blender/vehicles.py` (only build before delete), `vehicle_marks.py`, `core/vehicles/own.py`, `trains/cab_box.py`, `words.py`, `consist.py`, `spec.py`; tests. 0970c 1 – 5.

- **1 first:** the new shape is made whole before anything of the old one goes, **for every kind of vehicle**, not only locomotives. A refusal leaves objects, keys, loads and coupling as they were and says why.
- **2 •:** "Own logo" saved as mine keeps the name of its kit; when that kit is not on the PC it says so and shows none of another company.
- **3:** every width the page allows builds at every level; else the page does not allow it. **4, 5** as they stand.

**Done when** also: every design of every kind, 50 random changes each, refused ones among them: afterwards it is whole or as it was.

# 0975 – Large review: what else landed on 29 December (findings only)

**Area:** `tasks/0975/<part>/REVIEW-2nd.md` only, `[skip ci]`; no code. **How:** `tasks/SECOND-AI.md`, "Large reviews". On `main` 0.2.719 or later. Push early, add as you go. What the second AI built itself (0957, 0964, 0961, 0967, 0948, 0947, 0971) is not in it.

| Part | Tasks | Look hardest at |
| --- | --- | --- |
| a | **0930b** mixed lifting sets · **0962** a saved lift checked by today's rules | a green number that should be red: a set of two kinds, one piece without a number, a gear changed after Check, an old lift opened, hung again, copied, taken into another project; the sheet against the panel |
| b | **0960** uninstall, repair, a new pack · **0965** a 3D print deletes nothing of yours · **0945** the render server | a file of the user's that goes: links, a folder that cannot be read, the same name in capitals, a second Windows user, a stop at a random moment; a film that lacks a picture or holds one of another film; Install.bat in Windows PowerShell can only be read: say so |
| c | **0938** coupling and changing · **0968** the vehicle page · **0969** ships' ramps and cranes · **0963** a machine in the sea · **0888b** two buses | a move, a load, a key or a name that is gone after a change, undo, copy, save as mine; a film that shows something else than the view; every choice of the two buses at every level |

Not again: what stands in `tasks/0933`, `0942`, `0950`, `0954`, `0959`, `0970`. **Done when**, for each part: in short, at most 10 lines · findings with proof, worst first · fix rows · what was not looked at.

---

## Reports

### 0972 – Lift a cable over

Codex (GPT-6), 29 Dec 2026. The brief names GPT-6.3 Astra · High. I cannot verify the picker label or runtime effort. High fits the geometry and load checks. No subagents.

All eight findings repeated on `4770ee625`. Nine regression cases failed there, including both refusals. The branch checks a detached list and a trial guide length before changing the step. Missing cables get a message. Enabled steps reserve both the rack cable and its destination. Moving a row retimes the drive. Removing the last row now takes the duration to zero. A second pick along the same bare rack lane is refused too.

- At frame 185 the AT-40 used to show green at 450 kg. With 0 kg/m, both chart and line pull now say “cable's weight not in it”. With 10 kg/m in water, two slings gave 431.6 kg of hanging cable in air, 2.7 kg of slings and 450 kg of hook block, 884.3 kg gross. Checked one sling, two slings, grip and overload. A separate selected load and its gear still count.
- Uses the existing weight in water and the app's conversion to air. The span runs to the nearest supports outside the lifting points or the free end. Gear mass is an estimate from the sample slings or the drawn steel grip and wire. No dynamic forces or gear rating check. After reopening, Build again for the support contacts. Until then the load stays unchecked. No new saved fields.
- At 1.10 scale the drawn centres reached 5.230 and 5.200 m, up from 5.030 and 5.000 m. An unreadable groove asks for new picks. The test cube still clashes with a disabled copy. A failed handover leaves the rack in the clash check too.
- Linux, Blender 5.2.3 as a Python module. 200 seeded random sequences of 4–8 actions, including 102 undos and 10 Builds. Rows and durations agreed, no lost rows or Python errors. The full ready example matched on all 2,121 frames by visible mesh names, world matrices and evaluated vertex coordinates. No pixel render.
- 262 distinct tests passed across focused runs and reruns, including cable lifts, ground paths, lifting, line pull and guide. Guide built. Chromium blocks file URLs here, so the browser check ran on the same page over loopback. Checked panel text through Python. No window clicks or screenshots here (desktop Blender 4.3.2, 5.2.3 download check returned HTTP 403).
- One `[full run]` requested. This environment allows Git over HTTPS for selected repositories and blocks the GitHub Actions API. The lead still needs to check the verdict and Windows job. No queue or merge.

### 0974 – Trains keep whole

Codex (GPT-6). Assigned GPT-6.3 Astra · Medium. Medium suited the work. Branch `task/0974-trains-keep-whole`, from `4770ee625`.

- On that main, 0968 already kept all 10 descendants when the 3.40 m cab refused, and Save as mine kept Zulu after Alpha arrived. A failure on the second logo still left half a change. A missing kit gave no warning. The bad glass cut, bad front triangles, wrong check digit and both text overflows repeated.
- Build the meshes, including both logos, before swapping. Restore detail levels on refusal, check lamps and the moving bed first. A saved train names its kit. A missing kit is reported, an unnamed old logo stays off. The cab cuts to its own width. Counting recognises compact numbers and refuses overflow, including capitals that expand.
- Blender 5.2.3 on Linux. 390 distinct tests passed across eight files, including 18 new tests. The first combined run registered the extension twice. The affected files passed separately. Precheck passed.
- 146 designs in 29 kinds, 50 random changes each (seed “0974” plus design id). 5,821 accepted including 4,117 shape swaps, 1,479 refused by a bad lamp state or a forced connection failure. Checked objects, meshes, detail references, keyed body, load and constraint. All 161 widths from 1.80 to 3.40 m passed at all three levels. Both limits also passed with slim lamps on electric and diesel at all three levels.
- One full run requested with this push. No interactive Windows or GPU check here. The lead checks and queues.
