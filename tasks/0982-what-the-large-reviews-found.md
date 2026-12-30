# 0982 – 0990 – What the seventeen large reviews of 29 December found, mended

**Started by:** lead, 29 Dec 2026, from the `REVIEW-2nd.md` files of 0975, 0976 and 0977. The numbers below are the findings' numbers **there**; steps, files and lines stand there and are not copied here.
**Holds for all builds:** read your section, and in the review only the findings it names. **Repeat each one first;** one that does not happen on today's `main` goes in the report with what you saw. A test that fails before for each. Look once in the same function for its brothers. Only the files of your section; another file really needed: say which and why in the report, change it when no running task has it (`TASKS.md`), and go on – do not stop for it.
No new look, so no OK of the owner needed: one green `[full run]`, `changes/<task>.md`, report at the end of this file under your number, queue (second AI: "READY FOR THE LEAD:" instead).
The lead read the code lines of the ones marked •; the others are the second AI's word with its steps.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0982 | Lifting: seven ways to a wrong green | second AI · GPT-6.3 Astra · High | **now, starts from 0858e's green branch** `claude/stoic-turing-ym5rks` |
| 0983 | Work that can be lost | worker · Opus · High | now |
| 0984a | Milling: the program that is written | second AI · GPT-6.3 Astra · High | now |
| 0984b | Milling: reading, travel, tool change, chips | second AI · GPT-6.3 Astra · High | after a, in the same chat |
| 0985 | Joints: a stroke or a turn that cannot be, said | second AI · GPT-6.3 Astra · High | now |
| 0986 | Coupling, change, water depth, ramp, bus letters, logos | second AI · GPT-6.3 Astra · Medium | **now, starts from 0884m's green branch** `claude/quirky-volta-nyq4k4` |
| 0987a | What one hands out: page, STL, instructions | second AI · GPT-6.3 Astra · Medium | now |
| 0987b | Queue: lens, paint, a short piece, captions | second AI · GPT-6.3 Astra · Medium | after 0971 on `main` |
| 0988 | Lessons and demo never cost work | second AI · GPT-6.3 Astra · Medium | now |
| 0989 | Places: three small ones | second AI · GPT-6.3 Astra · Medium | now, in the same chat as 0987a |
| 0990a | Assets, Uninstall and a print set never cost a file | worker · Opus · High | after 0949a on `main` (same print files) |
| 0990b | Render server: every picture arrives before anything is deleted | second AI · GPT-6.3 Astra · High | **now, starts from 0966's green branch** `task/0966-stop-per-server` |

**"Starts from a green branch"** (lead, 29 Dec 23:5x: the merge train is slow tonight): branch from `main`, merge that branch in first; is it on `main` by then, nothing to merge. Never push to it.

**The findings of 0976b – i** belong to the branches they were found on: each branch's own chat mends its lines in `tasks/0976/<part>/REVIEW-2nd.md` after the owner's OK, together with its merge of `main`, in the same `[full run]`. **0976a** does not wait: `tasks/answers/2026-12-29.md`, "Seventh part".

# 0982 – Lifting: seven ways to a wrong green (the second AI builds)

**Branch:** `task/0982-lifting-no-wrong-green`. **Files:** those in the fix rows of `tasks/0975/a/REVIEW-2nd.md`. All seven of 0975a, in its order. The rule behind them: a check's result carries what it was made from (load, crane, gear with its limits, centre of gravity, slings, ground, version); when one of these is another now, the result is **grey with the reason**, never its old colour – on the panel, live, in the gear list, on every sheet and in a row of pictures alike. A piece without a known limit is named, never covered by its neighbour's. A known overload stays, also when another part of the set cannot be worked out.
**Done when** also: one table test over the seven causes × every place that shows a colour · speed of a crane that moves on a large model as before (measured).

# 0983 – Work that can be lost

