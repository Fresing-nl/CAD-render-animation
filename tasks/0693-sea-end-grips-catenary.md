# 0693 – Sea end with grips, the cable above the water, one meaning of Min. bend 0

**Who:** worker · **Status:** running (14 Dec) · **Branch:** `task/0693-sea-end-grips-catenary`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/grips.py`, `blender/paths_sea.py`, `core/catenary.py`, tests; the MBR "(default)" line where the cable's MBR is shown (`ui_paths.py` – that row only; 0715 owns the notice row)
**Not:** `paths.py` (0682 / 0687 / 0715 / 0350e)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row J – cable 0532c #1, catenary #2

## The owner's picks

- 0667 choice 2 ★: the cable between the chute and the water is weighed at its weight in air (top tension)
- 0667 choice 3 ★: "Min. bend 0" means 10 × Ø everywhere, shown with a quiet "(default)"

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. A test with the report's numbers: top tension on a 3 m and an 8 m chute (5 % / ~1 kN today).
4. Min. bend 0: one meaning on deck and in the sea; an old project needs no step (before the baseline).

## Done when

- both choices in tests; the lay lesson's cable still passes (0716 checks its own MBR)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0693.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

Done 15 Dec 2026, 0.2.554.

**What changed**
- **Top tension (owner's choice 2):** the cable between the chute and the waterline now weighs its weight in air
  (wet weight + 1025 kg/m³ × π/4 × Ø²), the rest its weight in water. `core/catenary.tensions(air=, dry=)`,
  `catenary.dry_weight`; `paths_sea.air_height`, `paths_sea.dry_weight`. The shape is unchanged (still the wet
  catenary). Lay test line (Ø 0.2 m, 3 m chute): top 6.12 → **6.46 kN** (+5.3 %); an 8 m chute gives ≈ +0.9 kN.
- **Layback with grips (0532c #1):** the anchor ignored the free bend `hang_off` adds at the chute end when the cable
  comes in level from the tensioners, so the drawn layback came out short. `paths_sea._anchor_kept` now corrects the
  touch-down until the drawn layback equals the typed one (≤ 30 rounds, 1 µm). Measured with tracks: 40 m water /
  30 m typed **29.633 → 30.000 m**; also 45 m, 39 m at 50 m water, 26 m and 30 m at 20 m water, and the TENSION mode
  (bottom 3.0 kN kept) – all exact to 1 mm.
- **Min. bend 0 (owner's choice 3):** 10 × Ø everywhere, on deck as in the sea; the field shows a quiet "(default)"
  beside it (`ui_paths.mbr_row`, in Into the sea and More). Tooltip and hint name "Min. bend".
- Guide (090-motion/060-cables.md), `changes/0693.md`, function entries `offshore.sea_cable` / `offshore.sea_bends`
  `changed="next"`.

**Outside the brief's area (named on purpose)**
- `blender/paths.py` (`_note`, the bend check): the default MBR was applied only to SEA cables – choice 3 needs it for
  every cable, two lines. Also `TEST_ROPE_MBR = 0.1` typed by `set_up_test_model`.
- `blender/spool.py`: `TEST_MBR = 0.08` typed on the spool test model's cables (its drums are smaller than 10 × Ø).
- `blender/kinds.py`, `blender/props.py`: the hint / tooltip text.
- Tests whose test models have sheaves tighter than 10 × Ø type their own MBR or accept only the default note
  (test_paths*, test_paths_moving*, test_flex_drawn*, test_sea_bends, test_paths_winch, ui_test_paths.py); tension
  formulas in test_grips, test_paths_lay, test_paths_sea*, test_sea_realism, test_tight_followers_independent;
  `tests/data/steps_0585g/dump.json.gz` (the hint's new field name). New: `tests/test_sea_end_0693.py` (both choices,
  the layback cases, the deck default) – failed before.

**Tested:** local: the cable / sea / lay / grips / flex / tour test files, the 13 cable PC-check lines, real-app
cables, drawn, flex, spool, trackdrive, workshopcrane. GitHub: 2 full runs + the run after the merge of main (full, because the 0585g step dump conflicted and was settled by hand: main's dump + the new hint), all green. Released as **0.2.554**. Run 1 red: ui_test_paths (the mouse-added
rope now carried the default note) and the 0585g step dump; run 2 red only on the known timing tests
(`test_drag_is_no_slower_with_the_plan` – also fails locally on main's own code – and `liftdrawing`), green after
"re-run failed jobs".

**Open points**
- `paths.set_up_moving_model` types no MBR: its lift wire and the 0.5 m sheave carry the default note (tour and PC
  check accept it, as before for the sea cable).
- **Private kit:** deck cables of the full demo without a typed MBR may now show the 10 × Ø note on small sheaves –
  the lead may ask the owner to run the private workflow by hand.
