# 1041a – Water, wake, jets and lifting tools

All five source branches are included, in the requested order. Nothing was left out. The finished work is on `task/1041a-water-and-lifting`.

[Six-second film](stop.mp4) · [30 m pile](pile.jpg) · [Progress](PROGRESS.md)

For the lead’s queue line after a green run

```
--as-merged --also 1037a,1037b,0862d,0862f,0898c,1037m,0858h
```

## Joining the approved work

Started from main with 1038c aboard. Only the running row went directly to main. The lead handles the queue and landing.

- **1037a** at `7aec18bfa`. The two sides of the tour test both had crane arrival. Kept main's longer list with cab and rail drive. The row merger kept the lead's current task statuses. The wake fields and both copies of the film credits came across together.
- **1037b** at `77055cf31`. Kept main's flood step, modifier order on a cache hit, live props, tugs, spare foam slots for stationary props and their tests. Put the measured contact grid and bow spray on top. Dropped the old wall and ship estimates. Kept both reports. The guide distinguishes foam that follows a jump from a wet trail that needs the intervening pictures.
- **Shared lists**. Ran the repository's merge driver and settlement tool. It also offered different key counts on the same eleven crane and workshop crane curves already reported in 1036 and 1037b. Kept main's recorded curves.

## Local checks

Linux, four CPU cores available, Blender 5.2.3 LTS Python module. The 13 slowing tests passed, then 107 wake, mesh, Cycles, web and tour checks.

The wet-edge check rendered a second band at strength 1.0 on a part that already carried its local wet coat. The shader now checks the same per-part film threshold as the river. A Cycles readback failed before and passed after the change, including the return to the sea band when the coat dries. The new PC check samples the bottom of the dip, so its recorded code changed with it.

**0862d and 0862f** at `a65bf25fa`. Kept both the generated-yard and ford PC checks and both reports. Regenerated the missing ford tour and PC entries. Split the hook release note out of the ford entry so both have their own. All 14 checks passed. The hook test now compares positions, speeds and sizes of all live spray points with the water and runoff sources. Unused slots do not count.

**0898c and 1037m** at `c9dd011a8`. The registry failed on the duplicate number 23. Kept Ship at 23 and Train at 24, assigned Spray water 26 and updated the saved field list, layout note and test. All six registry checks passed. Kept the other duration tests, both guide screen options and all three 1037 reports. Rebuilt both the PC and tour lists including jets.

## The water together

[Play the film](stop.mp4) · [Still](lift.jpg) · [Repeat the scene](film.py)

The 9 m boat slows from 14 knots to rest. A 32 t hook breaks the surface alongside. This small Cycles scene uses the public 0597 boat, the hook model, wake fields, wet-edge shader, contact surface and the lift and runoff calculations. The sea mesh, course and hoist path are set in the script. It checks that wrapping the material twice still gives one wet group and one contact tile. The independent app tests cover actual spray counts and the wet coat.

The wet hull passed 66 checks in addition to the Cycles regression. The three farm examples passed their motion and flight checks over 425 pictures.

### Seconds per picture

| Source on the same boat and sea | Median seconds |
| --- | ---: |
| 1037a slowing wake `7aec18bfa` | 19.096 |
| 1037b wet hull `77055cf31` | 21.390 |
| 1037m hose `c9dd011a8` | 9.881 |
| Together on 1041a | 19.980 |

At 640 × 360 the limit was 22.459 s. The joined median was 6.6% below the most expensive separate picture. These are elapsed times on a shared machine with other jobs running. The joined pictures ranged from 14.02 to 23.83 s, so the difference does not establish a speedup.

Each source ran in a separate process with its own archived `fresing_render` first on the Python path. The joined run used this branch. One fixed CPU thread on core 4, Cycles, three samples and denoising throughout. Time includes updating the scene and rendering. Two warm pictures followed by frames 27–37, without writing the JPEGs. The timing view uses a hose on the boat in place of the film's hook close-up.

## Jets and shared checks

All 117 jet tests passed, including saving, reopening, hitting obstacles and spraying after a model update. The field check then caught the missing `fr_water_out` entry. It carries computed runoff on the UV layer and belongs with the derived keys.

I ran `tools/ci_status.py --time` on all four jet test files and the desktop test. The desktop script could not run. The available executable is Blender 4.3.2, the 5.2.3 download returned HTTP 403 and Xvfb is missing. Its **233 s is a planning estimate** using the recorded clickpick and pickundo times. The first real desktop run still needs to confirm the clicks and time.

Two more checks failed and passed after the fixes. Shortened the ford tour title to fit the 32-character panel. Classified the hull contact map as a shader data texture. I rebuilt the two crane sets separately on untouched main `7731cb609` and found all eleven curve hashes from the settlement warnings there too.

