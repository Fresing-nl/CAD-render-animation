# 0957 – 0959 – What the review of 28 and 29 December found, and the next large review

**Started by:** lead, 29 Dec 2026, from `tasks/0954/REVIEW-2nd.md`. The numbers below are the findings' numbers there; steps, files and lines stand there and are not copied here.
**Holds for the builds:** repeat each finding first; one that does not happen on today's `main` goes in the report with what you saw. A test that fails before for each. Look once for its brothers in the same function. No OK of the owner needed: one green `[full run]`, `changes/<task>.md`, report at the end of this file under your number.
The lead read the lines of the ones marked •; the others are the second AI's word with its steps.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0957 | The parts library: bolts that fit, sizes that are true, words you can type | **second AI builds** (`tasks/SECOND-AI.md`), the lead checks | now |
| 0958 | Truck bodies: no lamp in a hatch, no post through a lamp, 16 doors within the limit | second AI builds, the lead checks | when 0893d is on `main` (same files) |
| 0959 | Large review of what landed in the night of 29 December (findings only) | second AI | now |

Its other findings went to tasks that were waiting for the same files: **1 and 2** (Change several, a locked door) to 0932 · **3, 4 and 12** (C4 passes an overloaded link; the beam's sling) to 0930b.

# 0957 – The parts library says and makes the same (the second AI builds)

**Branch:** `task/0957-parts-say-what-they-are`. **Files:** `blender/parts_put.py`, `ops_parts.py`, `parts_example.py`, `lessons/parts.py`, `tour_sets/parts.py`; `core/parts/fasteners.py`, `controls.py`, `core/part_hand.py`; `tools/parts_guide.py`, `docs/guide/070-structure.md`; their tests; `changes/0957.md`. One commit a point.
1. **5 •:** a size the user chose himself is kept, also when it is the start value (`_on_holes` compares with the start value and drops it). A bolt that does not go through the hole is said, with hole and bolt in mm; it is still put in when he wants it. The lesson passes only with bolts that fit.
2. **6 •:** the star knob is as wide as its Diameter says, over the finished shape, all six sizes; look at the other knobs and levers in the file. Its shape stays.
3. **10 •:** the lesson's words lead to what its check asks for: Enter before L, and the pipe with both its lengths. The check looks at the lengths, in the lesson and the tour.
4. **11 •:** what the guide's table tells one to type works when typed: "RHS …" is not R, "L 100 …" is not a line. One rule for all kinds (for example: a letter is a command only when no size word of this kind can begin with it, or when nothing follows within the same key press; choose what surprises least and say it in the guide). The table names the hole pattern and the shaft as places too.
**Done when** also: every example of the table typed key by key through the app's own key handler, not through the reader alone.

# 0958 – Truck bodies: hatch, posts and lamps (the second AI builds)

**Branch:** `task/0958-body-lamps-and-hatches`. **Files:** `core/vehicles/bodies/_inside.py`, `_places.py`, `core/vehicles/kit.py` (only the thinning); their tests; `changes/0958.md`. Starts from `main` with 0893d on it (not there yet: merge its green branch `claude/keen-gauss-cwfjim` in first), which draws these bodies again: **repeat first, some may be gone.**
**7 •, 8 •:** a lamp makes way for a hatch and for a post, or the post for the lamp, by the smallest step; no room: it is said. **9 •:** 16 doors keep the middle distance within its limit without a door losing its shape close by.
**Done when** also: 300 random bodies with doors, hatches, lamps and lifts: no two solids meet, every distance within its limit.

# 0959 – Large review: what landed in the night of 29 December (the second AI, findings only)

**Area:** `tasks/0959/<part>/REVIEW-2nd.md` only, `[skip ci]`; no code. **How:** `tasks/SECOND-AI.md`, "Large reviews". On `main` 0.2.713 or later. Push early, add as you go.

| Part | Tasks | Look hardest at |
| --- | --- | --- |
| a | **0934** water, mud, dust · **0937** what changed is seen · **0935** a 3D print never spoils the last good one · **0842c** sand at a moving shore | a cloud on the wrong side of the water; a film that starts again for nothing, or does not when it should; a stopped print; a project with 0842c's sand saved, opened, dug 3 m deep |
| b | **0852m** the lift starts on the ground · **0936** two cranes · **0929** two transporters, one load | a green number that should be red; picture, panel and sheet that differ; a lift on a slope, a truck bed and a ship's deck; the pair on a ramp and backwards |
| c | **0883m** the truck page · **0894b** mixer and refuse collector · **0931** Shuffle keeps what is yours · **0890b** the first large ships | several of these used one after the other on the same vehicle: chosen, shuffled, painted, loaded, saved as mine, put into another project |
| d | **0943** uninstall, repair, a new assets pack | by reading and with stand-ins (no Windows there): any order of stop, full disk, open file that loses a file of the user's |

Not again: what stands in `tasks/0933`, `0942`, `0950`, `0954`. **Done when**, for each part: in short, at most 10 lines · findings with proof, worst first · fix rows · what was not looked at.

---

## Reports

### 0957 – Parts library

Repeated all four on `main` at `2da20828e`. Each new regression test failed before its fix.

- **5.** In the crane foot M16 became M24, washers became a tapped hole, and four M30 bolts passed without warning. The hand now keeps the choices you make. The smallest hole decides clearance. The preview and placement message give both sizes, placement still works and the lesson refuses M30 in 26 mm holes. M16 and automatic M24 pass.
- **6.** The 40 mm star measured 32.41 mm. All six were about 81% of their size. Scaled the rounded outline uniformly. Also put the ball mesh’s widest ring at the equator and measured lever length to the outside of the tip. Six star diameters, six ball diameters and four lever lengths now match.
- **10.** Without Enter, one click gave an 800 × 800 mm bend that passed both checks. The lesson now gives Enter before L and both lengths. The three clicks give 2000 × 1000 mm. The lesson and tour reject either wrong length.
- **11.** `RHS` turned the tube, `L 100` started a line and `right` turned the twist lock. When an example starts with the shortcut letter the hand waits for more text. Enter, a click or a pause confirms the letter alone. All 160 examples from the guide went through the hand key by key without a turn or a change of placement mode. The table now includes the hole pattern and motor shaft.

**Local checks** on Linux with Blender 5.2.3 as a Python module. 562 parts tests, 280 controls and library checks, 11 lesson and tour tests and 24 guide tests passed. The guide built. Its browser check used Playwright over localhost because Chromium blocked local file URLs. The `structure.parts` PC check passed, including save, reopen and CPU render. Local precheck passed using main for the version comparison.

**Open for the lead.** One branch push with `[full run]`. The GitHub Actions result needs checking. This workspace allows Git over HTTPS only for the selected repositories and has no callable Actions tool. No Windows, GPU or standalone Blender 5.2.3 UI run here. No queue.

GPT-6, default effort, adequate for the four fixes. No subagents.

### 0958 – Truck bodies

Started from main at `59dabad3e` with 0893d at `b3c0b25a9` merged locally. Kept main's task list. All six regression cases failed before the fix.

- **7.** The 150 mm lamp still hung at 0.70 m in the 0.40–1.00 m opening. Its housing, screws, lens and light now move together to the nearest free point, 426 mm in this example including the frame and clearance. Strips move across the roof. Windows and vents count too.
- **8.** The right post at 1.89 m still went through the 1.80–2.00 m lamp. Its new centre is 1.747 m, leaving 1 mm beyond the bracket. The other five posts stay put. Crowded posts and strips with no room each give a message.
- **9.** With 16 open doors, middle distance went from 12,952 to 7,784 triangles on the box, 13,650 to 8,968 on the refrigerated body and 13,136 to 7,968 on the furniture body. Crowded walls use simpler hinged doors at middle distance. Close counts stayed 71,508, 79,448 and 73,588 with all 16 detailed leaves. No shared thinning change was needed.

**Checks.** Linux, Blender 5.2.3 Python module. 240 body tests plus 301 clearance and no-room tests passed. Seeds 0–299 each had a door, a roof hatch, inside lamps, a work lamp and a lift. Checked the three triangle limits for body and lift, roof and post clearance and intersections between the moving leaves, lamps and lift. Contacts inside assemblies (such as screws in a frame) are intentional and excluded. Local precheck passed. One branch push requesting a full run. The lead checks before queueing.

GPT-6, default effort (picker details unavailable). Adequate for the three fixes. No subagents.

**30 Dec, replacement run.** Merged main at `da0128772` after 0893d landed. The lamp, post and door code still fits the merged body files. All 541 body and clearance tests passed again. The three middle and close counts above were unchanged. Truck 207 also passed on this merge without 0888d. Run 52634466604 stalled at GitHub, so this merge requests the replacement authorised in the 30 Dec answers.
