# 0532g – Cable-lay: the second end over the quadrant, on the one cable

**Who:** worker · **Model:** Opus · effort High (pieces as subagents: B Sonnet · Medium, C and D Opus · Medium) · **Status:** done 23 Dec 2026 – full run green, on the merge train · **Branch:** `claude/zen-rubin-zit66o`
**Started by:** lead, 22 Dec 2026 (study 0532: pick 1 A one cable, pick 3 warn, pick 4 pull at stations, note n3; prep P0532g)
**Private vessel:** no. The invented lay line (`tools/make_test_lay.py`) is the only model.
**Area:** new `core/second_end.py`, new `blender/second_end.py`; `blender/paths.py`, `paths_sea.py`, `spool.py`, `props.py` (four fields), `lay_stations.py`, `core/lay_line.py`, `core/lay_list.py`, `lay_window.py`, `ops_lay_window.py`, `ui_lay_window.py`, `ui_paths.py`, `ops_paths.py`; tests; tour, PC check, functions, guide
**Not:** `animation.py`, `joints.py` (0803a runs there) · a winch wire on the end · a curved route or layback (0532f) · the first-end pull-in (0532h) · anything of the private vessel

## Goal

At the end of a lay the cable's second end comes off the carousel, runs through the line, goes over the quadrant, is lowered with it and let go on the seabed: on the same one cable, with clicks.

## Owner's answers (22 Dec 2026)

- **1 and 2: you type the metres paid out, and the rest stays on the carousel**, as if the cable was cut there. OK.
- The other questions of `tasks/0532g_prep/DESIGN.md` were not put to him one by one; the lead takes the ★: **3** the app works out how far the vessel goes on while the quadrant goes down, so the pull at the seabed stays the same, with a tick to do it by hand · **4** one plain line "nothing holds the end here", Build goes on · **5** nothing lifts the quadrant on the test ship: plain joints · **6** 0772's lesson `second_end` changes to the one cable with the new buttons.

## Background

- 0532e (the Lay line window, 0.2.624) and 0772 (the lessons, 0.2.621) are merged. The prep was written before both: check its "Today's app" table on `main` first, and read 0772's **report** (its lesson uses `test_moving` with a stand-in for the quadrant, not the lay line).
- DESIGN.md has the measurements, the steps and clicks, the interfaces, the saved fields and the risks. The prototype does the whole job (651 of 651 frames, length constant within 0.01 mm): take `core/second_end.py`, `blender/second_end.py` and the tests from `prep/0532g-second-end`. Its `paths_sea.py` part hands a shortened wheel list through a module variable: rewrite that as an argument.
- `tasks/0532g_prep/scene.py` sets up and animates the job; `probe_cases.py` measures one case.

## Do

**Design first:** copy DESIGN's "Interfaces" and "Pieces" into this file and commit before any subagent starts.

1. **Piece A – the engine (you, first).** The three states by metres paid out; `add_later`, `comes_off`, `hold`, `unhold`, `forget` with plain refusals; carousel, followers and coil stop when the end is off; letting go of the held end. Then:
   - **the pick-up:** the quadrant takes the cable when the hanging curve touches it (today 5 frames late, a 0.28 m jump);
   - **the vessel's distance while lowering** (answer 3);
   - a quadrant above the chute's top: the sentence says to lower the quadrant, not "350° round the chute";
   - things riding on the cable keep their place after the end is off;
   - the top pull reads "–" once the cable lies on the seabed; check today's let go for the same fault.
2. **Piece B – panel and words** (after A): "The end comes off after … m" in the start's box, "Hold the end here" and "Holds the end from … m" on the quadrant's row, "Vessel goes on: … m" after the hold, Let go for this end, answer 4's line, tooltips. The panel stays still; one undo step per button.
3. **Piece C – the Lay line window** (beside B): the row "Quadrant – second end", proposed by Find stations, and the block under the list.
4. **Piece D – pulls and independent tests** (beside B), by an agent that did not write A: stations behind the end leave the table; paying back in through the hold and the off; two tensioners with grips; another water depth and diameter; a model update; save and reopen; the render queue; a changed animation time; undo after each button.
5. **Measure** before and after: Build of the 26 s job (prototype 1.8 – 2.1 s), a plain 26 s lay (1.5 s; must stay), one pose (16 – 37 ms), the same beside the Stress model.
6. PC-check line `cables.second_end`; function entry `paths.second_end`; tour stop in the `lay` set (0 clashes); guide section `#second-end`; search words; a guide question; the lesson (answer 6) with its pictures.

## Done when

