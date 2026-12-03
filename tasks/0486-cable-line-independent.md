# 0486 – Independent test of the cable-lay line round 2 (0408 sea side + 0409 drum side) – findings only

**Who:** worker · **Status:** running · **Branch:** `claude/beautiful-hawking-dulnw2` (the session's branch)
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "0409's independent tester now" – a session that did not write
0408 / 0409 tries to break them in the real app) · **Model:** Opus · effort High
**Area:** findings only – `tasks/0486-cable-line-independent.md` (this file's report) and `tasks/0486/` (scripts,
numbers, small pictures) on your branch; you may write new test files in `tasks/0486/` (not in `tests/`). No change to
`fresing_render/`, `tools/`, `tests/` or workflows on `main`. Every push `[skip ci]`.
**Not:** the private vessel's equipment (never – CLAUDE.md section 6); the owner's STEP files; the Fresing 400.

## Why

The cable-lay line is the owner's main goal (0076 → 0173 → 0374 → 0408 → 0409). 0409's own subagent tester found 12
faults in the drum maths – from a spec, without the real app. Nobody has yet used the whole line **in the app** the way
an engineer would, against the briefs, to find where it still breaks: a cable from a drum over sheaves and a tensioner
into the sea, at different sea states, wound lengths and layers.

## Read first

`tasks/0408-*.md` and `tasks/0409-cable-drum-side.md` – their **Goal**, **Do** and **Open points** (0409's KNOWN_FAULT
rows 1–5 are known: count them, don't report them again); `tasks/0374-*.md` rows G and H; `tasks/0080-*.md` (drum and
carousel spooling); the guide's cable parts (`docs/USER-GUIDE.md`); the Learn window's cable sets.
**Do not read** `blender/spool.py`, `core/spool.py`, `blender/paths.py`, `core/paths.py` or their tests before your
findings are written – you test from the briefs and the guide, then read the code only to name a fault's cause.

## Do

1. **In the real app** (bpy as a module and the real app under xvfb, CLAUDE.md section 4), on the public demo / the
   Learn window's cable and drum sets and on cables you set up yourself: helix, Lebus and spiral drums; 1–8 layers;
   fleet angles 0–3°; cable Ø 20–300 mm; wound / paid out from empty to full; a sheave chain with a tensioner; into the
   sea at calm → storm; a model update in between; undo; save and reopen.
2. **Check against the briefs:** no kink at the groove; layers ride over the crossings; no wire sinks into the one
   below; the read-back length within the tolerance the brief names; the catenary's start never jumps; frame cost
   (best of 2 × 40 frames) against 0409's numbers.
3. **Break it:** odd inputs (0 m wound, a full drum + more, a drum flange narrower than one pitch, a cable thicker than
   the groove, a negative fleet angle, changing Grooves while playing); each fault with steps to repeat, a number and,
   where it helps, a small picture.
4. A findings table worst first; per row: steps, expected (with the brief's line), seen, cause (code read after), the
   lane and files a fix task would touch.

## Done when

- [ ] Report at the bottom of this file: **In short** (5–8 plain lines for the owner), the findings table, what worked,
      the numbers, the proposed fix tasks grouped by file set (no two share a file), open points
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it:** code tasks and the user-test blocks 0483–0485; you change no shared file.


---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
