# 0855 – Pictures that look real with no set-up (0855a – c)

**From:** study 0676 (`tasks/0676-looks-with-no-set-up.md`, section 2 has every fix with its time). **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** new projects get the better colours, older ones keep theirs until the user ticks it · rounded edges in Final and Best only · the owner's grey CAD colours are checked on one of his own models before a rule changes.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0855/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | Colours, main light and sky exposure | Opus · Medium | **now** |
| **b** | Edges that catch the light | Opus · Medium | **now** |
| **c** | A check of the grey CAD colours, run by the owner | Sonnet · Medium | a |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0855a – Colours, main light and sky exposure

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/render.py`, `blender/world.py`, `core/studio.py`, `props.py` (defaults + one field), tests, guide

1. **True paint colours (fix V):** the colour view becomes a stored choice of the project. New project: Khronos PBR Neutral. An older project keeps AgX and looks the same to the last bit; one tick "Use the new colours" changes it, and back.
2. **Main light on the camera's side (L):** a new project starts with the Product studio. An older one keeps its light.
3. **Sky without the glare (X):** sky, sea, deck and quay in sun get exposure −1 unless the user set one. New projects only.
4. **Everywhere the same:** render, Live preview, queue, video, Quick look, thumbnails, the 3D page's colours, the client pack. Say what cannot follow.
5. Look also at signal red, RAL 3020, white, black, lamps and LEDs (the study did not).
6. PC-check line: the boom's pixel lies within ΔE 5 of its CAD colour.

**Pictures for the owner's OK before queueing:** test crane, test mill, ship on the sea, factory hall: before and after, side by side.
**Done when:** an older project gives the same picture (test) · the list of places under 4 is checked one by one.

---

# 0855b – Edges that catch the light

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/materials.py`, `blender/assets_looks.py`, `blender/render.py` (`apply_quality`: off below Final), `pccheck/lines/looks.py`, tests. **Beside 0855a:** it owns the colour view in `render.py`, you only the switch for the edges

1. A rounded edge in the shading only (Bevel node before the normal), no geometry. About one pixel wide at the model, at least 1 mm, less on parts under 50 mm. The study's fixed 3 mm was under a pixel on the whole crane: the width follows the picture.
2. On for Final and Best, off for Draft, Preview and the Live preview. One switch in the quality settings.
3. Works with tool marks, finishes, painted faces, decals, clear coat, glass (off there) and thin sheets. Milled faces keep their marks.
4. Time: at most 1.25 times on crane, mill and factory set; a line in the PC check measures it on the owner's graphics card. Say at which model size it costs more.
5. An older project: off, with a tick to switch it on.

**Pictures for the owner's OK before queueing:** at 100 %, before and after: crane, mill, a close-up of bolts, a painted cover.