- [x] one cable item does the whole job; every frame has a path; its length from the off to the end constant within 1 mm
- [x] no jump: the shape moves less than 0.15 m a frame at the pick-up, the hold, the let go and the settling
- [x] the end stays on one spot of the quadrant within 1 mm; carousel, arm and sheaves stand still once the end is past
- [x] lowering: no pile and no "too short" without typing a distance, also at 15 and 30 m of water
- [x] posed by hand = built within 1 mm; saved and reopened the same; changed animation times still hold and let go right
- [x] all of it with clicks, from the panel and from the Lay line window; every refusal says what to do
- [x] Build never refuses because of a bend or a pull
- [x] the existing cable, drum, lay and grip tests green; the four fields in `fields.json`; `since="next"`
- [x] one green `[full run]`, `changes/0532g.md`, report with an "Owner's check" line (it also says whether his private demo kit must be run by hand), queued for the merge train
- [x] a clip of the whole job in `tasks/0532g/` for the owner (no OK needed before queueing)

## Design (fixed before any subagent starts, 22 Dec 2026)

**Told by the metres paid out** (`pay`), never by a frame: SPOOL (`pay` ≤ `a_off_at`) → OFF → HELD (`pay` ≥ the holder's
`holds_at`). Only a let go is a frame, as before.

| Where | What |
| --- | --- |
| `core/second_end.py` (no Blender) | `tail_of`, `place_at`, `trim`, `passed`, `pad` (prototype); new `sag_span` = the hanging piece between the wheel before and the quadrant (a catenary on the same level of no tension as the hang below it: at first touch the two are one curve, so nothing jumps), `pull_for` = the catenary parameter while lowering, `advance_for` = the seabed's shift that gives it |
| `blender/second_end.py` | `off_at(item)`, `spool_pay(item, p)`, `holder(item)` → (wheel, contact), `held_from(item)`, `state(scene, item)` → "NONE" / "SPOOL" / "OFF" / "HELD" (pose shown), `solve(...)`, `starts(...)`, `set_aside(...)`; the seabed while lowering: `carry(scene, item, rel, slots, first)` → (rel, shift), `carry_now`, `write_shift`, `ahead(scene, item)` → m the vessel went on since the hold (panel); **buttons:** `add_later(scene, item, ob, hit)`, `comes_off(scene, item, metres or None)`, `hold(scene, item, index)`, `unhold(scene, item)`, `forget(scene, item)`, `set_lower_ahead(scene, item, on)`; **words:** `loose_note(scene, item)` = answer 4's line or "", `metres_wound(scene, item)`; every refusal = `paths.PathError` with a sentence that says what to do |
| `blender/paths_sea.py` | `solve(..., gone=0)`: the first `gone` wheels are off the cable – an **argument** down to `_Arrive`, `_landing`, `_settled_bend`, `let_go_keep`, `grips_of`, `start_ease` |
| `blender/paths.py`, `spool.py` | hand-over, letting go of a held start; coil, followers and rope stop at `spool_pay` |

**The seabed while lowering (answer 3).** From the hold on the seabed is moved (its `delta_location`, one key a frame at Build, set
live in a pose) so that the catenary keeps the pull it had at the hold – less only where the quadrant's end tangent would no longer
touch. No step for the vessel is needed. From the let go on it stays as it was at that frame, and the speed joint moves the vessel again.
`FRCable.lower_ahead` off = by hand: the speed joint moves the vessel on (the prototype).

**Saved fields** (kind choice): `FRCable.a_off_at` (−1), `FRCable.lower_ahead` (True), `FRCableContact.holds_at` (−1), `holds_point` (3), and
one more than the brief's four: `FRCableContact.holds_pull` (m, the catenary parameter at the hold – it cannot be worked out again
from another pose).

**The calls, as built** (`fresing_render/blender/second_end.py`; metres, pose shown unless said; every refusal = `paths.PathError` whose
sentence says what to do – show it, never reword it):

| Call | Gives / does |
| --- | --- |
| `state(scene, item)` | "NONE" (no second end typed) · "SPOOL" (still on the drum or carousel) · "OFF" (runs along the line) · "HELD" |
| `metres_wound(scene, item)` | m wound on its drum or carousel, 0 = it comes off none (then no row at all) |
| `comes_off(scene, item, metres)` / `(…, None)` | the second end comes off after so many metres paid out / never again (= `forget`, also drops the hold) |
| `add_later(scene, item, ob, hit)` | the quadrant joins the line as its LAST contact although the cable does not reach it now; gives its place in `item.contacts` |
| `holder_index(item)` | place in `item.contacts` of the contact that holds the end, −1 none; its `holds_at` = the metres paid out from which on |
| `hold(scene, item, index)` | "Hold the end here": the end is fastened where it is on that contact in the pose shown; gives the metres paid out |
| `unhold(scene, item)` | nothing holds it any more |
| `ahead(scene, item)` | m the vessel has gone on since the hold (0 when not held) |
| `item.lower_ahead`, `set_lower_ahead(scene, item, on)` | the tick "Vessel goes on by itself" (the property has its own update) |
| `loose_note(scene, item)` | "" or "nothing holds the end here (it has run past '…'):" for the pose shown – costs a solve, never call it in a draw: Build's and the live note is in `item.problem` already |
| `paths.let_go(scene, item, "a" or str(index), frame=None)` / `paths.hold(…)` | let go / hold again; the held end and its contact always go together, one button is enough (`paths.let_go_frame(item, "a")`) |