## 0858h · The 30 m lift

[See the example](pile.jpg) · [Open the page](../../0858/h/README.md)

Joined `58de17255`. Kept both sets of reports in 1039 and both rail drive and foundation in the tour checks. The PC check, tour and functions lists lacked the foundation entries on both sides. Regenerated them from the joined code.

Open **Upend a pile** in the tour. The CC-1600 lifts a tapered 30 m tube with a 3.4 m heel, 3.05 m top, 35 mm wall and a 140 mm flange. The heel starts in the cradle and ends 18 m below the working plane. The camera frames the load and crane base throughout the lift. The small deck rig remains in the PC check and its original film.

The 84.512 t pile and 9 t flange head together give 93.512 t suspended. At the start the sheet shows 494.058 kN at the hook and 422.981 kN at the hinge. Upright it gives 917.039 kN and zero. These are sample dry forces at the load, before seabed contact. The crane block is separate. Water loads, tool strength, hinge and gripper still need engineering checks.

The new tests first found the old 6 m example and no explanation of the tool weight in the form. Both passed after the change. The form, tour, guide and page now say that the tool’s own weight counts. The page also explains why the tool accounts for most of the reading in the original small deck film. I built the real tour stop, baked the move and checked all 376 frames. The largest measured gap between hook and target was 1.55 mm. The test allows 2 mm.

Nine app and geometry cases and 45 independent cases passed, including undo. The guide built. After joining, it had 312 search rows for 621 sections. Removed the old duplicate ground mark phrase already in the longer row and grouped all three water-driving phrases under their one destination. All 22 guide search tests passed. The colour inventory caught the Foundation sheet’s theme alert and now lists it. The saved field, client view and tour checks passed.

## Main before the full run

Main `1a0f69da1` includes 1040e. The Windows timeout fix and other tasks' current rows came in cleanly. The final settlement rebuilt the tour, PC and function lists with no differences. All five focused checks passed again on this version, one each for the stopping wake, Cycles wet band, dripping hook, jet film and baked crane lift.

## Handoff

`python3 tools/ci_precheck.py` passed. It planned 177 jobs. All 189 CI helper tests passed. The repository’s check of the seven accompanying task numbers found no issues. The full-run timing check found no missing time on a file this branch adds. The three new tour sets still have their `next` stamps for landing. Each task has its own release note and one Done row marked `train`. The two copies of the generated water truck STEP retain their CAD writer’s trailing spaces.

The final push requests one full run. I cannot see the GitHub Actions run list from this environment. It allows Git over HTTPS for selected repositories and blocks the GitHub API. The precheck could not read releases either. I did not queue the branch or merge it into main.

Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. I cannot verify the picker label or effort setting here. High was an appropriate choice for checking the overlapping sea effects, timing and crane path.

## Round 2 · 2 January 2027

Merged main `5313e272e` first. Kept the pile, folding crane and carry checks and rebuilt the shared lists. Run 53218644726 led to these fixes.

- Train stays at 24, Spray water at 26. The screen check now verifies both and the highest number. Step 25 stays free for 1041b.
- Clicking a nozzle now highlights its part. The row uses the part helper and names `jets.py` as its source. The table check asks Blender for each registered class, so it finds FRJets without guessing the module. Both row display and Find in now exercise the water truck tour.
- A splash can be drawn without a runoff source. The ground opening check still uses its two original drops.
- **Sprays water…** on a part is intentional. It puts the nozzle where the user clicked. The menu list now includes it and excludes it in Client view.
- Added “wet band” and “quay wall” to the existing search row. The quay wall or pile question moved from fourth to first, **Wet edges and foam** (`#sea-edge`).

### Additional check for the lead

The separate 0585g animation dump comparison still differs here. The crane cylinder's X position has 50 keys against 48 recorded. I rebuilt `crane` and `workshop_crane` with `tools/steps_dump_0585g.py --sets crane,workshop_crane` on untouched main `5313e272e`. Every animation's Build output for those two sets matched this branch exactly. I left the reference and tolerance alone.

### Local results

Linux, Python 3.13, Blender 5.2.3. Reproduced five failures before editing. All 112 focused checks passed. The added nozzle click assertion and the jet add/remove check passed separately. All 124 checks across the nine shared files passed including reruns. Three needed the pinned MiniSearch download. The browser command timed out here, so Playwright opened the same generated guide in headless Chromium at 1920 × 1080 and returned its DOM after eight real seconds. The original browser assertions passed. The normal CI browser command still needs confirmation on GitHub.

`python3 tools/ci_precheck.py` passed with the release lookup. The train handles the three new tour stamps. This is the second full run request. No queue or merge into main.

Codex (GPT-6). The lead specified GPT-6.3 Astra · Medium. The picker and actual effort are not visible here. Medium suited the integration fixes.
