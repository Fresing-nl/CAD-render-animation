# 0593 – Study: an AI helper inside the app (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0593-study-ai-helper`
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: "start lots of jobs and further research"; Claude in the app – ask in plain words, it sets things up) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0593-study-ai-helper.md`, `tasks/0593/`, `tasks/0593_page/` and this
task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim, no app code on `main`.
**Not:** building it into the app; copying code from any project into this repository; anything of the owner's or a
customer's models (invented test models only, CLAUDE.md section 6).
**Running beside it:** studies 0590–0593 and app tasks – no shared files.

## Goal

A user types or says what they want – "make a 10-second clip of the gripper opening, camera from the front, show the axis values" – and the app does it with its own functions, step by step, showing each step for the user to accept. Also: answers "how do I …" from the user guide, and explains a red PC-check line.

## Do

1. What the app has to offer an AI: the function list (`core/functions.py`, one entry per visible function with its
   button / setting), operators with tooltips, the guide and its search (`core/guide_search.py`), lessons' steps
   (`blender/lessons/`: `do` = the button's own call, `done` = a check). How these become **tools** for a model (names,
   arguments, what each returns), and which must never be offered (delete, save over, network, anything in the Client
   view's lock).
2. Ways compared: Claude API with tool use (current models and prices – read the Anthropic documentation, dated);
   where the key lives (the user's own key, a company key, never in the repository); offline / local models (what a
   24-core PC with an RTX 3090 could run, quality honestly); privacy in plain words (what leaves the PC: part names, a
   screenshot? – `docs/COMPANY-USE.md` rules; a company may forbid it: one switch off).
3. Safety in the app: every step shown and undoable (one undo step per accepted step), a step never runs a file or a
   script from the answer, the Client view refuses it.
4. **Prototype** (branch only, no key in any file; if no API key is available in the session, a recorded or stubbed
   model answer stands in, said plainly): 10 owner-style requests on the test crane / gantry, the tool list from
   `functions.py`, what the model would call, what the scene looks like after; success / wrong / refused per request,
   tokens and cost per request (from the documented prices).
- **Report:** In short (for the owner, plain words, no code), what exists in the app today, the ways compared on one
  table (quality, speed, cost in worker tasks, licences checked at their source, Windows, what can only be tested on the
  owner's PC), the prototype with numbers and pictures (2560 px + a 100 % crop where it is about looks), proposed
  tasks (file sets, model · effort, order, lanes, cut into pieces that can run side by side – study 0585), **Choices
  for the owner** (≤ 5, a ★ on the recommended answer each) as a pick page `tasks/0593_page/index.html` (one offline
  file, like 0589's), and "For the lead" (shared files, what touches `props.py` / `animation.py` / `joints.py`).

## Done when

- [ ] the report and the pick page as above; prototype numbers measured (machine and model named)
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
