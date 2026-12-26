# 0829c – group "review": 0776, 0777, 0778, 0779, 0780, 0783, 0784, 0785

Run on the working tree (main, bpy module, Linux). Each script runs by itself:
`~/venv/bin/python tasks/0829/c/review/<script>` (`_env.py` = the shared start). No real-app window was used.
Kinds: W wrong result · C crash · K words.

## By the way – not one of these merges, but the worst thing found

**B1 · W · `blender/copy.py:1562` (task 0551c, on main since 14 Dec 2026).** A project with ONE saved paint scheme cannot be
pasted into another project, and "Add model from project" of it fails: "bringing the model failed (…FRSchemeLook.color
expected a string type, not tuple); nothing was added". `tuple(lk.color)` on a text field.
User: 3 Looks, save the scheme, save, Ctrl+C the model, open another project, Ctrl+V.
`bycatch.py` → without a scheme both work (24 objects); with a scheme both FAILED.
Fix: `"color": lk.color`, + a test with a scheme. Files: `blender/copy.py`, its test.

## 0776 lasting ids + review folder (0.2.606)

1. **W · `core/review_store.py` (`Store.append`, `Store.__init__`), callers `blender/review_try.py:757`,
   `blender/review_motions.py:1485`, `:1665`.** Marks and "applied" records go into ANOTHER project's review folder. Save
   As over the place of another project (or a new folder put beside it): the list says "holds another project's review
   notes", but Mark and Apply write there all the same and say it went well. Only the cards (`_write_held`) ask first.
   `folder.py` F2 → other's file 1 line → 4 lines; this project's id e5b9…, the folder's 9b4b….
   Fix: `store()` refuses when the folder's id is not the project's (one place, all callers). File: `blender/review_things.py`.
2. **W · `blender/review_things.py` `store()` (the stamp).** A new project saved under the name of a deleted one takes over
   the old project's folder and its id, only by the list being drawn (`make=False` stamps too); nothing is said.
   `folder.py` F3b → own id '' before, the old folder's id after a refresh.
   Fix: stamp only when this call made the folder; an unknown folder is said, as in 1. File: the same.
3. **C/W · `core/review_store.py` `read_lines` (the `except`).** One line nested very deep (a damaged or strange notes
   file; 200 kB, under the line limit) raises RecursionError: ALL marks go ("could not be read"), instead of one line
   left out. `folder.py` F4. Small. Fix: catch RecursionError there (`shot_proposals.taste` does). File: the same.

## 0777 try and gate (0.2.618)

1. **W · `blender/clip_file.py` `flush` (called by `_before_load` and `_poll`).** A tried value leaves the project by Copy.
   Copy writes its file only later (task 0708); the gate looks when Copy is pressed.
   User: Ctrl+C the crane; try "highest 80°"; open another project (or press Paste in a second app window); Ctrl+V.
   `gate2.py` G1 → Boom was 37.6°, pasted as 80.0°, no try open or mentioned there. (Copy during the try is refused.)
   Fix: take the try out round `_write_blend` (as the save handler does), or let `open_try` flush a waiting Copy first.
   Files: `blender/clip_file.py`, `blender/review_try.py`.
