# 0442 – Looks pick the Vector Transform input by name (0417 R1, the part worth doing now)

**Who:** worker · **Status:** open – can start (`finishes.py` only after 0432 has merged) · **Branch:**
`task/0442-vector-transform-by-name`
**Started by:** lead, 30 Nov 2026 (owner 07:4x: "0417's move task"; study 0417 "Proposed tasks" R1) · **Model:** Sonnet ·
effort Medium
**Area:** `blender/weather_look.py` (:174), `blender/marine_looks.py` (:225, :356), `blender/materials.py` (:209),
`blender/toolmarks.py` (:109), `blender/finishes.py` (:288 – **after 0432 has merged**, update your branch to `main`
first), one new test file `tests/test_node_sockets.py`.
**Not:** the version pins, `blender_manifest.toml`, `panels.py`, `quiet.py`, property-group `name`s, the real-app
tests' first click – all of that belongs to the Blender move (0443, after the baseline).

## Why

Blender 5.3 puts a new first input (`LightIndex`) on the Vector Transform shader node. Six places pick that node's
input by number: in 5.3 the weather and marine looks stop with an error, and brushed metal, the finishes and tool marks
quietly lose their pattern (0417 section 2, first two table rows). Picking it **by name** works the same in 5.2.3 and
5.3, so a later move – or a user who opens the extension in a newer Blender – meets no broken looks. Nothing changes
on 5.2.3: same pictures, no saved-data change.

## Do

1. The six places: `node.inputs["Vector"]` instead of `inputs[0]` (links and values alike) – exactly 0417's rows.
2. `tests/test_node_sockets.py`: scan `fresing_render/` for `.inputs[<number>]` / `.outputs[<number>]` on node types
   whose sockets moved between 5.2 and 5.3 (Vector Transform; Principled BSDF and Glass from their no. 20 / no. 2 on)
   and fail on any; the list of such node types as one constant with 0417 as its source.
3. Prove it: the looks' own tests on 5.2.3 as today, and – as 0417 did – a second venv with `bpy 5.3.0` running the
   touched files' tests (say in the report if that venv cannot be made; the 5.2.3 run is the release check).

## Done when

- [ ] Points 1–3; tests of your area locally; lane runs while building; **one `[full run]`** green; version claim;
      merged; released; report filled in (no Owner's check needed – nothing visible changes)

**Running beside it:** the 30 Nov night wave (0437's block); **0432** grille holds `finishes.py` / `core/finishes.py`;
**0359** holds `ui.py`; **0340** (from today) holds `importer/`, `build.py`, `core/cad_materials.py` – not
`materials.py`'s line 209, but update your branch to `main` before the claim if 0340 has merged.

## Report (filled in by the chat that did the task)

**Merged by 0464 in 0.2.308 (batch 5).**

**Changed:** the six Vector Transform places pick `inputs["Vector"]`: `weather_look.py`, `marine_looks.py` (2),
`materials.py`, `toolmarks.py`, `finishes.py` (after 0432, 0.2.302). New `tests/test_node_sockets.py` (constant
`MOVED_NODES`, source 0417): fails on a number-picked input of Vector Transform, Principled BSDF (from no. 20) or Glass
(from no. 2); it checks that its scan flags a bad line. Nothing visible changes.
**Tested (5.2.3):** `test_node_sockets`, `test_finishes`, `test_weather`, `test_marine_looks`, `test_materials_look`,
`test_toolmarks` – all pass. **Not done:** the second venv with `bpy 5.3.0` was not made – the 5.2.3 run is the release
check. **Runs:** one lane run red (the test found the finishes.py place, held for 0432 – by design), then one full run
(46529933182) green, 107.8 min. No version claim by this task (the merge train, 0464, takes it).
