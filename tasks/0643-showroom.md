# 0643 – Background: showroom / exhibition stand

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, on the merge train (23 Dec 2026) · **Branch:** `claude/sharp-franklin-tdvl1f`
**Started by:** lead, 22 Dec 2026 (study 0570, the owner's pick next = fabquay + showroom)
**Area:** new `core/showroom.py` and `blender/showroom_looks.py`; one new kind in `core/surroundings.py` and `blender/surroundings.py`; tests
**Not:** the brand kits themselves (`core/brand.py`: read only) · the halls and the quay · screens as such (0579)

## Goal

One click puts the machine on an exhibition stand in the company's own colours and logo, ready for a sales picture.

## Background

- Study 0570, row 8: the studio, a stand floor, walls carrying the brand kit; small effort. The study's rule was: only the choice and the brand kit are stored.
- A background is a `Kind` in `core/surroundings.py` `KINDS` with a number that is stored in projects: **add at the end, the next free number, never a renumber; yours is 12, 0639a's is 11 (lead, 22 Dec), whoever merges first** (0639 – 0642 will add theirs too: look at `main` first).
- A brand kit has `logo`, `color1`, `color2`, `font`, `contact`; `brand.all_kits` always has the shipped one.

## Do

1. **The stand,** sized from the machine: a floor with an edge and a joint pattern, a back wall and one side wall, a light frame above. Room to walk round the machine. Fits a 1 m and a 40 m machine; above that a hall floor without walls.
2. **Three styles** in one list: Clean white · Dark with light lines · Wood and plants (plants from the app's own).
3. **Brand:** the logo on the back wall at a sensible size, `color1` on a wall band, `color2` on the floor's edge, the contact line small. No logo: the kit's name as text. A setting picks the kit; start with the project's own.
4. **Light:** a soft light for the stand, so the machine stands out from the wall. The logo stays readable and its colours stay the brand's (white balance and exposure checked, numbers in the report).
5. **Things around,** one tick, off at the start: counter, two stools, a leaflet stand, one person.
6. The wall never stands between the camera and the machine: walls seen from behind are not drawn, as the halls do.

## Done when

- [ ] pictures of the three styles with the test mill and the test crane, with the shipped kit and an invented one; **the owner's OK before queueing**
- [ ] render time against Solid colour and against Clean factory hall
- [ ] only the choice, style, kit name and the tick are stored; the picture of the logo goes with a project that leaves the PC
- [ ] an older project looks the same
- [ ] tests for what is new; `changes/0643.md`; tour stop, PC-check line, function entry and guide section where the owner sees something new
- [x] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**Model and effort used:** Opus · Medium – right for this task.

**Pictures** (made with `tasks/0643/shots.py`): three styles x test mill and test crane, with Fresing's kit and an
invented one ("Nordwerk"); shown to the owner, **OK on 23 Dec** ("this looks good").

**What changed.** Background **Exhibition stand** (`SHOWROOM`, number 12, own heading "Showroom"), at the end of `KINDS`.
- `core/showroom.py` (no Blender): the stand's sizes from the machine, the logo's spot (`logo_spot`: the machine's own part
  boxes against the app's four camera views, the hero shot first), the plate behind a logo that does not read
  (`panel_colour`), `to_scene` = the light that shows as a brand colour under the app's look, from
  `data/brand_light.npz` (made by `tools/make_brand_light.py` with Blender's own curve).
- `blender/showroom_looks.py`: the kit (the project's own → a picked one → Fresing's, with a line saying so), the logo
  packed in the project, looks, plants, person, the side rule "FR stand side" (a wall seen from behind is not drawn).
- Four choices stored and nothing else: background, `env_stand_style`, `env_stand_kit`, `env_stand_things`; saved
  scenes, templates and the queue's settings carry them only while the stand is the background.
- Also: asset picker + picture, helper tools, shot rules, "hall background off" of the maker, guide, search word, tour set
  "stand", PC-check line `scene.showroom`, function entry.

**Brand colours in a rendered picture** (wanted → got, 0 … 255; `tasks/0643/colours.py`; the same at exposure 0 /
brightness 1, white style, and exposure 1 / brightness 2, dark style): blue #0057B8, green #00843D, grey #808080 within 1;
white 251; dark #0B5D66 within 8 (a test holds it). **Not exact:** strong red #E4002B → 224, 25, 44; strong yellow
#F2A900 → 220, 171, 80 – Blender's AgX curve cannot show them; the nearest colour to the eye is taken.

**Measured** (4-core web machine, no graphics card): one picture of the test mill, 640 x 360, Preview, the same view, nothing
else running, each once: Solid colour 17 s · Clean factory hall 43 s · stand Clean white 31 s · Dark 31 s · Wood and plants
40 s · Wood with Things around 41 s. Building the stand takes 0.7 – 2.2 s; 2,700 triangles (white), 306,000 with the
wooden stand's plants.

**The owner's question (23 Dec): can the user change the stand by hand, add screens easily?** By settings: style, brand kit,
things around, light. Screens: **yes, tested** – Add ready-made screen > Monitor > Wall TV or Video wall, one click on a
wall of the stand (`test_a_ready_made_tv_hangs_on_the_stands_wall`; on the dark style click on the coloured band: hung on the
bare wall a TV that reaches over the band has a line of light across it). Props stand on it and move freely. **Not possible:** moving or
removing the stand's own walls, counter, plants or logo box one by one, or its width and depth – a follow-up for the lead to weigh.

**Open.** A machine that is a solid block and fills the picture leaves no place for a whole logo in the hero view (it is then
whole or partly seen in the other views); the test mill and the crane show it whole.

**Runs.** Three `[full run]`s, each after merging `main` (dumps by `merge_train.py --settle`). 1 (51311771567): red on one test – the stand
was not in the Animator workspace, which must have everything Video producer has; fixed. 2 (51315005174): green, 29.6 min; meanwhile
train 0.2.653 brought the lamps, which store another thing under the same name `fr_lamp` – a conflict the train would have
sent back. 3: the stand's own is called `fr_stand_lamp` now.
Run 3 (51321516261): all green but the real-app `tourui`, three times over its 600 s on an EPYC 7763 (hub built in 564 / 560 s, then not finished; the same
job took 475 – 508 s in runs 1 and 2). Each project was 1.2 – 1.5 x slower than in run 2, those without the stand too; the stand's set takes 3 of
the hub's 468 s. Only that job was run again; green the 4th time. For the lead: the test needs a split (now task 0867).

**Queued with `--as-merged`:** the queue's check named two rows of `tests/data/compat/fields.json` (`fr_kind`, `fr_seen`) in merge c538a8d6. Nothing was
taken out: `compat_fields.py --record` ran inside that merge and added `tour_sets/stand.py` to both rows' file lists. Compared for all three
merges: every file of either side is there, and `--record` on the branch's head changes nothing.

**Sent back by train 0.2.656 (23 Dec 15:14), queued again.** Red there: `test_our_search_beats_minisearch_on_every_question` on the
question "lesson to lay a cable from a carousel" (ours 2nd, MiniSearch 1st) – another task's lesson, not the stand; 0848 put its search
words on `main`. `main` (0.2.656) merged; one conflict, the tour's dump, written again by `--settle`. The search test is green on the merged code.
Run 4 (51428415837): all green but the real-app `liftdrawing` ("the drawing's own work", 22.6 ms against 20); that job alone was run
again: green. **For the lead (fits 0867):** that check also counts the pass the app makes once the crane has stood still for 0.3 s, so it
grows with the machine's screen drawing: 0.04 ms at 456 ms a step, 1.8 at 484, 11.6 at 596, 16.9 at 612 (other tasks' green runs), 22.6
at 675 (this run, Xeon 8370C). It can stop any task: leave that pass's time out of the check.
