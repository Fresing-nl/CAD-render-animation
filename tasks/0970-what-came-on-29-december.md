# 0970 – 0971 – What landed on 29 December: a large review, and what the film stamp still misses

**Started by:** lead, 29 Dec 2026.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0970a | Large review: lifting a cable over, mixed lifting sets | second AI · GPT-6.3 Astra · High | now (0930b when it is on `main`) |
| 0970b | Large review: the update, the scale model for printing | second AI · GPT-6.3 Astra · Medium | now |
| 0970c | Large review: the first two trains | second AI · GPT-6.3 Astra · Medium | now |
| 0971 | A film that goes on sees what is left | **second AI builds** · GPT-6.3 Astra · Medium, the lead checks | now, from 0964's finished branch |

# 0970 – Large review of 29 December (findings only)

**Area:** `tasks/0970/<part>/REVIEW-2nd.md` only, `[skip ci]`; no code. **How:** `tasks/SECOND-AI.md`, "Large reviews". On `main` 0.2.716 or later. Push early, add as you go. What the second AI built itself (0930a, 0939, 0946, 0951) is not in it.

| Part | Tasks | Look hardest at |
| --- | --- | --- |
| a | **0870d** Lift a cable over · **0930b** mixed sets, when it is on `main` | a green number that should be red: slings, grip, hook, the crane's chart with the cable's weight as it leaves the rack; a second and an eighth cable over a machine that was moved, scaled or changed after the first; steps moved, copied and deleted; saved, opened, built again; the clash check's silence; undo in the middle |
| b | **0944** the update · **0953** the scale model leaves out what it says | an update stopped at every moment, by reading and with stand-ins; a question to the network that `docs/COMPANY-USE.md` does not name; a print with sub-assemblies inside sub-assemblies, copies, hidden parts and joints: what the window says against what the files hold |
| c | **0905b** goods locomotive, container wagon | every choice at every level; a typed number, name and logo at both ends; many wagons at once; on a curve and over a change of slope; made, saved as mine, taken into another project |

Not again: what stands in `tasks/0933`, `0942`, `0950`, `0954`, `0959`. **Done when**, for each part: in short, at most 10 lines · findings with proof, worst first · fix rows · what was not looked at.

# 0971 – A film that goes on sees what is left (the second AI builds)

**Branch:** `task/0971-film-stamp-the-rest`. **Starts from** `task/0964-film-stamp-sees-more` (0964, green, on its way to `main`): when it is not on `main` yet, merge that branch into yours first. **Files:** `blender/film_stamp.py`, `core/file_marks.py`; their tests; `changes/0971.md`. Not `queue.py` (0952).
The three lines "Other gaps found by reading the data types" in 0964's report (`tasks/0960-what-the-night-review-found.md`). **A render test first for each:** change it on a stopped film, compare the pictures with a fresh render. What changes no picture goes in the report and stays as it is. What does is seen by the stamp.
**Most wanted, as our films have them:** driver targets, camera switches on markers, easing, points that move while their mean and spread stay the same, a parent changed with the place kept.
**Done when** also: 100 random changes of these kinds: each seen, or the same picture to the last pixel; the comparison on the big film of 0964 at most 1.2 × its time.

---

## Reports

### 0971 – Picking up a stopped film after an edit

**GPT-6, medium effort.** A good fit for reproducing the gaps one at a time. Started at main 55b7c1fea
and merged 0964 (591ae9bbf) first. Only the film stamp needed changing. The file cache and queue stay as they were.

**Render tests first.** On the public crane, Boom up, stop after three of six 32 × 32 draft PNGs. For each of
15 edits, 0964 kept at least one wrong frame. After the fix the queue remade all six and every PNG matched
a fresh render byte for byte. All three groups had visible examples.

- Changing weights on a displacement modifier, changing the parent without moving the box at frame 1,
  swapping curve points and swapping mesh coordinates while keeping the mean and spread. Generated points
  now count in order with the existing tolerance. This can make the stamp larger on dense generated shapes.
- Painting a file image without saving, swapping red for blue in a float image and painting a 4001 × 4001
  generated image. Dirty images need a temporary float buffer (about 256 MB for the large test). Clean external
  files still use 0964’s cache. Blender 5.2 exposes geometry node inputs as socket properties. Their values
  were being skipped with the app’s list rows.
- Changing a sample, easing, strip fade, driver target space or camera switch. The stamp also follows scenes
  used by compositor Render Layers and sequencer strips. Hiding an object in the former and changing the
  background node in the latter each changed the picture.

**Timing.** Four Linux cores, Blender 5.2.3. Recreated 0964’s crane with 500 separate copies of a 3840 × 2160
JPEG (4.98 MB each), one texture node per file. Alternating 0964 and 0971, median of five empty file caches
0.631 → 0.562 s (0.89×), 25 warm comparisons 0.131 → 0.132 s (1.005×). Both below 1.2× on this machine.

**Checks and handoff.** 139 local tests passed across the three film stamp files, file marks and queue fixes.
Seed 971, ten kinds of edits, 100 out of 100 detected. All 100 unchanged comparisons stayed equal.
Local precheck passed with the release list unavailable. One branch push requesting a full run. GitHub Actions
status is unavailable here. The lead checks the run and handles the task list and queue.
