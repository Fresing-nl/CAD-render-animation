# 1053b · Film, trucks and boats

[Pictures and progress](PROGRESS.md) · [Branch runs](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1053b-film-joined)

Started on 1041f round 3 at `3272e3df3`, including 0.2.759. Main at `6c6b88a5c` supplied only the newer task rows and brief. After the seven joins I merged main at `b64fb6d89` into this branch. That brought in the released 1041f (0.2.760) and removed its 17 pending release notes. All pushes went to `task/1053b-film-joined`. No queue, release or merge to main.

## For the lead

Use task `1053b` with this list, checked by the train’s read-only validation against main.

```
--also 1040f,1040g,1050d,1048a,1048b,1042c,0892c,0892d,0892e,0892f,0890e1,1050z
```

All 13 have one Done row marked `train` and their own file under `changes/`. The five boat tasks ride with 1042c. The two examples still awaiting review on the other boat branch stay out. The boat merge also brought back the text of 0836d1. It matches the published 0.2.680 entry exactly, so I dropped that duplicate.

## What changed at the joins

- 1040f and 1040g both pointed at crane lesson step 20. With both steps present the link test opened the colleague step for `motion.film_ai`. Sharing stays at 20. The AI question now has its own link at 21. The guide, PC check, desktop clicks and lesson test cover both steps. The Film tab keeps both kinds of authors and controls.
- Kept 0.2.759 on the existing train and film checks. Used the train’s settlement tool for the shared lists. Its warnings at the second merge were the intended changes to the AI link and the lesson check’s text and code. The next settlement accepted the combined lists.
- The compatibility scan found two unlisted names in the AI film panel. Ran `tools/compat_fields.py --record` and marked both as names. `fr_film_ai` identifies the fold. `fr_film_pictures` is a one-use WindowManager control with SKIP_SAVE. Neither stores permission in a project.
- **One local reference mismatch remains.** The step comparison in `test_step_kinds_0585g.py` found 50 barrel keys against 48 in the reference. After the tool’s rounding check, seven cylinder and four workshop hoist curves differed. I rebuilt both sets from an untouched archive of `3272e3df3` on this same machine. All 22 animations matched this branch exactly across 903 curves, frame ranges and warnings. I left the reference and tolerance unchanged. Repeat with `tools/steps_dump_0585g.py out.json.gz --sets crane,workshop_crane` on each revision and compare the Build entries.
- The earlier 1040f and 1050d reports name failed Linux remainder jobs without a failing test name. Their local groups below passed. That alone cannot identify the original failures.

## Local checks

Linux Cloud, AMD EPYC 9V74, four CPUs by quota, Python 3.13.5 and Blender 5.2.3 LTS as a Python module. Counts are by merge and overlap.

| Task and incoming commit | Checks on the joined branch |
| --- | --- |
| [1040f](../../1040/f/REPORT.md) `0cec1cb31` | 15 passed including file round trip, Undo, Client view and lesson links. |
| [1040g](../../1040/g/REPORT.md) `39fe949d0` | 57 passed including notes, AI proposals, changes, both lesson modes and links. Three Full PC check lines passed in 12 s. Two writers kept 24 notes on local disk. Two AI answers left one note. The crane lesson ran to completion. |
| [1050d](../../1050/d/REPORT.md) `425a3764d` | 102 passed across exploded views, picking, rigging, crane and flexible lines. FFprobe decoded 505 assembly, 493 trench and 670 yard frames. |
| [1048a](../../1048/a/REPORT.md) `ade65e058` | 14 passed including film choices, old libraries, lamps, a boat attachment, the transporter and opening a full-detail truck. |
| [1048b](../../1048/b/REPORT.md) `875d7f6f7` | 179 of 181 passed on the first run. After recording the panel names all 18 compatibility checks passed, leaving only the base mismatch. The truck tour clash check and three guide and search checks passed. The Full PC check took 458 s alongside pytest. Four loads landed within 1 mm and the pallets cleared the wall by at least 35 cm. All 150 frames of lift.mp4 decoded. |
| [1042c](../../1042/c/REPORT.md) `f14f10513` | 93 checks passed on boat kits, hulls, work ships, supports, connections, moving parts and attachments. Six additional local cases switched Near → Distant → Near with a camera at 1,000 m. Keys, objects, parents and poses survived on the canoe, small waterplane crew boat, axe bow crew boat, enclosed lifeboat, service ship and anchor handler. |
| [1050z](../../1050/z/REPORT.md) `13902cae1` | 94 passed with Pillow 13.1.0, including icon, notices, build setup and STEP import. The three added licence texts matched their installed copies byte for byte. |

The 38.7 MB guide built. It includes both review sections, the 21-step crane lesson, truck crane and Distant instructions. The first Linux self-test installed the package but could not write rules and a test image under the read-only home directory. Both passed in a fresh writable profile on 0.2.760. The queued time test then hit its 300 s limit while sharing the CPU with other checks. Running the installed self-test on its own passed, including the queued time test in 139.8 s. Three GPU checks skipped. The three installed licence texts again matched byte for byte.

## Handoff

Both local prechecks and all eight final PC check, tour and function list comparisons passed.

[First full run 53362951524](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53362951524) stopped at precheck. Its GitHub-only check found no timing for `tests/test_vehicle_distance.py`. I ran `tools/ci_status.py --time`. All five tests passed in 33.11 s and the tool recorded 35 s for planning. The corrective push requests another full run.

Codex based on GPT-6. The brief specified GPT-6.3 Astra · High. The actual picker variant and effort are unavailable here. High suited the lesson collision and baseline comparison. No subagents.