**Who:** worker · **Model:** Opus · effort High · **Files:** `core/backups.py`, `blender/backups.py`, `ops_backups.py`, `compat.py`, `project_lock.py`, `reimport.py`, `ops_from_project.py`, `importer/step_reader.py`, of `blender/build.py` only what reads the draft cache; guide's page on backups; tests. **Not:** updates of the app (0973), the render queue. All nine of 0977b:

- **1 •, 4 • Restore:** refused on a read-only project and wherever Save is off; the chosen copy is **opened and checked first**, the project's own file is replaced only by a file that opens. The same on the way that runs at the start.
- **2 • Save lock:** a leftover `A.blend@` does not let a locked save through; Blender's own leftover is moved aside, never deleted without a word.
- **3 Recover:** work whose project is not certain opens as a new file that asks where to save; it is never written into the project that happens to be last.
- **5, and a fault 0978d found • (`core/backups.free_name` gives back a name that is taken after about 120 in a burst):** a free name is always free; order by the real time, and the copy just made is never the one cleaned up. A write that would land on an existing copy is refused.
- **6 Update:** a part that could not be meshed is "could not be read", named, and the old one stays; never "kept". A cache with such a part is not used as whole.
- **7, 8, 9** as they stand.

**Done when** also: 200 random orders of edit, save, back up, restore, crash, recover, update, two users: after every step the newest work of each project is on disk and opens · **an independent helper who did not write it** tries to lose work for an hour and writes what it tried · files of 0.2.700 open as before.

# 0984 – Milling: a program that can be trusted (the second AI builds)

**Until both parts are in, the guide keeps saying that a program is checked in the control's own simulation first.** From 0977d.

**a – the program that is written** · **Branch:** `task/0984a-milling-program`. **Files:** `core/toolpath.py`, `blender/toolpath.py`, `ops_toolpath.py`, of `blender/gcode.py` only where the program's file is found; guide `090-motion/130-milling`; tests. Findings 4 •, 2 •, 1, 12, 13, 15.
- **4 • first – the only one that can break a tool or a machine:** no rapid move goes below the top of what stands there **at that moment**: the raw stock until it is cut, then what is left of it. The check runs over the whole made program, both tools, against the stock with the holder; a program that fails is not written.
- **2 •** each project has a program file of its own, also before it is saved; the copy inside the project wins over a file it does not know.
- 12: say how much stock stays, or clear it: a choice in the words of the panel, the default leaves nothing the tool can reach.
**Done when** also: 100 random parts and stocks, three tools, all roughing kinds: the program read back by our own reader cuts no stock at rapid and nothing of the part (measured on the solid, not on heights).

**b – reading, travel, tool change, chips** · **Branch:** `task/0984b-milling-reading`, after a. **Files:** `core/gcode.py`, `core/cnc_run.py`, `core/toolchange.py`, `core/chips.py`, `blender/gcode.py`; tests. Findings 8 •, 7 •, 6, 10, 9, 5, 3, 11, 14, and the smaller ones of the review.
- **7 •, 6:** the furthest point of an arc is worked out, not sampled; the trip to the changer and the longer tool count. A travel check that left something out says so, and is not green.
**Done when** also: every finding against a second source (LinuxCNC's documentation for the code's meaning, named in the test) · the owner's demo program and our examples play as before to the frame, or the report says why not.

# 0985 – Joints: what cannot be is said (the second AI builds)

**Branch:** `task/0985-joints-say-it`. **Files:** `core/linkages.py`, `core/cylinders.py`, `blender/cylinders.py`, `blender/steps/cylinder.py`, `blender/clamps.py`, `blender/joints.py`, of `blender/animation.py` only the check between samples; tests. All four of 0977c.
- **Stroke •:** a step that asks for more than the joint's limits or the cylinder give says the stroke it reaches, at Build and in the step check.
- **Loops:** between two samples the loop is searched where its margin comes near zero, not with finer steps everywhere (measure Build on a large model: no slower than 5 %).
- **Unequal scale:** the pose stays to 0.01 mm, or it is refused with a sentence; never a jump.
**Done when** also: 300 random loops and stacks against plain geometry worked out apart; films of the examples the same as before, picture for picture.

