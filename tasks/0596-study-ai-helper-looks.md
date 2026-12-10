# 0596 – Study: the AI helper round 2 – looks like the real machine, shots a human would make, easy to animate (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** the session's
**Started by:** lead, 10 Dec 2026 (owner 18:43: "further research into the AI helper in the app, to actually make the
visuals human inspired and original, but making it easy to animate and change materials to look like the actual thing
and such"; box 18:4x: the photo route and the helper's own window included) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0596-study-ai-helper-looks.md`, `tasks/0596/`,
`tasks/0596_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim,
no app code on `main`.
**Not:** deciding 0593's open choices (its pick page is still with the owner – build on its ★ answers and say where a
different pick changes this study); imitating a named living artist, studio, photographer or brand's look, or copying
anyone's renders, photos or presets; the owner's photos or models in the repository; the Fresing 400.
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

Study 0593 proved the helper can **do** things in the app (20 plain tools, 10 of 10 requests right with a stand-in
model). This round is about **how good the result looks**: the helper should help a user get a picture or film that
looks like the real machine and like an experienced person made it – with original choices per project, not one stock
look – and make materials and animation quick to change.

## Do

1. **Materials like the real thing:** from part names, the paint the STEP carries (0340), sizes and the user's words
   ("RAL 5010 frame, hot-dip galvanised grating, stainless covers, black rubber hoses") → the app's own looks / pack
   finishes (`core/` material ids, 0360's pack, the material picker 0273), wear / dirt where real machines get it.
   **The photo route (owner 18:4x: include it):** a photo of the real machine → suggested looks per part group, only
   when the user ticks it (0593 choice 5) – what leaves the PC, cost, how sure it is, how the user checks and corrects. Measure on invented models: how many parts get
   a right look with names only / + paints / + words / + a photo.
2. **Shots a human would make, original each time:** what experienced product photographers and animators do (camera
   height, lens, light direction, reflections on paint, background vs. machine size, pacing of a move, holds before and
   after a motion) written as the app's own rules – described in plain words from general practice, no one's work
   copied. How the helper varies them per project (the machine's shape, its use, the brand colour) so two projects do
   not look alike, and how the user says "more like this / less like that".
3. **Easy to animate:** the helper turns "show the boom going up, then the trolley out, then a slow orbit" into lead
   motions (0572), steps and camera moves (0580 / 0313); it checks the motion with 0593's "left behind / distance"
   checks and a check picture before the user accepts.
4. **The helper's own window (owner 18:4x):** it should look made by people, in the app's own style – not a generic
   AI chat box. Its place (0593's A3 Ask box / a function window), the step cards, how proposals show on the model,
   wording; light / dark modes (0549) and the side panel's look (0481a). A clickable mock-up (one HTML in `tasks/0596/`,
   embedded in the pick page) with 2–3 directions, original – no other product's chat look copied.
5. **Prototype (branch only):** with the app's real functions on two invented test models (e.g. the test crane and the
   gantry): names-only vs. +words materials, three shot proposals per model following the rules, one animated request
   – stills at 2560 px (+ 100 % crops of paint / metal) and a short clip. If the session has no API key, say so plainly
   and write the model's calls out by hand as 0593 did; mark what still needs a real model (0593's task A0).
6. **Report:** In short (plain words), what exists, ways compared on one table (rules in the app vs. the model's own
   taste vs. a picture model; cost per request; what leaves the PC), prototype with numbers and pictures, proposed
   tasks for the "Helper" lane cut as study 0585 says (after 0593's A-tasks), **Choices for the owner** (≤ 5, ★ each)
   as a pick page `tasks/0596_page/index.html` (one offline file, Copy bar), "For the lead" (shared files).

## Done when

- [ ] report + pick page as above; pictures at 2560 px; what was measured vs. written out by hand said plainly
- [ ] TASKS.md: this row "done – findings" / "waits for the owner's picks"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