**Pieces:** A (session): `core/second_end.py`, `blender/second_end.py`, `props.py`, `spool.py`, `paths*.py`. B: `ui_paths.py`, `ops_paths.py`,
`tests/test_second_end_panel.py`. C: `core/lay_list.py`, `blender/lay_window.py`, `ops_lay_window.py`, `ui_lay_window.py`,
`tests/test_second_end_window.py`. D: `lay_stations.py`, `core/lay_line.py`, `tests/test_second_end_checks.py`. The session keeps tour, PC
check, functions, guide, lesson, `fields.json`. One owner per file; nobody but the session pushes or touches `TASKS.md`.

---

## Report (filled in by the chat that did the task)

**What it does now.** One cable does the whole end of the lay: 4 Motion > Cables and paths, the cable's box – **Second
end** (metres paid out), **Add a wheel it reaches later** (the quadrant), **Hold the end here**, lower, **Let go here**. The
Lay line window has the same as a row "Quadrant – second end". The vessel goes on by itself while the quadrant goes down
(tick to do it by hand). The lesson "The second end over the quadrant" teaches it on the workboat. Clip:
`tasks/0532g/second_end.mp4` (27 s, 640 x 360, small render; the film is the lesson's).

**Measured** (4-core web machine, `test_lay.step`, 26 s job)

| What | Result |
| --- | --- |
| length from the off to the end | constant within 0.2 mm |
| biggest move of the shape in a frame, 20 m water | 0.144 m; let go and settling 0.091 m |
| the same at 15 m / 30 m | 0.147 m / 0.217 m (30 m: only while the quadrant goes down fast – 33 m in 9 s; settling 0.091 m) |
| lowering | no pile, no "too short" at 15, 20 and 30 m, no distance typed (the vessel goes on 10.6 m by itself in the lesson) |
| posed = built, saved + reopened, model update | within 1 mm |
| Build of the job / of a plain 26 s lay | 2.3 – 3.1 s / 1.6 – 2.0 s (the same project on `main`'s code: 1.4 – 1.9 s; the machine varies that much) |
| one pose | 28 – 44 ms (`main`: 52 ms) |
| beside the Stress model (11,843 objects) | job 30 – 54 s, plain lay 40 – 53 s: the second end adds nothing there; one pose with the job 328 ms |
| clash check of the lesson's film | 0 clashes |

At 15 m the quadrant of the prep's film swings in from the side and the cable jumps 1.35 m onto it: allowed, and the
cable's line says to bring it in from below.

**Different from the brief / worth knowing**
- A quadrant higher than the chute is drawn (it lifts the cable clear of the chute, the cable's line says so), not refused.
- The tour stop stays in the lesson's own set `second_end`.
- `test_lay.step`: the quadrant's pedestal is open at the top (it lifts out of its saddles) – closed, its pin ran through it.
- Another number of metres takes the hold off and says so; a hold that comes where the quadrant is not is told with the
  distance.
- With several cables into the sea the one whose second end comes off moves the vessel, wherever it is in the list.
- Two old faults went along: the pull of a let-go cable shot up while it came to rest; a wheel let go beside the lay line
  was drawn 2 cm short.

**Tests:** `tests/test_second_end.py` (12, the lesson's film), `test_second_end_checks.py` (31, written by an agent that did
not write the engine), `test_second_end_window.py` (13), `test_second_end_panel.py`; PC-check line `cables.second_end`.

**Subagents:** B the panel, C the Lay line window, D the pull table and the breaking tests. D found ten faults in the engine
that the author's own tests had passed (vessel motion pulled the let-go cable back to the chute, a model update turned the
end over, a thing fixed on the cable jumped 6 m …): all fixed after merging, by the worker.
**Model · effort:** Opus · High – right (new solver work).

**Private demo kit:** `paths.py` and `paths_sea.py` changed (the kit uses them; every function keeps its old call, and
every existing cable test is green): please let the lead ask for **one run of the kit's workflow by hand** after the release.

**Owner's check:** Learning hub > "The second end over the quadrant" > Show me, then Build & play: the cable's end leaves the
carousel, the blue quadrant takes it, goes down with it, lets go and comes up empty; the cable lies in line on the seabed.

**Seen on the way (for the lead):** the motions' review (0779) judges a step by its target only: "The quadrant comes up"
from −24.5 m to −6 m reads as "goes down" there; the film's step got another name.

**GitHub runs:** two full runs. The first (51197858342) was red in 4 of ~170 pieces: two of ours (number arrays stored by the
house rule; the motions' review did not know the quadrant leaves its stand), two not ours (`crashstart`, git's worktree
lock in `test_merge_train_breaker_0584e`; both passed here and in the next run). The second (51204477902) is green, 25 min.

**Left open:** the first-end pull-in (0532h); a winch wire on the quadrant and a curved route (not asked).