# 0986 – Coupling, change, water depth, ramp, letters, logos (the second AI builds)

**Branch:** `task/0986-vehicles-keep-links`. **Files:** those in the fix rows of `tasks/0975/c/REVIEW-2nd.md`. All seven of 0975c. **Also** (lead, 29 Dec evening; steps there): `tasks/0998/b/REVIEW-2nd.md` **5** (coupling hides a trailer that was keyed to appear), `tasks/0998/c/REVIEW-2nd.md` **1** (a refused Change takes the lamps' keys) and the **first fault** of `tasks/0996/f/REVIEW-2nd.md`: coupling two vehicles that stand there asks the same fifth-wheel limit as the configurator and says so. **Also** (lead, 29 Dec, 23:5x) `tasks/1002/c/REVIEW-2nd.md` **1** (changing the trailer alone takes the truck's own tyre setting away: what the new pair does not change stays) and **3** ("goes round the legal ring" is said for a pair whose trailer cuts 46 cm into the island: the pair's own clearance is measured first; what the law allows is said apart from it). 1: keys in strips and drivers move along like plain keys do since 0968, or the change says what it drops **before** it does it. `vehicle_loads.py` is 0999b's until that is on `main` (`claude/affectionate-franklin-ifbdcm`): keep to the function your point names. 5: look for letters that read backwards on **every** vehicle, ship and train with words on both sides, not on the bus alone.

# 0987 – What one hands out, and the queue (the second AI builds)

**a** · **Branch:** `task/0987a-what-one-hands-out`. **Files:** `blender/web3d.py`, `ops_web3d.py`, `ops_export_mesh.py`, `core/export_mesh.py`, `core/instructions_sheet.py`; guide where it promises it; tests. All four of 0977e.
- **2 • first – it can show a client what was to stay hidden:** with "Hide part names" on, no own word, label, file name or id of a part is anywhere in the page's file, whatever else is on or off. The test reads the whole file, with every tick in both positions.
- **1 •** only a zip that this app made for that page is removed (told by what is in it), else it stays and the result says so.
**b** · **Branch:** `task/0987b-queue-keeps-what-was-queued`, after 0971. **Files:** `blender/queue.py`, `states.py`, `ops_motion.py`, `estimate.py`, `video.py`, `callouts.py`, `core/brand.py`; guide `060-cables.md` (the slide selection, 0977a 7); tests. All six of 0977f, and 0977a's fix rows. **Also** `tasks/0998/b/REVIEW-2nd.md` **4**: Current view says when a drive was changed after it was queued. After 1000h, in the same chat. The rule: what is queued is rendered as it was when it was queued, or the row says what changed.

# 0988 – Lessons and demo never cost work (the second AI builds)

**Branch:** `task/0988-lessons-cost-nothing`. **Files:** `blender/demo.py`, `ops_demo.py`, `lesson.py`, `lessons/`, `ops_tour.py`, `ops_learning.py`, `tour_sets/crane.py`, `pccheck/tour.py`, `core/functions/` for the missing panels; guide 020, 030, 140, 150; tests. All of 0977h in its fix rows' order; **1 •, 2, 3 and 4 first** (work is lost), then the ticks that are given for the wrong thing.
**Done when** also: every lesson run with Do it for me, and once with a wrong answer at each step: no tick for a wrong one, no file of the user changed or gone (a folder with ten files of his own beside it, compared byte for byte).

# 0989 – Places: three small ones (the second AI builds)

**Branch:** `task/0989-places-three`. **Files:** `core/workshop_presets.py`, `core/roads.py`, `core/real_houses.py`; tests. The first three of 0977g. (Its fourth, the slow edit of one building among a hundred, goes into 0820c.)

# 0990 – Files and the render server: nothing goes that was not copied (0975b)

The rule behind all twelve: **delete only what this app made, after the copy that replaces it was read back and is the same (checksum), and never through a link.** What is not certain stays, and the message says where it is.

**a – assets, Uninstall, print set** · **Who:** worker · **Model:** Opus · effort High · **Files:** `core/assets_install.py`, `installer/`: Install and both Uninstall scripts, `core/print_set.py`, `core/print_model.py`; tests. Findings **1 first (the only copy of a project can go)**, 2, 6, 7, 4, 5, 8. **Not:** `core/updates.py`, `update_helper.py` (0973).
**Done when** also: an independent helper who did not write it tries links, same sizes, names in capitals, a stop at every step · 300 random installs and 200 print folders, a list of all files before and after: only our own are gone.

**b – the render server** (the second AI builds) · **Branch:** `task/0990b-server-every-picture`. **Files:** `server/sender.py`, `farm.py`, `share.py`, `receiver.py`, `blender/server_link.py`; tests. Findings 9, 10, 11, 3, 12. **Also** `tasks/0998/b/REVIEW-2nd.md` **1**: only the earlier pictures this job and this range need go to the server. The server throws a run away only after the PC has said, picture by picture with checksums, that it has them; that holds over a restart of either side.
**Done when** also: 100 films with a stop of either side at a random moment, a full disk and an unreadable picture: every picture right on the PC, or the run still on the server with the reason on the screen.

## Report 0987a

Reproduced all four on 200ee0c55. Six cases failed first, including PRIVATE-42 with Labels off and on, and an unrelated zip both below and above the packing limit.

- Hide part names skips part labels, custom groups and Film text and uses a plain page title. Tested the HTML and unpacked model, including all eight Film tick combinations. As in 0179, independent view names remain a separate choice. Check camera, slider and animation names and lettering in pictures before sharing.
- Only a marked single-page zip matching the previous HTML byte for byte can be replaced or removed. Older unmarked zips stay. The message and Send choice point to the HTML in that case. Also needed core/customer.py for the mark, check and safe temporary file, and pccheck/lines/web3d.py to request a named export when testing Film text.
- Each per-part STL set gets a fresh folder, named even for one file. Long identifiers wrap and paginate in the parts list. Step panels point to the list when short of space.

Linux, Blender 5.2.3. 99 passed, one browser test skipped then passed with the same camera assertions in installed Chromium serving the page in memory. All 24 customer tests passed again after the last zip guard. Guide built and checked, precheck passed. Two [full run] pushes. Run 52587236877 found a stale PC check fingerprint in Linux suite 90. Regeneration changed just web3d_film and both split tests passed locally. GPT-6, actual picker variant and effort unavailable. The requested Medium fit.

The stock PC check timed out starting Chromium. With a local Playwright launcher in its place the Film PC check passed (126 frames, worst 2.17 mm and 0.020°). No launcher changes committed.

## Report 0984a – the program that is written

Reproduced all six on 200ee0c55. Both approaches reached Z11 at rapid, including the 2 mm allowance case. The new programs approach at feed and keep every rapid above even the raw block. The reader checks the rounded moves before writing. A selected holder is checked at its widest radius against a conservative stock grid across tools. Only fully swept cells count as cleared. A short T2 holder failed on intact stock and passed after T1 cleared it. This can refuse a tight but possible cut. Start with the tip clear. Check the actual machine, spindle, clamps, changer and program in the control’s simulation first.

Roughing covers the whole block. Manual 5 rpm and 2 mm/min now give S5 and F2, with F1 on entry. Parentheses in names read cleanly. The X99 destination survived Make, and A exported X1 after B wrote X2. New unsaved paths are private to each Make. A changed destination needs fresh confirmation, including the first Make. Build and export check the stored program signature.

Linux, Blender 5.2.3. 56 toolpath and CNC checks passed, including 100 seeded random box pairs with varied sizes and directions, all four roughers and three finishing kinds. Read-back sweeps against solid boxes, disjoint bounds then Manifold intersections, found no rapid cut or part intrusion above 1e-8 mm³. Curved CAD test within its existing 0.01 mm limit. Guide built and precheck passed. No physical cuts or Windows test locally. Codex GPT-6, requested GPT-6.3 Astra · High. Exact picker settings unavailable. High suits the risk. No subagents.

## Report 0984b – reading, travel, tool change and chips

All nine findings and both smaller points reproduced on 4251defe6. Checked code meanings against the LinuxCNC 2.9.4 manual, including §§2.5.2.5, 4.4.2.12, 11.2.2, 11.5.4–5, 11.5.28, 11.6.6 and 11.7.9. The tests name the references.

- Full circles in three planes and both units, the helix limited by its third axis (100 s minimum) and pure rotation (90 s in inches too) now agree. Repeated comments keep table sizes. A changed subroutine gave the 51 mm warning on the next Build. Programs with external calls are read again, including failed calls.
- Arc extrema gave 1.020 mm and 5 mm beyond travel. Build uses the changer legs and the same length adjustment as the joint keys. The evaluated changer reached X150, with a 50 mm warning. The longer tool reached Z70, 20 mm past travel. Skipped moves, changing-radius spirals and TCP motion between keys are flagged as incomplete. A 0.02 mm overrun stays visible. Zero lift still drops and picks up the tools.
- Ramp chips went from 1,437.06 to 1,788.18 mm³ against 1,785.40 by geometry at 0.25 mm cells. A ball ramp also matched independent imprints. The cut-face test bounds the combined area of top slivers to one square micron and still checks their height.

Linux, Blender 5.2.3. 305 area tests passed, including queued renders. All 18 public program examples checked played the same over 5,729 frame intervals at 24 fps, comparing XYZ and ABC at each frame. The owner's private demo program was unavailable. No Windows, physical controller or machine test. Local precheck passed. Codex GPT-6, requested GPT-6.3 Astra · High. Exact picker settings unavailable. High suits the risk. No subagents.

## Report 0985 – Joints

Built on `10b8b6e6e` in `task/0985-joints-say-it`. Codex (GPT-6). The brief calls for GPT-6.3 Astra · High. The exact picker and effort are unavailable here. High was appropriate for the geometry.

- Repeated all four of 0977c before editing. Ten checks failed and the slower film warned as expected.
- The 2.4 s turn now warns between frames 31 and 32. The solver tests the closest and furthest positions of directly driven pin and track loops once, then checks whether the drive crosses a gap. It keeps the original steps and assembly history. This does not prove continuous closure for arbitrary chains solved by Newton.
- On the doubled model Follow now agrees with Drive at 570 mm. Both ends of the ±3° move are reported (85.49 and 274.25 mm), as is the 2861.12 mm reached out of 4000 mm. The step check, Build and the built step and joint show the cut.
- The first joint used to shift the wheel 524.52 mm. Unequal scales are refused before changing the parents. Uniform scales and mirrors keep the pose. Updated the three 4 Motion guide sections for these visible changes.
- Linux, bpy 5.2.3. 300 random loops and 300 random stacks against independent geometry (0.01 mm for the stacks). Four-bar, slider-crank, scissor, luffer and stacked slides at 25 fps, 51 frames each. All 255 sets of mesh transforms and all pixels matched the original (Cycles CPU, 160 × 120, one sample).
- Build on the test four-bar with 3000 extra moving parts, 3085 objects, 301 frames. Separate batches varied (611 vs 681 ms). Alternating the two builds on the same three Linux CPUs, four warm-ups and 40 timed runs each, median 700 ms before and 687 ms after. Within 5%.
- 333 related tests passed, plus 15 new tests and 24 guide checks across runs. The guide built. The browser check used Playwright to load the generated HTML into Chromium in memory because this machine blocks file URLs. The original browser assertions ran unchanged.
- First full run 52588736653 passed Windows but found two Linux failures. The workshop crane's hook accumulated 0.00000125 of scale rounding. The guard now uses the joint module's existing tolerance. All 30 workshop crane light and reach tests passed together.
- Updated only the four changed warning lists in the 0585g test fixture. On this machine two crane sets also differ from the saved key counts on untouched main. Compared all 4007 curves across those two and the four changed sets with a fresh build of the base commit here. They match exactly. All 16 sets match the expected warnings and frame ranges.
- Second `[full run]` requested for both fixes. No queue or merge.

## Report 0986 – Vehicles keep their links

Built on main 6d41808c2 with 0884m 2e2a1f983 as instructed. Repeated all seven of 0975c and all five additions before fixing them. Regression cases failed first on that combined tree.

- Coupling now uses Blender's animation copy. At frame 11 the strip gave 2.5 before coupling and 5 afterwards, now 2.5 both times. The nine trailer meshes follow the visibility keys both ways. Change names disappearing parts used by drivers and camera focus before the second press.
- A refused change deleted a keyed beacon and moved its cargo to the truck. A successful edit with the same shape did it too. Only rebuilt shapes need new lights. Swapping the trailer keeps the truck's rig and Soft tyres.
- The separate coupling now refuses the same 32.9 t on a 12.5 t fifth wheel as the page, before replacing either vehicle. The long flat pair needs 7.66 m inside the 25 m circle, 46 cm too much. The king pin rule is stated separately. The step bed needs about 7.525 m.
- How deep now checks the evaluated surface, including faces and placement. Lowering two vertices without moving the bounds left 4.384 m on screen instead of 3.871 m. The fresh and cached answers now agree in both directions. The keyed side ramp stays at 5.498 m at frame 10 after raising the deck, formerly 4.498 m.
- Checked the routes for writing on both sides. Vehicle logos and ship names reverse the horizontal axis with the side. Train strips use the outward normal and painted markings use the side. Found the reflected bus signs and numbers in the actual instances and also in the page preview. Tested F on a city bus and a left-traffic coach. No exhaustive pixel comparison.
- Two files called their logo Sample. Copy B took A's 101 px picture, now it keeps B's 60 px picture regardless of load order. File choices carry their own picture in memory. The project format is unchanged. The bus page test releases its registration and the next test can register again.

Beyond the original fix rows, vehicle_sets.py controls light replacement, vehicle_trains.py keeps the rigs, combination.py measures the ring and trailer_space.py shares the load check. picture.py also instances signs. ops_vehicles.py and vehicle_marks.py pass the selected picture to previews and train markings. Updated the Vehicles guide, What's new and tests. Left vehicle_loads.py to 0999b.

Linux, Blender 5.2.3. 52 distinct pytest cases passed across the focused runs, including the 100 water poses, the original registration order, the two buses, and repeated changes of a pair. Guide built and checked, local precheck passed. The original full run 52635323150 passed. No local Windows or GPU check. Codex GPT-6, assigned GPT-6.3 Astra · Medium. The exact picker settings are unavailable here. Medium suited the work. No subagents.

### 30 December – 1009 point 2

Merged main da0128772. Both the size check and the preview use the turned pieces, including their matrices. Kept all reports. The list tool regenerated the lists and flagged only the 11 crane curves in the two sets already documented in 0985. Checked the rest of the dump against main and kept main's fixture.

Repeated the lead's logo case. Repainting replaced the 60 × 33 picture with 573 × 281 lettering. Change now reuses the picture packed on that vehicle while the kit stays the same. Tested save, reopen, repaint, change axles and explicitly select two files with the same kit name. The chosen pictures came back at 101 and 60 px. Ten distinct local tests passed, including both bus instances, the page preview and train logos. Guide and local precheck passed.

One post-merge full run [52666708140](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52666708140) on defa1c788. 157 jobs passed. The only test failure was [r44](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52666708140/job/162990156010), the unrelated lifting-gear canvas timing at 190 nodes (157.6 ms, limit 150 ms). The verdict failed with it. GitHub refused the single-job retry and returned HTTP 403 for Re-run failed jobs. The lead needs to retry r44 on this run before queueing.