2. **W · `blender/review_try.py:497` `blocked`.** The gate looks at one scene only. A second scene that shares the objects
   (Blender's New Scene > Linked Copy, Full access) shows the tried axis, and render, queue, Build and export there are
   not stopped. `gate2.py` G2 → blocked(B) = '', the shared joint frame is turned round in B. Rare.
   Fix: for an axis / flip try ask every scene that holds the joint's frame. File: the same.

## 0778 motion checks (0.2.617)

1. **W, says a fault where there is none · `blender/review_motions.py` `_promises` (`last = 0.0`).** The start of a step
   "From where it is" is taken as 0 unless a Move joint step for the same joint came before. So a correct "Boom goes
   down" is a red "The wrong way round: … should go down, but 'Boom' goes up" when the boom got up by (a) Go to pose,
   (b) standing there now, (c) a lead motion. The film is right: built, 0 → 35 → 10°.
   `motions.py` M1, M1b, M1c → problem each time. Following the advice (turn the joint round) would break a good project.
   Fix: walk the steps as Build does (start at `joints.get_value`, take POSE / LEAD / MECHANISM / CYLINDER along). File: the same.
2. **W, "fine" when it is not · `_step_windows`, `_step_checks`, `_asks`.** A Go to pose step moves nothing for the checks.
   - M2: a pose step (0–2 s) and a Move joint step (0–2 s) on the same boom → "Inside the limits, and nothing else moves
     the same joint at that time"; nothing under "against each other".
   - M3: a pose at 35° with the limit now at 20° → "they are enough for what the film asks"; Build itself warns
     "Clamped by the joint's limit at 20° – the step takes 'Boom' to 35°".
   Fix: POSE in `_step_windows`, `_asks`, `_step_checks` (values from `states.pose_targets`). The same gap makes
   `elsewhere_in_the_film` blind to poses and lead motions (read, not run). File: `blender/review_motions.py`.
3. **K/W small · `core/review_checks.py:279` `_WORDS`.** Any "up" / "down" in a joint's name is a promise: "Hold down lever"
   that rises is a red problem; "Pick up arm", "Set up slide", "Shut down lever" are read so too. Dutch and German names
   ("omhoog", "hoch") promise nothing. `motions3.py`. Fix: a joint's NAME only gives "look", a step's label a problem;
   add the NL / DE words. File: the same.

## 0779 review motions in the app (0.2.631)

1. **W · `blender/review_marks.py` `mark` + `review_things.state`.** After Save As under a new name (an everyday "v2") every mark
   is gone. The line that says where they are stands only until the next click on Mark: that makes an empty new folder
   with the same id, and from then on nothing tells the user that the earlier marks exist.
   `folder.py` F1 → Boom stands; after Save As none + the line; after one new mark only Trolley, line ''.
   Fix: at Save As offer to copy the review folder along, or let Mark ask while the "not beside it" line stands. Files:
   `blender/project_name.py`, `blender/review_things.py`, `blender/review_marks.py`. (Partly by design, DESIGN.md:323: the
   lead decides.)

## 0780 proposals on cards (0.2.636)

Users reach this today only with the example cards; both matter before 0781 (the link) ships.

1. **W · `blender/review_proposals.py:775–777`.** An Accept that is refused still takes the built film off. The keys are
   cleared before the card is tried and are not in the undo list; the answer says only "There is a joint called 'Swing'
   by now: skip this card". No undo step, no word about the film. `cards.py` C1 → film built True → False, steps [].
   Fix: check free names and parts first; clear the keys only when every record can be made, or build again. File: the same.
2. **W · `blender/helper.py` `Project` / `Sink` (the project is known by its scene's NAME).** A helper's conversation begun in
   one project makes its card in the next opened one: both scenes are called "Scene". `cards.py` C4 → True.
   Fix: the session keeps the file and a load count, and refuses after a load. Files: `blender/helper.py`, or 0781.
3. Small, the app's own rule: "hide COVER" accepted while a film is built shows again after Stop, the card stays
   "accepted". By hand it does the same. `cards.py` C3. Fix: say it in the card's notes.

## 0783 add-on guard (0.2.613)

No fault proven. Read whole; see "Suspected" and "Not looked at".

## 0784 propose three shots (0.2.615)

1. **W small · `blender/cameras.py:184, 192` (0.1 m floor in `fit`).** A small part is not framed: the camera never comes
   nearer than about 10 cm. A 30 mm model fills 48 % / 62 %, an 8 mm one 13 % / 17 %, where the rule is 70–85 %;
   nothing is said, and `rules.check_framing` is only asked in tests. The floor is older than 0784 and also holds for
   Add camera. `shots.py`. Fix: the floor as a share of the model's size. File: `blender/cameras.py`.

## 0785 looks from words (0.2.614)

At import the words are applied without a preview, so 1–3 paint at once. All in `core/look_words.py`; `words.py`.

1. **W · `plan()`.** A part name of two words is read as two parts, mostly silently:
   "window frames black" → also MAIN FRAME and BOOM · "boom cover red" → the boom + every cover and guard ·
   "motor guard RAL 1023" → the motor too · "wheel nuts black" → the wheel + every bolt · "cylinder pins black" → the
   barrel too · "cover left yellow" → all covers + LADDER LEFT · "hose reel grey" → the hose too.
   Fix: words side by side with no comma / "and" are ONE name first; only when no part has both, take them apart and say so.
2. **W · `NEGATION` (line 141).** Words that take something out paint the opposite: "don't paint the covers red" and
   "never …" → covers red. "everything grey excluding / apart from the boom", "alles grijs uitgezonderd de boom",
   "alles grau bis auf boom", "alles blau ausgenommen boom" → the boom is painted too. Said only as "not understood: … (the
   rest of this piece is used)". Fix: add them; a piece with an unknown word beside "everything" is refused.
3. **W · the order decides.** "guards yellow, motors blue" → MOTOR GUARD blue; "motors blue, guards yellow" → yellow.
   Fix: the last word of a part's name (what it is) beats an earlier one.
4. **W small · `_has_word` (line 182).** Word ends count: "tables yellow" → ADJUSTABLE FOOT yellow, silently. Fix: a
   list of ends that are no compound (-able).
5. K small: "all parts blue" is not understood as everything (asks "which parts?").

## Checked and held

- 0776: ids after Copy / Paste beside itself (new ids, the mark stays on the original); a half last line, and a line
  written after it; a second writer's rules (read).
- 0777: Copy, Save and undo-step buttons during a try; `gate.py` lists the 401 ungated buttons – no other writer of the
  model found in it by name.
- 0778: English way words with the joint really turned round → problem, rightly.
- 0779 / 0780 Client view: Mark, Try, Accept, Skip, Accept all refused, marks and remarks not shown, the test move leaves
  the pose and the saved file as they were.
- 0780: five light looks, six places, sun heights 0 / 5 / 89 all read back; out of range refused before a card comes.
- 0784: 80 mm to 800 m, 240 m long and thin, a 127 m mast, 5 km off the origin, 20 m under the floor: every rule kept.
- 0785: RAL 50100 / 501 / 5O10 refused; RAL5010 / RAL-5010 read; "frame rot" red; "everything white, frame blue".

## Suspected (not proven)

- 0783: an add-on switched on later than ~20 s after the start gives no line until a project is opened (the Client view does
  look again). A port closed again keeps its line until the next load. Read in `addon_guard.line()`.
- 0780: `_set` for step / lead / cylinder fields has no way back when the value read back differs (a clamped value would
  stay, "The app kept …", no undo step). No tool that reaches it with such a value was found; `propose_fix` could later.
- 0776: a review folder on a share that cannot be listed (`os.listdir` raises): caught by the callers read.

## Known open points counted (from the reports, not findings)

0776: 3 · 0777: 1 · 0778: 5 · 0779: 3 · 0780: 3 · 0783: 0 · 0784: 2 · 0785: 3.

## Not looked at

Windows itself (hard links, append from two programs, the port table: X, not run); the real app with a window (clicks,
keys, Ctrl+Z by hand); a model update between card and Accept, and marks over a model update (my call was wrong, the
author's tests cover the ids); speed; tour stops, PC-check lines, guide texts and `fields.json` (kind M); the two
0779 lines with cables, G-code and milling.
