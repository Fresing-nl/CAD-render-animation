# 0763 – The owner's private demo project, brought up to date

**Who:** worker · **Private vessel: yes** · **Status:** done (17 Dec 2026) · **Branch:** in the private repository
**Started by:** lead, 16 Dec 2026 (owner 22:58) · **Model:** Opus · effort High

**The brief is in the private repository:** `Fresing-nl/fresing-render-vessel`, `tasks/0763-ship-demo-up-to-date.md`. The same rules as 0757: here only the report in numbers and the
TASKS.md row, each push `[skip ci]`; gaps in the app in general words.

## Report (filled in by the chat that did the task)

Done 17 Dec 2026. Numbers only; the detail is in the private repository's `REPORT.md` and `guide-ship/WAYS.md`.

- **Start package** (release in the private repository): one zip of 21.7 MB (four STEP files, 110 MB unzipped, and a
  start text), tried from a fresh download. **Names list** pushed early (every name by chapter, 466 joints, a change
  log).
- **Kit 5:** built the way a person builds it in the app today. Of 319 joints in the kit's sheet, 105 come from it now;
  the cable read from CAD makes 193 roller joints itself and Add track 8 sprocket joints (their ratios within 0.98 % of
  the sheet's); 13 rollers no cable runs over now stand still. 7 lead motions (one runs three others) replace 12 joint
  steps in the film. Joints 466 → 453, steps 109 → 99, frames 4,481 = 4,481.
- **Builds:** on public 0.2.595 (web machine, 4 cores) full 364 s (kit 4: 353 s), 88.4 MB (88.5 MB); scaled-down
  315 – 351 s. On GitHub on **0.2.597**: scaled-down 340 s, 27 tests passed. Kit zip 182 KB.
- **Pictures:** every saved scene (31) and 27 film frames of kit 4 and kit 5 side by side, looked at: the same pictures
  (mean difference < 1.3 %; one scene 5 % where label boxes swap places).
- **Clash check** (the app's own, all 4,481 frames, 39 min): 6 rows, all one hose against one machine while the hose's
  model is hidden; no row between visible parts.
- **Places to start from:** the project after chapters 5, 9 and 12 (29 / 77 / 88 MB), made by the kit.

**For the lead (app points, general words):**
1. A hose under a model that is left out of the clash check, or hidden at that moment, is still checked (since 0529)
   – it gave the only 6 rows.
2. A grip on a machine without inlet rollers lands out of order (the cable drawn 305 m instead of 263 m) – 0762.
3. A worker session cannot upload a release file (only JSON reaches GitHub through the proxy): the private workflow
   makes them.
4. What still needs a script in the kit (general): placing by numbers from a sheet; sorting parts that only their place
   tells apart; a wheel a wire runs over only part of the time (no wrap in the CAD pose); numbers worked out from the
   model at each moment; one caption per lead-motion step; hiding a part until its scene.
5. The private repository's two old clash tests no longer run on today's app (their helper is from 0.2.175).
