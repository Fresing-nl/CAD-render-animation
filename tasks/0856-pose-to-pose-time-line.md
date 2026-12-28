# 0856 – Put things on the time line, pose to pose (0856a – g)

**From:** study 0601 (`tasks/0601/FINDINGS.md`: section 3 the rules, section 7 the pieces K1 – D4). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** a button first, the drag on top · one list "Add to the animation" in the left panel · states arrive at the drop, things that play start there · the move fills the gap · snaps to half seconds, bar ends and the playhead · a drop on a key replaces it · a key stops at its neighbours · real speed per joint and the motion "Machine" are built · "Add at the playhead" in other windows, the drag out of them later · a "More rows" button · a saved scene's states arrive together.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0856/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (K1) | Key states, the rules | Opus · High | **now** |
| **b** (D1) | The list, Add at the playhead, Add here ▸ | Opus · Medium | a |
| **c** (K2) | Keys on the bars | Opus · High | a |
| **d** (D2) | Drag from the list with the ghost bar | Opus · High | b, c |
| **e** (K3) | Real speed, "Machine", "From the state before" | Opus · High | a |
| **f** (D3) | More rows | Opus · Medium | d |
| **g** (D4) | More kinds: saved scene, visibility, labels, picture cards, music | Opus · Medium | a |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0856a – Key states, the rules

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/quirky-pascal-qd7u54`
**Area:** new `core/key_states.py`, new `blender/key_states.py`, `tests/test_key_states.py`, `tasks/0856/KEYS-API.md`; one small declaration per file in `blender/steps/`. **Not:** panels, bars, `props.py`

1. **No new saved field.** A state at time t is an ordinary step whose end is t; the move into it starts at the state before on the same track. Tracks: motion, camera, one per exploded view; marks have none.
2. `drop(scene, animation, thing, t)`, `move`, `remove` with the three write rules of FINDINGS section 3; Fill and Own time; the same state twice is a hold. Each call is one undo step for its button.
3. **Every step kind says itself** what it is: a state, something that plays, or a mark, and on which track. Today's kinds: all in `blender/steps/`, with the newest (Drive, screens, camera path). A kind that says nothing is refused in words, never guessed.
4. A step that starts "after" or "with" another one: say what a drop beside it does; no silent change of a step that was not touched.
5. The numbers of the prototype on the test crane (poses at 3, 6, 8 and 10 s) hold exactly after Build.
6. A drop costs at most 5 ms of its own at 25,000 parts.

**An independent tester** (a subagent that did not write it): random drops, moves and removals; after each, Build and compare the joints with the poses.
**Done when:** the prototype's checks are tests · 1,000 random edits leave no overlap on a track and no lost state · the note for b, c, e and g.

### Report 0856a (23 Dec 2026)

**What there is now:** a pose, a camera, an exploded view … can be put on the time line at a moment, moved and removed by
one call each; the steps round it follow the rules. Nothing in the app uses it yet, so there is no version. The
hand-over note for b – g: `tasks/0856/KEYS-API.md`.
- `core/key_states.py` (the rules in whole frames, no Blender), `blender/key_states.py` (`drop`, `move`, `remove`, their
  previews, `keys` for the bars). **No new saved field.**
- All 19 step kinds say themselves what they are (`Kind.time_line`), the Drive step of 0846c too: `main` was merged once to
  have it. A kind that says nothing is refused in words.
- Steps "after" / "with" another one: a step the edit does not change stays where it stood; when its rule would have moved
  it, the rule becomes the typed time, and the result says so.

**Tested** (4-core web machine): `tests/test_key_states.py`, 27 tests – the prototype's poses at 3, 6, 8 and 10 s after a
Build, 1,500 random series on the rules alone, 1,000 random edits on real steps with Builds in between (18 other seeds by
hand), a real program, a sequence, a drive.
**Measured** (same machine, 25,036 objects): a drop 1.4 – 2.6 ms of its own (longest 2.8), a move 2.3, a remove 1.9, a
preview 0.8.

**The independent tester** (one subagent, did not write it): ~1,450 random edits on the crane, each with a Build, gave no
wrong state; 54 edits undone and redone in the real Blender. It found 13 faults, 12 of them in this task's code:
a cut typed between two frames lost the move after it; a step "to the end" ran over a later state; an exploded view kept a
wrong From % when dragged off a pose; a program's length was read from the wrong place and its end lay between two frames;
a replaced key kept old settings; a wrong setting left half a step behind; the only step of a built film removed did not
mark the Build as changed; a list was read after Blender may have moved it; a stop that is not there was accepted; the
preview said less than the drop; states lost on parts that two tracks share, without a word. Put right, most with a test
of their own; where only the parts could tell (two views on one part, a pose with parts moved by hand), it is now
**said**, not prevented. Its own scripts were run again afterwards: 8 random series (440 edits), no wrong state.

**Open:**
- Back to CAD that lasts less than 5 frames right after an Assembly sequence arrives one frame late: Build sends the parts
  back one after another. Older than this task, in `animation.py` / the sequence, not touched.
- A pose and an exploded view at 0 – 0.04 s cannot both be reached: for 0856g a saved scene at the film's start is the start
  scene, not keys.
- A camera cut, or a rule that changes, costs Blender one update of the whole scene after the call (0.14 – 0.18 s at 25,000
  parts), as the + button does today.
- Two lead motions at one moment replace each other: there is one motion track.
- Not tested: Move cylinder and Lift height, Weather and Vessel at work in random edits with a Build.

**GitHub:** one `[full run]`, green at the first try (run 51314773150: 18.1 min, 181 jobs).
**Model:** Opus · effort High – right: the rules are short, the cases between two frames and between tracks are not.

---

# 0856b – The list, Add at the playhead, Add here ▸ (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/brave-newton-wy99zo`
**Area:** new `blender/ui_add_list.py`, new `blender/ops_key_states.py`; `quiet.py` (the time line's right-click menu and header), `core/places.py`, functions, tour, PC check, a crane lesson step, guide. **Not:** `anim_bars.py` and its two neighbours (0856c), `key_states.py` (0856g)

Read `tasks/0856/KEYS-API.md` and FINDINGS section 4 (e). This part gives the owner "pose to pose" with plain buttons.
1. **"Add to the animation"** in the left panel: poses, cameras, exploded views, lead motions with their stops, weather, the selected part's joints. Each row: click = add at the playhead. Lists that are empty say in grey how to get one. Long lists stay short, with a search field past ten rows.
2. **Add here ▸** in the time line's right-click menu, at the place of the mouse; **Add ▾** in its header. The same list, one code.
3. What was refused or `said` is shown beside the row that was clicked, not in a window. One undo step per click.
4. **Room past the end:** after a Build the time line shows about a quarter more than the film, so there is a place "after the last step". Zoom chosen by the user stays.
5. Under 20,000 objects the app builds by itself after a click, as the bars do; above it the film is marked "Out of date".
6. At 200 % text size and at 1080p: nothing cut off.
7. The Client view: not there.

**Done when:** a crane film of four poses and two cameras is made with at most ten clicks and no typed number (a real-app test does it) · one green `[full run]`, `changes/0856b.md`, report, queued.

### Report 0856b (24 Dec 2026)

**What there is now.** **Add to the animation** in the left panel: saved poses (and "As in the CAD file"), cameras, exploded
views (apart / Together), lead motions (whole, Back, every stop), the selected part's joints with the value they have now,
the weathers. A click puts it on the time line at the playhead; no animation is needed first; the film is built at once
(above 20,000 objects: "Build & play to see it", and the film is out of date). The same list is **Add** in the time line's
header (beside Marker: its right end is cut off at 200 % text) and **Add here (1.5 s)** in its right-click menu.
- **What came of a click** stands in three lines that are always there at the top of the list, with a tick or a warning sign
  (tooltip: the whole text) at the clicked row; it goes when the playhead goes elsewhere. No window, no row moves.
- **Room after the end:** a Build shows a quarter more than the film; a click never zooms in; a zoom of the user's stays.
- Function entry (in Essentials too), tour stop "A film from plain clicks", PC-check line `anim.add_list`, crane lesson step
  12 of 16 (the camera flies along), guide section with picture. Notes: `tasks/0856/LIST-API.md` (for d and g),
  `tasks/layout/0856b.md`.
- **Put right on the way:** a refused review card left the film's own camera where its Build had moved it
  (`review_proposals._film_back`). Seen with the lesson's film, which has a camera now.

**Tested** (4-core web machine, software screen): `ui_test_add_list.py` 16/16 in the real app – **four poses and two cameras
with exactly ten clicks, no number typed**, each pose exact, one Ctrl+Z, a refusal with nothing written, the user's zoom, the
right click, the search with 17 poses, 200 % text at 1920 × 1080, not in the Client view; `tests/test_add_list.py` 11 tests. No
independent tester (the brief asks for none).
**Runs:** two `[full run]`s. The first (51654745110) was red in 11 pieces: lists and checks that named the crane lesson's 15
steps, the left panel's order and the lesson's film, and the review fault above; one (`locations`, folders "not ready") had
another cause: 17/17 on the web machine, green in the second. The second (51660525029, `main` merged in) is green, 27 min. In that merge
`steps_0585g/dump.json.gz` was settled by hand: both sides had added an animation to the crane, so its numbers moved, and
`main`'s new camera rows stand in this task's camera steps too. Nothing was lost, so it was queued with `--as-merged`; the newest `main`
(0.2.666) test-merged after that settles by itself.
**Model:** Opus · Medium, right for it.

**Open:** not tried on Windows or on a graphics card · in the time line's header Moves / States is still cut off at 200 %
text (it was before; 0856c's) · the list starts folded in the left panel · in the test tour the list's first
click on a project of over 20,000 objects was tested with the limit lowered, not on a real one that big.

---

# 0856c – Keys on the bars (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** running (23 Dec) · **Branch:** `claude/peaceful-ramanujan-lnyyce`
**Area:** `core/anim_bars.py`, `blender/anim_bars.py`, `ops_anim_bars.py`, tests (0480d's too), tour, PC check, guide. **Not:** the list (0856b), dragging out of it (0856d), `key_states.py`

1. **A state is drawn as a key** at its end with its name ("Lifted … Reached … Home"), the move into it as the bar before it, a hold as a thin line. What plays stays a bar, a mark a tick. Colour per track; the app's own colours through `ui_colours`.
2. **Drag a key:** the neighbour's move follows, it stops at its neighbours; ghost, time in words beside the mouse, snap to half seconds, bar ends and playhead, Shift = free. `preview_move` while dragging, `move` once at the release.
3. **Drop on a key** replaces it; **Ctrl + drag** = the same state again later; **X** or Delete removes and closes the chain; right-click keeps today's entries.
4. **A switch "Moves / States"** in the header. Today's drawing stays as "Moves" and is what an older project opens with.
5. A bar whose length follows a rule, a bar with role "", steps "after" and "with" another one: as KEYS-API says; what cannot be dragged says why in the hover.
6. The five rules of FINDINGS section 4 for every drag; edge scrolling near the right end.
7. 60 steps beside 25,000 parts: at most 2 ms a redraw.

**An independent tester** (a subagent that did not write it) drags at random in the real app, also with a lost release, Esc, a second window and undo in between.
**Done when:** ten random films edited by drags, each built and compared with the states · one green `[full run]`, `changes/0856c.md`, report with the ghost bar's calls for 0856d, queued.

---

### Report 0856c (23 Dec 2026)

**What there is now.** The time line has a switch **Moves | States** in its header (and "Drawn as" in 6 Animation). As States
each pose, camera or exploded view is a key with its name at the moment it is reached; the move to it is the bar before
it, a hold a thin line; an orbit, a program, a motor stays a bar; Show / Hide is a tick; one colour per track, the names
always drawn. An older project opens with Moves, a new one with States.
- **Drag a key:** the moves round it follow, it stops at its neighbours; the time in words beside the mouse; lands on half
  seconds, bar ends and the playhead (Shift = any frame). **Ctrl + drag:** the same state again; on a key it takes that key's
  place. **The left end of a move:** wait first, then go. **The right end of what plays:** longer or shorter. **X / Delete:** off, the
  chain closes. Nothing is written before the release; one Ctrl+Z; a built film is built again at once.
- What cannot be dragged says why in the hover; a rule ("After above", "With above", "To the end") that will give way is
  said. Near the side the time line scrolls. Study 0601's five rules hold for every drag, those of Moves too.
- **For 0856d: the ghost bar's calls are in `tasks/0856/BARS-API.md`** (`rows_now`, `ghost_new`, `show_ghost`, `hide_ghost`,
  `core.snap_key`), with an example and what 0856d has to decide.
- `blender/name_sheet.py` (new): all names in one draw call; Moves got faster by it too.

**Tested.** Ten random films edited by 25 drags, copies and removals each, built, 158 states compared with the poses and
cameras: all right, and what the ghost showed is what was written. Real app: `ui_test_key_bars.py` 29 checks (new),
`ui_test_anim_bars.py` 24 (as before). Tour stop "Drag a pose on the time line", PC-check line `anim.key_bars`, a guide
section with a picture, both themes looked at.

**Measured** (4-core web machine, no graphics card, 2560 px wide, 60 steps beside 25,000 objects): 1.7 ms a redraw, 2.0 ms while
dragging; about every 2 s one redraw takes ~5.5 ms, when the kept bars are read again. Moves with 30 steps: 2.03 → 0.87 ms.

**The independent tester** (a subagent that did not write it; ~15,000 random drags without a window, ~2,400 in the real app with
lost releases, Esc, undo and a second window): no crash. Put right, each with a test or its script run again: the second
row of a **built** film could not be dragged in a low time line and X there asked to delete Blender's markers (in Moves
since 0480d); an error or a removed scene left the drag stuck; a press in a second window mixed up two drags; Moves could
write into another step when the list changed meanwhile; a key put back made an empty undo step; the last step taken
off left the film built; 3 px instead of ~8 for a move's start; a selected part's own keys took the press on a state's key;
Shift held before the press; bars switched off during a drag. After the fixes its random dragger ran again (States 69 drags,
0 faults; Moves 62, only alarms traced to its script or the same undo notes it gave before; in Moves
films the poses not reached all had another pose step at the same moment: Moves lets steps overlap, as before, and Build
says so; States does not let a drag make that).

**Decided here:** a plain drag never replaces a key, only Ctrl + drag does (and 0856d's drop); a flown camera path is not
copied with Ctrl (it says: use Duplicate); half seconds land on the nearest frame (3.5 s = 3.52 s at 25 fps).

**Open.**
- At 1920 × 1080 the app's default time line has no room for a row of bars (Moves too, since 0480d); it says "Drag the time
  line's top edge up". "More rows" (0856f) should solve it.
- Blender's markers under the bars stand where a step starts, the keys where it ends.
- Not tried: Windows, a real graphics card, playing during a drag, G-code steps dragged with the mouse. 500 steps: ~40 ms a mouse
  move (200: 6.6). In 2 of 1,600 random films the ghost was 0.01–0.03 s off; once a fade behind another step ended with
  length 0 (`key_states.py`, for 0856g).

**Model:** Opus · High, right for this one. **Dumps written again on this branch:** tour, PC check, functions, steps. **Runs:** one lane run (red: two
recorded dumps were older than the tour stop and PC-check line they record; written again) and one `[full run]`.

# 0856e – Real speed, "Machine", "From the state before" (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/gracious-cerf-kczixn`
**Area:** `props.py` (adds: a speed on `FRJoint`; one item at the END of `EASE_ITEMS`, `start_rule` and `length_rule`), `core/step_times.py`, `animation.py`, the step's box and the joint's row in `ui_motion.py`, `fields.json`, tests, tour, PC check, guide. **Not:** the coupling box (0857b), the bars' drawing (0856c)

1. **A speed per joint** (°/s or m/min, in the user's units), empty = unknown. Ready values to pick from, marked as usual values: boom, slew, hoist, axis, door. Cylinders and lead motions work theirs out from their joints.
2. **Length "At real speed":** a move takes as long as its slowest joint needs; the others arrive with it. Changed poses or speeds change the length at the next Build; later steps that follow it move along.
3. **"Faster than real"** on the step when a typed length is shorter than the machine needs, with the seconds it needs. Amber, never refused; nothing when no speed is known.
4. **Motion "Machine":** ramp up, steady speed, ramp down; the ramp in seconds, 15 % of the way as the start value. Exact at both ends; it joins the ways the other motions work (motors, camera path, lead-motion rows where it makes sense).
5. **Starts "From the state before":** the move begins where the state before it on the same track ended, also after a length was typed. The rules of 0856a stay the only judge.
6. Older projects: nothing changes, to the bit.
7. The lift plan's speeds and the Checks (0778) read the same field where they already ask for a speed; no second place.

**Done when:** crane numbers by hand (boom 0.5 rad at 20 °/s = 1.43 s plus its ramps) · an older project's keys unchanged · one green `[full run]`, `changes/0856e.md`, report, queued.

### Report 0856e (23 Dec 2026)

**What there is now**
- **Real speed** per joint (4 Motion > Joints; °/s or m/min in the user's units, 0 = not known) with a small list of usual
  values, marked as such: boom 2, slew 4, rotary axis 150, hinged door 30 °/s; hoist 18, machine axis 30, sliding door
  12 m/min.
- **Lasts: At real speed** – the slowest joint sets the length, the others arrive with it. Worked out for Move joint, Go to
  pose, Back to CAD, Move cylinder, Lift height and Lead motion; a joint that follows another one counts with its own
  speed. A new pose or speed changes the length at once (not only at the next Build) and the steps that follow move along.
- **Faster than real** – the line under the step: "At real speed: 1.69 s (Boom)", or with an amber mark "Faster than real:
  Boom needs 1.69 s". Also for Run motor. Never refused; no line while no speed is known.
- **Motion: Machine** – ramp up, steady, ramp down, exact at both ends; the ramp is 15 % of the step's **time** until its
  seconds are typed. Joints, poses, cameras (move, path), cylinders, lifts, lead motions and their rows, fades, exploded
  views, sequences, motors, weather, vessel at work; on the 3D page too.
- **Starts: From state before** (the brief's "From the state before" was cut off in the panel). The step begins where the
  last related one before it ended (0856a's `related` / `covers` decide); **its length stays its own**, so its end moves
  along. Two steps with the same start count in the list's order, as Build takes them.
- **Lifting plan > Propose** takes the crane's real speeds where given; without any it gives the same plan as before.
- New for b and c: `tasks/0856/KEYS-API.md`, "Real speed" (`real_speed.too_fast` for the bars).

**Checked by hand** – boom 0.5 rad at 20 °/s: 1.43 s steady, 1.69 s with ramps of 15 %, 1.73 s with ramps of 0.3 s, 2.25 s
Smooth. In the built keys the fastest moment is the real speed within 5 % for a pose, a cylinder and a scissor lift (the
last two are no straight line of the angle), within 3 % for the boom alone.

**Older projects** – every keyed curve of the 16 tour sets with every kind of step is the same as on `main` (the frozen step
dump: only the two new, unset fields and the new tour film differ). 60,000 random lists without the new rules: the same times.

**Tested** (4-core web machine): `tests/test_real_speed.py` (40), the lifting plan on every built-in crane (12), 59 test files of
the area, the real-app tests "steps" and "lesson"; PC-check line, tour stop, the crane lesson's last step, guide with pictures.
**Measured** (same machine, 40 steps): the line under a step 0.4 ms a redraw, 1.1 ms when something changed, nothing without a
speed.

**After merging `main` (0857b):** a follower with a curve, two leaders or a stop at its limits counts at its fastest moment too –
checked on that task's test model against its own formulas (carrier between two leaders, bolt at its stop, Geneva wheel).

**Queued with `--as-merged`:** 0856c and this task each added a film to the crane set. In the step dump this film moved from
`animations[6]` to `[7]`, it has 0856c's row "Drawn as", and 0856c's film shows this task's line "Faster than real". No step, stop
or row is gone. The third merge: the same again (the Turntable film `[11]` → `[12]`, 0854b's film `[9]` → `[10]` with this task's line
"At real speed" under its boom step). The fourth: 0856b's "A film with six clicks" stands before this film, so it and the crane films
after it moved one number up, and 0856b's pose steps show this task's line "At real speed" / "Faster than real". Nothing is gone.

**Not as in the brief / open**
- The review's Checks (0778) ask for no speed anywhere today, so nothing reads the field there yet.
- Run motor, a G-code program and an Assembly sequence have their own speed or length: "At real speed" keeps the motor's
  typed time.
- A closed ring's worked-out joints are not checked: only the user's own joints say how long a step needs.
- A Ready-made camera move with "Machine" keeps 0854b's own ramp (1.5 s); its box has no Ramp row.
- Parts moved by hand in a pose have no speed; they arrive with the joints.
- Older apps do not know the three new choices (before the baseline, no upgrade step needed).
- No independent tester (usage): the second AI's review after the merge should try "From state before" with exploded views
  and the lifting plan with slow cranes.
- "Start here after an update" builds nearly every tour model and has little time left under its limit: worth splitting (CI lane). It ran
  out of its 10 minutes twice here; the last full run (51467953379) is green after that one job was run again.
- `ui_test_key_bars.py` (0856c) fails one check on the web machine ("X over the orbit takes the step off"), on plain `main` too;
  green on GitHub.
- Nothing was tried on the owner's PC.

**Model:** Opus · effort High – right for the rules and the curves. **Runs on GitHub:** two green full runs (the first, 51447674092, left one
tooltip the checker could not trace: only the documentation check looks at that – run `tools/tooltip_report.py --strict` before
the `[full run]`; I had, and read past it) after one red (51440320645: the PC check still counted 15 steps
in the crane lesson; "Start here after an update" passed its 10-minute limit – it normally takes ~8, the tour builds were no
slower than on `main`, and it was green the next time in 8.9 min for the piece) and two stopped early by a newer push;
a last one because `main` had changed the followers and two files clashed;
then once more after the train of 24 Dec sent it back: `CLAUDE.md` is `main`'s again (the module notes are in
`tasks/layout/0856e.md`), the joint's box has 0852j's "Find the limits" and below it Real speed, its picture made again;
and once more the same evening (seven code files). New with what `main` brought: a joint that a closed ring works out (0857f) has no
real speed of its own – its field is greyed out and no step waits for it –, and "Move to" in an arc (0854b) takes the step's own
ramp with Motion "Machine", as the straight way does (two new tests, 38 now).
Sent back a fourth time on 25 Dec (0856b landed): the crane lesson has 0856b's step 12 (one click) **and** this task's step, now the
17th; the crane set has both films. The real-app tests "lesson" (55/55) and "lessoni" (40/40) passed on the merged code;
full run 51825697524 green at the first try (27 min). `--as-merged` also covers the lesson's count and this step's number (16 → 17).
Sent back a fifth time on 26 Dec (0835f and 0856g landed): every step kind now has both 0835f's `walk` (the motion check follows
the film) and this task's `ways`; the crane set has 0856g's "A film from saved scenes" after this film, so the crane films moved one
number up once more (`--as-merged`, nothing gone). Two things git merged without a word and the checks found: 0835f had renamed
`lead_motions._start_state`, and a new line of `main` in `vessel_work.py` read the steps with three values where this task keeps
four – Build stopped on a Vessel at work step. Both fixed, two new tests (40 now). For later: `walk` and `ways` say nearly the same
thing; one of them could read the other.
Two `[full run]`s this time: 51885352154 was red on one check only, the number of jobs (179, one over the rule; `main` alone stood
at 178). `TARGET_MIN` 6.5 → 7.0 as the lead's note and 0908a's branch have it, the same lines: 162 jobs, the same planned length.
The second, 51891624280, is green at the first try (44 min, GitHub was short of machines).
(`CLAUDE.md` section 5 still says 6.5: left to the lead, that file sends tasks back.)

---

# 0856g – More kinds on the time line (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (25 Dec) · **Branch:** `claude/zealous-archimedes-jpfliz`
**Area:** `blender/key_states.py` (adds), `ui_add_list.py` (rows), `video.py` and `callouts.py` where a label, card or music needs a time, tests, guide

1. **A saved scene** = its pose, camera, exploded view, weather and sea arrive together: preview all, then drop all, one undo step. What it holds that cannot be keyed (paint scheme, light look) is named. At the film's start it becomes the start scene.
2. **A visibility set** = Show / Hide or Fade for what differs from the state before.
3. **A label "only during this step"**, picture cards, title and end card, music: rows with a start and an end that can be dragged when 0856c is there.
4. Nothing new saved where a setting exists.

## Report 0856g (25 Dec 2026)

**Built.** Four more groups in Add to the animation, all three places of the list:
- **Saved scenes:** pose, camera, exploded view, what is shown, the weather with its wind, how the vessel
  works – all previewed first, then all put in, or nothing. A pose of its own becomes an ordinary saved pose, once. At 0 s:
  the film's start scene. Named as left out, a film has only one: paint scheme, light and background, **the sea state**
  (the brief wanted the sea to come along: no step can change it), ship, date and place, props.
- **Visibility sets** and Everything shown: the fewest Hide / Show steps; Fade beside it. Parts that went by fading come back
  by fading (a Show would leave them see-through).
- **Labels** (only during the step at the playhead / Always), **Cards and music** (pictures, title, end card, music).
- On the time line (States) labels, cards and music are bars under the keys: drag, drag an end, X. They only get rows when
  no key loses its name for it. Nothing new is saved: their own settings are written.

**Also put right** (left open by 0856c): a step that lasts to the end of the film got length 0 when all else ended exactly where
it starts (32-bit rounding). ~55,000 random films after the fix: 0 (before: one in a few hundred to a few thousand).

**Tested.** `tests/test_film_things.py` (17: the built film against random sets; the fewest steps against every way there is on
60 small trees; drags, refusals, undo of an edit meanwhile), the real app `ui_test_add_list.py` 16 → 21 checks (scene, card,
title, music, label by mouse, a drag, X, Ctrl+Z), tour stop "A film from saved scenes" (0 clashes), PC-check line
`anim.film_things`, guide section with two pictures.

**Open.**
- The time line needs more height for the extra rows (0856f "More rows"); it says so when something does not fit.
- The title card stands left of 0 s: scroll to see all of it.
- A visibility set that would need more than 30 steps is refused in words.
- A step without a Label gets one when a label is tied to it (labels find their step by it).
- Not tried: Windows, a real graphics card. No independent tester was used (the brief did not ask; the second AI's review follows).

**Model:** Opus · Medium, right for this one. No subagents. **Runs:** three `[full run]`s: one more after merging `main` once 0856b had landed (the owner's ask); the first was red on four small things (a list item
read after its list grew, twice; the guide file's name; the step dump not written again) – the whole of these tests was not run
locally first.

---

# 0856d – Drag from the list with the ghost bar (brief 26 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** done (26 Dec) · **Branch:** `claude/charming-cerf-mrh3gg`
**Area:** new `blender/ops_add_drag.py`; `ui_add_list.py` (the row takes a press), additive in `blender/anim_bars.py` / `ops_anim_bars.py`; tests, a real-app test, tour, PC check, guide. **Not:** `key_states.py`'s rules, more rows (0856f), a drag out of other windows (later)

Read `tasks/0856/BARS-API.md` ("The ghost bar") and `tasks/0856/LIST-API.md` first: every call is there.

1. **Press a row of "Add to the animation" and drag it onto the time line.** From the first pixels of movement the ghost shows where it lands, what the neighbours become, and the words beside the mouse. Release = `K.add(…, at=t)`, one undo step. **A click without a drag stays exactly what it is today.**
2. **Rules picked by the owner (★):** snaps to half seconds, bar ends and the playhead, Shift = free · a drop on a key replaces it and says "instead of …" · the move fills the gap · near the side the time line scrolls.
3. **Rows without a `Thing`** (saved scene, shown parts, label, card, title, music): a line at the moment, the same release.
4. **Moves or States (lead's choice):** the ghost is drawn in the view that is in use; a drag never switches it.
5. **Finding the time line:** `context.area` stays the panel's: look under the mouse yourself, also in a second window. Let go anywhere else, Esc, right button, undo, another project meanwhile (`LIVE`): nothing happens, no ghost stays.
6. **No room:** below about 1,200 px of window height the time line has no row to aim at. The drag says so in words and what to do (make the time line taller, or click the row), it does not fail in silence.
7. **A big project:** ghost under 10 ms a mouse move beside 25,000 objects and 60 steps, measured; nothing over the whole scene while dragging.

**An independent tester** breaks it: a drag that ends outside the window, two presses, a row whose pose is deleted meanwhile, a film under Build, the smallest window.
**Done when:** ten films made only by drags hold the same steps as the same films made by `K.add` · real mouse drags in the real app (Linux; Windows is the owner's try: steps in the report) · one green `[full run]`, `changes/0856d.md`, report with what 0856f needs, queued.

## Report 0856d (26 Dec 2026)

**What there is now.** In the left panel's **Add to the animation** you press a row, hold the button and pull it onto the time line. The ghost shows where it
lands and what the moves beside it become, the words beside the mouse say the time ("Low at 8 s · the move takes 2 s · instead of …"). Let go: it is there, the film is
built, one Ctrl+Z takes it off. A click works as before. All rows can be dragged, also a second button ("Fade", "Together"); a saved scene, a
label, a card or music shows a line at the moment. All the owner's ★ picks are in.

**How.** The rows stay ordinary buttons. Blender's Python cannot ask where a button is, and a held button tells nobody anything, so each row
carries a small mark that the panel's drawing finds and paints over before it is seen; the drag knows its rows by that. When the marks cannot be read, the rows are
plain buttons again and only the drag is gone. Notes: `tasks/layout/0856d.md`.

**Measured (this 4-core Linux machine, software graphics).**

| What | Number |
| --- | --- |
| What a mouse move of the drag costs beside 25,027 objects and 60 steps (75 moves in each view) | 2.4 ms on average; the slowest one 8 ms in States, 10 ms in Moves |
| Drawing the bars with the ghost there | 1.3–1.8 ms on average, worst 4.3 ms |
| Finding the rows at a draw of the panel | 2.7 ms on average, worst 4.0 ms |

The average is well under the 10 ms asked for. A single move can reach or pass it (an earlier run had one of 17 ms). Not measured on Windows or with a graphics card.

**Tested.** 26 tests without a window, among them ten films made only by drags = the same films made by `K.add` (steps, times, rules). Real app `add_drag`: 37 checks with
simulated events. With real pointer events on Linux: drops, clicks, Esc, right button, second window, text sizes 0.6–2, panels 250–720 px.

**The independent tester** (a subagent that did not write it) tried it in the real app and found nine numbered faults, the last a list of small ones; all of my own tests had passed. Put right, each with a check: a click near "Fade" took the wrong
one of the two buttons (up to 87 px off in a wide panel) · the wrong row beside a half scrolled-out one · the marks were seen at cut-off rows and at small text sizes · the row's tooltip stood over the view
during the drag · a time line folded to its header was silent and dropped unseen at the window's bottom edge · a second window's panel was dead for up to 30 s · words in the status bar could stay ·
back onto the row after the time line added a step · let go beside the time line, over its channel list, dropped · the ghost's name in Moves was not the bar's.

**Left as it is:**
- After 30 s without any mouse move over the panel, the drag needs one small move first (Blender does not save by itself while something watches the mouse). A click works.
- Ctrl+Z while a row is held does nothing; Esc stops the drag.
- While the film plays rows cannot be dragged; the panel says so.
- A film under Build: a build runs in one go, no mouse event comes in between – not tried with a real mouse.

**Also put right:** Ctrl + dragging a weather's key on the time line stopped with an error (0856c).

**For the owner to try on Windows (3 minutes):**
1. Open a machine with at least one saved pose, for example the test tour's crane. Drag the top edge of the time line up a little.
2. Left panel: open **Add to the animation**.
3. Press a pose, hold the mouse button and pull it down onto the time line. The row is green, the pointer is a closed hand, and over the time line you see a see-through bar and words with the time.
4. Let go. The key stands there, the row has a tick. **Ctrl+Z** takes it off.
5. Drag it again and press **Esc** before you let go: nothing is added.
6. Click a row without dragging: it goes to the playhead, as before.
7. If you use a text size other than 100 % in Windows: look at the right end of the rows. There must be **no** small red or orange marks. If there are, please send a screenshot.

**What 0856f (More rows) needs:**
- When a drag has no room it says `core/add_drag.NO_ROOM` ("the time line is too low to show it: drag its top edge up, or click the row"), and for a folded one `FOLDED`. A "More rows" button should be named in both.
- The limit is one row: `region.height − (TOP + BOTTOM) × scale < ROW_MIN × scale` (`AddDrag.over`). A ghost whose track has no row gets a free one or the last (`anim_bars.ghost_new`).
- A drag without a mouse for tests: `ops_add_drag.held(scene, row, seconds, Line(height=…))` → `.ghost`, `.drop()`.
- Do not change the row's layout in `ui_add_list.draw_group` without the real-app test `add_drag`: the split 0.76 and the cell at the end are what the drag finds the rows by.

**Checked for others:** nothing of the demo kit's `uses` was renamed.

**Runs:** one `[full run]`: every test passed; one job hung 15 minutes while it fetched the code (before any test) and was run again alone. **Model:** Opus · High, right: the button problem needed many tries with a real pointer. One subagent (the tester); its worktree is removed.

---

# 0856f – More rows (brief 26 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium (the lead's change from Sonnet: it changes the window's areas, and that has stopped Blender before) · **Status:** done (26 Dec 2026) · **Branch:** the session's
**Area:** the time line's header button, `blender/anim_bars.py` and `core/anim_bars.py` (how many rows, how high), `core/add_drag.py` (two sentences), the call into `blender/areas.py`, tests, a real-app test, tour, PC check, guide. **Not:** `key_states.py`'s rules, the row layout in `ui_add_list.draw_group` (0856d finds its rows by it)

Read the end of report 0856d ("What 0856f needs") and study 0601's findings, table row D3, first.

1. **A button "More rows" in the time line's header.** One click makes the time line high enough for a row per track, about 98 to 280 px at 100 % text size and never more than half the window; the same button, then "Fewer rows", puts back the height it had.
2. **Remembered per user,** not in the project. A height the user drags himself wins and is not changed again behind his back.
3. **High enough = one row per track,** also for labels, cards and music (0856g); what still does not fit is said in words, as now.
4. **At 125, 150 and 200 % text size too:** at 200 % there were no bars at all in the study.
5. **The two sentences of the drag** (`NO_ROOM`, `FOLDED`) name the button.
6. **Areas:** only through `blender/areas.py`, from a timer, in separate steps (CLAUDE.md section 8). Never while a drag, a Build, a render or the film runs. A second window, another workspace and the Client view stay as they are; a time line that was folded or closed opens.

**Done when:** a real-app test presses it 50 times in both directions, with undo and a change of workspace in between, and drops a pose onto the fifth row afterwards · opening it takes under 2 s on the web machine · short numbered steps for the owner's try on Windows in the report · tour stop or a line in the existing one, PC-check line, guide · one green `[full run]`, `changes/0856f.md`, report, queued. No pictures for his OK.

## Report 0856f (26 Dec 2026)

**What there is now.** The time line's header has **More rows**, at its left beside Add. One click makes the time line high enough for a row per track, with
labels, cards and music; the button then says **Fewer rows** and puts the old height back to the pixel. The same button stands in 6 Animation
under "Steps on the time line": it also brings back a time line that was closed. The words of a drag without room name the button.

**How high.** 280 px at 100 % text size, more when the film's rows need more, never over half the window. Where full rows fit, every track gets a row
of its own; on the low time line the rows are as before. What still does not fit is said in words.

**Remembered per user** (a small file in the settings folder, nothing in the project). A project opens as the user last chose. A height dragged by hand
stays until the button is pressed again; other projects then open with the height they were saved with.

**How.** Blender lets no script drag an area's edge. `areas.move_edge` splits off a strip and joins it to the other side, one small step at a time from
a timer. The strip is always the smaller half, so the 3D view and the time line stay the same areas: zoom, panels and what points at them are kept.
Notes: `tasks/layout/0856f.md`.

**Measured (4-core web machine, software graphics, 1920 × 1300).** One press: 0.7–1.0 s; 1.3 s in the middle and 1.95 s at worst with other tests running
beside it. Not measured on Windows or with a graphics card.

**Tested.** 23 tests without a window (every height the edge can be asked for; four text sizes; 60 tracks). Real app `more_rows`, 37 checks: 50 presses in both
directions with 7 undos and 5 changes of Blender's workspace in between, a pose dropped with the mouse on the fifth row, 125 / 150 / 200 % text size,
folded, closed, dragged by hand, Blender's editors shown beside the view, a second window, film playing, full screen, Client view, two projects opened.
PC-check line `anim.more_rows`; a line in the tour stop "Drag a pose onto the time line"; guide "More rows".

**Found on the way.** At the header's right end the button was cut off at 200 % text size (seen in the picture): it moved to the left. Some heights could
not be reached at large text sizes (found by the test of the edge): put right.

**For the owner to try on Windows (2 minutes):**
1. Open a machine with an animation, for example the test tour's crane.
2. In the bar at the top of the time line, left, press **More rows**. The time line becomes about three times as high, each track has its own row, and the
   button says **Fewer rows**.
3. Press **Fewer rows**: the time line is as low as before.
4. Drag the top edge of the time line to a height you like. Press **More rows**, then **Fewer rows**: your own height is back.
5. Press **More rows**, close the app, start it and open a project: the time line is high.
6. If you use a text size above 100 % in Windows: do step 2 there too. All bars must show their names.

**Left as it is:**
- When the editors over the time line are not as wide as it (a layout made by hand), the button is grey and says so: drag the edge.
- A project window with the choice "More rows" opens with a high time line also when it has no film yet.
- No strip can be lower than Blender's header, so a short way goes a little too far first and then back (seen as a small jump).

**Checked for others:** nothing of the demo kit's `uses` was renamed. No independent tester (the brief asks for none).

**Runs:** two full runs; the last one, 51979210018, is green after one piece was run again.
- A first `[full run]` push was replaced within minutes: conflict markers had got into the generated tour list.
- 51973836681 was red because of this task: a search question did not find its section; the button needed a window where a test draws the panel
  without one; the recorded step boxes (`steps_0585g`) lacked the new button (written again: one line more in each of 375 boxes, nothing else
  differs); the real-app test ran on GitHub's 1800 × 2600 screen, where every row fits from the start (now 1920 × 1300).
- In both runs test suite 36 was stopped at GitHub's limit of 15 minutes. In the second run only that piece was run again: green in 12.3 minutes.

**For the lead – test suite 36 can stop any task's run.** It holds `test_web3d_lifting.py` and `test_tour_clash_5.py`. It is planned at 7.4 minutes from
recorded times (209 s and 168 s); the runs of 26 Dec needed 237–337 s and 369–540 s, on other tasks' branches too (784 s of processor time for the
clash file in 51976991382, 794 s here). Not changed here: recording the times again deals out the pieces anew for everybody.

---
