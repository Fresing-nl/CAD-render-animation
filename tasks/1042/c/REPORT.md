# 1042c · Boats and work ships

## Round 2 · 2 January 2027

**[Full run 53328735688 passed](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328735688)** on [f38c5ab10](https://github.com/Fresing-nl/CAD-render-animation/commit/f38c5ab108accd81b2679c4ee79cc0b5c631579f), after bringing main at `3c63a3075` into this branch. One full run in round 2. GitHub Actions reported 184 successful jobs and 8 skips in 71.9 minutes, including the final verdict. All five jobs that picked up outstanding checks passed. [Progress and pictures](PROGRESS.md).

[Run 53230074714](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53230074714) failed on the original joined delivery. This round starts at `896dc90d5` on `task/1042c-boats-joined`. The two later boats remain on `task/1042c-boats` for the owner. No queue or merge into main.

- **Connections.** The longer design list changed both defaults and the selection at seed 10231. The test had started looking for dredging gear on a standby ship and a bulk carrier’s crane wire on a container coaster. It now names the seven original designs. The seeds, required parts and connection checks stay in place.
- **Open boats.** The test is right to expect an edge in each direction where the outside meets the rim and the well. Both the reducer and the test were missing the outer paint called `HULL` because both look for `HULL` followed by a space. The skin, including the landing craft’s inside bulwark, now stays together through simplification. No lid over the cockpit, tolerance change or exception.
- **Animation.** At Light the paddlers disappear. Their hand pivots now remain for keys and attachments. Also kept the propellers, davits, hatches, doors and both work ship radar pivots. A small bracket supports each Light scanner. The mast’s Light allowance went from 170 to 400 triangles within the same 8,000 for the ship. Named Blender cases protect the canoe, enclosed lifeboat and two crew boats if the roster changes again.
- **Test time.** Twelve files each cover seven designs. At three lengths the displacement test reads the same hull mesh straight from its module, skipping the cabins and gear. Whole ships still go through the assembly and triangle checks. Split the four room checks, the 88 baked joint cases, the 50 seeded Blender boats and the 336 visible hull cases across files. The baked joint tests use a temporary cache. Blender still checks real keys and attachments.

### Evidence

Local runs used the public examples on Linux, Intel Xeon Platinum 8573C, a quota of four CPUs, Python 3.13.5 and bpy 5.2.3. Times are elapsed with other tests running.

| Local check | Result |
| --- | --- |
| `test_ship_mended` | 2 failures before, all 14 passed in 113 s after |
| Visible plating, 20 designs at four levels | 80 passed in 189 s |
| Joint comparison on nine boats and named Blender regressions | 13 passed in 321 s |
| `test_ship_levels` groups 1 and 4, including seeds 13 and 49 | 2 passed in 480 s, covering 20 boats |
| Work ships, three joint and three cargo checks | 6 passed in 524 s |
| Light radar supports with full and half allowance | 1 passed in 11 s |
| Work ships, default and maximum equipment | 6 frame checks repeated after the radar change, passed in 533 s |
| Shared frame checks including the four room groups | 36 passed in 879 s combined, before distributing the room groups |

[All twelve groups passed](frame.jpg), 42 cases each, 504 total. Groups took 145–602 s locally, with the loaded second landing craft taking 185 s in group 12. These local times include CPU contention. I used the relative times to set scheduling estimates until a recorded run replaces them. `python3 tools/ci_precheck.py` passed with release access. The grouping check and full plan passed again after adjusting the estimates. Built the 37.5 MB guide with `tools/build_guide.py` and checked the Light instructions in the HTML.

**Warnings.** Blender reported a deprecated material property. The 3.3 m kayak triggered a divide warning in `hull.curve`. I reproduced it at the starting commit and checked 21 lengths at Close-up, Normal and Light after the repairs. All 261,239 vertex positions and normals and the displacement vertices were finite. The interpolation warning remains.

**Scope and effort.** No new boat designs, independent reviewers or subagents in this repair round. The brief specified GPT-6.3 Astra, High. This session identifies itself as GPT-6 Codex and does not expose a more specific variant or effort. High was appropriate given the Blender, geometry and scheduling checks.

<details>
<summary>Original joined delivery at 896dc90d5, before round 2</summary>

## Design

Join 0892c, d, e, f and 0890e1 in that order. Keep current ship limits, frame tests and hardware fixes. The independent reviewer compares the two-pod harbour tug and the long-foredeck crew vessel with reference pictures and drawings. No repository edits by the reviewer. The worker owns code, tests, pictures and reports. Distances are in metres, turns in degrees, water at z = 0.

## Joining on main 897ab9246

- 0892c · 9436722b6 · 198 passed in the three new files. Kept the newer split frame tests, scheduler and generated lists. Combined finer lettering on curved hulls with the current fallback for long names. The 12 m three-engine console boat with arch measured 36,426 / 3,674 triangles at Normal / Light, the cabin boat 34,752 / 3,430. Both now fit. Older dimensional differences from individual reference craft remain listed in the 0892c report.
- 0892d · 346768591 · 76 passed. Kept current wood and rust, added concrete and stone. Both boat reports retained. The short pusher now draws 1.04 m light, estimated for the 140 t reference (formerly 224 t at 1.55 m). User-set loaded draught remains available. Kept recorded boat times from both branches and current frame timings. Kept main's step data over unrelated regenerated train and crane entries.
- 0892e · 2926e7df4 · Kept main’s hull plating, house overhangs and paints, the Far simplifier, and the offshore cameras and lettering. Five attachment tests exposed gaps after thinning cargo. The supply bridge now allows 21,000 triangles at Normal to leave its cargo intact. Bagged goods keep their supporting faces at Normal. The four short cabin pipes on the crew vessel now land in deck sockets (1023). A new check reproduced the 34 mm gap before the repair. All 39 boat kit tests passed.
  All 103 offshore checks passed in 419 s. Splitting this file for the runners.
- 0892f · 2c334fcb0 · 103 passed in 470 s. Retained the newer check for a missing deck width field, combined camera sets and added smooth finishes alongside ship paint. No duplicate material keys. Preserved main’s crane step data. Water sprayed from a cannon stays outside the steel envelope test. The four split offshore files passed again (21, 27, 29 and 26). Split small craft into three groups, two already timed and the last timing underway. Sailing heel, hood and parasol detail remain on the list after the first two.
- 0890e1 · 3fb97871a · 31 checks passed in groups of 21, 3, 4 and 3. The first ten layout and room checks also passed after repair. Reviewed the three ships from above, bow and stern and compared them to the assembled models. Kept current hull openings and bulb clearance, bridge overhang, placement defaults, paint, skin, named picture output, and Close-up limits. Added the original work-ship setback and tunnel queries, mirrored leg numbers, pose and lift. Translated the older numeric 'close' multiplier to 'fine'. Kept both reports. A folding crane used the newer transport ship's roof as a floor and failed its space check. It now stands on deck with a reserved footprint for the boom rest. Three ladder rail checks failed before the returns to the stringers were fitted. The original owner’s crane-to-leg case passed at all three tested levels.
- The unfiltered static checker on the large ships initially flagged 73 / 71 / 40 candidate contacts on the installation, construction and service ships. They include pivot connections and the ends of same-material rail sections. These counts are not counts of confirmed defects. The earlier service crane with the three disconnected hoses is replaced. Triage of the remaining contacts and the mixed reference dimensions belongs on the list after the two boats. No checker exceptions added.
- Split small craft passed again, 34 + 44 + 25. The final time for the first group is included here. Kept the original crane reference dump on this merge too. The regenerated differences were in other machines.

## JOINED

Brought in main 725f08528 after all five joins. The five groups account for 511 passing cases including the corrections above. Also passed 39 boat kit tests and 18 ship note, shared shape and frame checks. This is the single requested full run. The lead can take this commit with 0892c, 0892d, 0892e, 0892f and 0890e1 after GitHub confirms green. No queue or merge to main by this worker.

The brief requests GPT-6.3 Astra High. The session identifies itself as GPT-6 and does not expose the exact variant or effort. Two attempts to start the independent reviewer failed at environment selection. The review below is the builder's own. Git transport is available here, the Actions API is not.

Precheck passed with 178 jobs. It could not list releases through the API. The large-ship budget and equipment checks passed again after the rail changes.

</details>

READY FOR THE LEAD: 1042c
