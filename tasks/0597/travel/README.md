# Study 0597, piece T – vessels that really travel, on today's sea

Prototype only (no app file changed). Sea coordinates, SI. Timed runs on core 1 of the 4-core web machine, which was
**shared** with other agents (one rendering on cores 2–3): medians, see each result's `machine`.

`vm0403.py` is a copy of `fresing_render/core/vessel_motion.py` from branch `prep/0403-sea-s3` (0403's prototype:
`raw_rows`, `oscillator`, `two_sigma`, `spec_motion`, `SPEC_GAINS`, `ROLL_GROWTH`), with one line changed: its
`from . import sea` became `from fresing_render.core import sea` so it runs from this folder. Everything here builds on it.

| Script | What it does |
| --- | --- |
| `track.py` | `Track` (t, x, y, psi, u, v, r per frame), `straight`, `turn`, `stop`, `from_controls`, `concat`, arc length `s()`, stern / bow places |
| `travel.py` | `motion(rows, track, length, beam, roll_period, gains=SPEC_GAINS, zeta="sea")` → heave, roll, pitch per frame; `closed_form` (encounter frequencies), `excitation`, `hull_rows`, `sea_zeta`, planing check + trim table |
| `test_travel.py` | `~/venv/bin/python -m pytest -q tasks/0597/travel/test_travel.py` – closed form, speed 0 = `spec_motion`, ζ, same in = same out, turn without a jump, no start-up swing, planing flag |
| `keys.py` | the rig's six keyed channels and the thinning to 1 mm / 0.01° |
| `common.py` | shared: seas, headings, timing rule |
| `check_closed_form.py` | time domain vs closed form on 3 types x 4 speeds x 5 headings, ζ "sea" vs "run", Python cost → `results/closed_form.json` |
| `encounter.py` | peaks and periods by speed / heading / type / hull, the 90° turn → `results/encounter.json`, `img/encounter.png`, `img/turning.png` |
| `far_vessel.py` | a vessel far from the camera: the undrawn waves' share of her motion, in m and pixels, and the cure → `results/far_vessel.json`, `img/far_vessel.png` |
| `measure_keys.py` | keys per vessel (every frame vs thinned), error at half frames → `results/keys.json` |
| `make_stress.py` | the PC check's invented ~11,000-part stress assembly → `work/stress.blend` (git-ignored; ~3 min) |
| `measure_blender.py` | `small` / `stress`: ms per frame change for no rig, today's sine rig, keyed rigs, 1 and 3 vessels; Build time of the keys → `results/blender_small.json`, `results/blender_stress.json` |
