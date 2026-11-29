# Study 0396 – the sea, round 2 (throw-away prototypes, findings only)

Nothing here is app code; nothing in the app imports it. The report is in `tasks/0396-study-sea-round-2.md`, the pick
page in `tasks/0396_page/index.html`. All numbers were measured on the web machine (4 cores, Intel Xeon 2.1 GHz, no
graphics card) with Blender 5.2.3 as a Python module unless a file says otherwise.

| File | What |
| --- | --- |
| `sea2.py` | The prototype of one sea description (`Spec`: Hs, Tp, γ, spread, swells, depth, current, chop, seed, one bigger wave …) and the ways to make it: `sines()` (rows now carry ω), `Cascades` (FFT tiles, seamless loop, current and depth), the crest push and its limit, `height_at` / `sines_height_at` (the height at a world point exactly as drawn), Beaufort / WMO sea state / Hs + Tp, the checks' helpers (Hs, Tp, groups, Rayleigh). NumPy only. |
| `presets.py` | The 11 proposed ocean types in numbers, the Beaufort ↔ sea state ↔ Hs + Tp tables → `results/presets.json` |
| `controls.py` | Every control: plain word, tooltip, Simple / More, range, who must follow → `results/controls.json` |
| `checks.py` | Hs and Tp measured back from the made sea (sines 28 / 64, FFT), wave groups vs γ, the crest-push limit, the bigger wave, repeats, depth and current → `results/checks.json` |
| `lod.py` | Does the fine mesh swim when it follows the camera? Cracks of a clipmap without morphing → `results/lod.json` |
| `measure_today.py`, `measure_scenes.py` | Today's sea (task 0109) on an invented 124 m hull, the public demo (small form) and the PC check's stress model → `results/today.json`, `scenes_demo.json`, `scenes_stress.json` |
| `proto_blender.py` | The sea of round 2 in Blender: sines / FFT / mix, the bake (EXR image sequences), Geometry Nodes + shader that read them, rings round the camera to a curved 20 km horizon; stills, clips, `measure` |
| `measure_methods.py` | D: GN cost per frame, renders (Cycles, EEVEE), bake time and disk per budget and codec, Blender's Ocean modifier, the water's time driver on 11,228 parts → `results/methods_*.json` |
| `web/` | E: N sines in a vertex shader in Chromium (software GL – a ratio, not a phone): `node tasks/0396/web/measure_web.js` → `results/web_sines.json` |
| `probe_updates.py` | A: what makes a moving sea cost ~21 ms a frame on the stress model (drivers, handlers, objects switched off one by one) → `results/probe_updates.json` |
| `make_page.py` | Writes the pick page from the results |
| `render_all.sh` | Every picture and clip of the pick page |
| `hulls.py` | The invented hull, copied from study 0312's branch |
| `research.md` | What the example tools' own pages say, and which pages were refused |

Run from the repository root, e.g. `~/venv/bin/python tasks/0396/checks.py`; the Blender scripts bake into
`$SEA2_BAKES` (default `/tmp/sea2_bakes`; the bakes are not kept).
