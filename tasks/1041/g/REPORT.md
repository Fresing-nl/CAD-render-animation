# 1041g · More to put under a load

Built on `task/1041g-supports`. Waiting for the owner's look at [the twelve pictures](PROGRESS.md). No lot g item was dropped for time. [Photo and drawing notes](REF.md).

**Lead's list** — 1041g alone. No `--also` numbers. Land 0889d through 1041c first. No queue entry, merge into main, version change or full run by this builder. All pushes use `[skip ci]`. Wait for the owner's answer before a full run.

## What to try

Select a model and open **4 Motion → Carry my model → Supports only**. Try Suggest on a pipe and on a flat frame. Switch from a pair to one, or select a piece to edit or copy it. Zero sizes follow the model. A typed size stays fixed. Moving the load carries the supports through playback. Lift model is for unattached loads only.

There are twenty choices across timber, rubber, plastic and steel. The guide, search questions, What's new, tour, PC check and a reproducible picture script are included. The twelve Cycles views use a neutral machine, pipe, drum and boat. The close views include end grain, a split and the rope grip.

Pressure uses equal shares among loose pieces measured in contact. The app samples the underside, estimates projected contact, allows a smaller known patch and shows the limit source or “guess”. A V uses two assumed bands. A round cut uses a local radius or a width estimate, so check an irregular hull by eye. The calculation does not solve deflection, stability or uneven load sharing. Loose pieces have their own reading and do not replace the transporter's support plan. Use Edit for position changes so the contact measurement follows.

## Integration

Started at `origin/claude/charming-einstein-aygxxj` (`f058fe993`). Brought in main `ebaaac36c` with 1038c, then main `1a0f69da1` with the 1040e Windows split. Both integrations went into the task branch only.

- `TASKS.md` kept main's assignment of 0889d to lot c and the separate lot g row.
- `blender/ground_drag.py` excludes both tie geometry and lamp glow when measuring.
- `blender/ops_place.py` removes loose support items before deleting selected vehicles.
- `blender/transporter.py` kept main's 0929 load solver, joint protection and vehicle load offsets alongside the bed refit, held positions and tie visibility from 0889d.
- `blender/transporter_load.py` recognises the explicit relationship between a carried load and its cradle. The sparse rays missed the seat in the column ride and release test.
- The transformer example initially gave 59.6 instead of 48.8 tonnes per line. Use its planned or typed weight plus support weight, avoiding the solid-steel estimate for the shell.
- `core/vehicles/looks/supports.py` used the train material name “tread”. Renamed the support material and its uses in support shapes, monopile and transition piece so both can register.
- `core/places.py` keeps both ship and carry entries.
- `pccheck/lines/motion.py` keeps both sets of checks and adds the loose pipe at 722.
- `core/functions/machines.py` support orders 1041.2, 1041.4 and 1041.6 leave 1042 to ships.
- `tests/test_tour.py` keeps main's sets and accepts the carried set. The set and stops have separate positions.
- `tools/ci_layout.py` keeps main's timing targets and the later Windows split.
- `tools/colour_inventory.py` keeps both inventories.
- `tools/guide_screens.py` keeps both panel setups and picture sources.
- `tests/data/functions_dump.json` regenerated from the combined functions.
- `tests/data/pccheck_dump_0585d1.json` regenerated from the combined checks.
- `tests/data/tour_dump_0585d3.json` regenerated from the combined stops.
- `tests/data/steps_0585g/dump.json.gz` kept main's crane curves. Local regeneration changed unrelated cranes.

## Verification and limits

- Local Blender Python 5.2.3. All 34 loose support cases passed, including tangent cuts, rib and stud area, pressure limits, resize, edit, copy, worn grain and the tour pipe. The motion test first showed the timber left eight metres behind with the timer stopped. A Child Of constraint now follows the load during playback. Deleting a piece updates the share on its neighbour.
- 19 transporter, 10 by hand, 18 heavy edit and 42 heavy support tests passed. One existing click-only case skipped. The column and transformer failures above both passed on rerun.
- 49 additional checks passed across undo, form windows, tour completeness and the functions snapshot. The PC check itself returned 30 t on 1.32 m² per seat for a 60 t pipe. The guide built and the top-three search test passed. Both targeted Windows planning tests passed after 1040e landed.
- The demo originally measured a rope grip along with the timber. Its 4.4 m measurement now uses a plain end. Picture 10 retains the grip and shows wear at about 50 cm. Dents are surface relief and do not distort the bearing geometry.
- Test times are recorded. The inherited standalone UI file uses a conservative 320 s for the entire successful 0889d real-app job r52 in run 52299940206. The individual job log was unavailable. The installed standalone Blender was 4.3.2 and downloading the pinned build returned HTTP 403, so I did not repeat the standalone click test or take new UI screenshots.
- Direct supplier downloads were blocked. [REF.md](REF.md) distinguishes indexed supplier descriptions used first from the two photographs viewed directly during the build. The independent visual comparison remains for the lead or another reviewer.
- The brief assigned GPT-6.3 Astra · Medium. The runtime identifies itself as Codex based on GPT-6 and does not expose a more precise model or effort setting here. The placement work was manageable. I recommend High for independent review of the pressure and transport calculations.
- `tools/ci_precheck.py` passed again with 1040e. It planned the checks only. Tour version fingerprints and “next” stamps remain for the train. The final cosmetic pass removed overlapping rings in the close-up, then all 34 loose support cases passed again.
