# 1040d · Look through my film

**Branch** `task/1040d-remarks-on-a-film` from `origin/task/1040a-film-notes` at `88a528a8e`. [Progress](PROGRESS.md) · [Guide](../../../docs/guide/090-motion/117-film-remarks.md) · [Implementation notes](../../layout/1040d.md)

## What to try

Save the practice crane, build **Boom up**, pause and open **Review > Film > Look through my film**. The boom reaches its last pose with no hold. Open the app’s note to go there. Ignore it with a reason, build again and repeat. The same note should stay quiet. **Never say this** turns the check off across films. **Film checks** has a switch and limit for each of the 28 checks.

The reader checks steps and text, then samples the built film roughly twice a second and at cuts. A continuing problem on the same subject gets one stretch. The last call publishes up to twelve new notes in priority order through the 1040a interface. **Stop film check** or Esc closes the reader and restores the frame. Nothing calls a service. Supplied client names and the optional frame folder are session settings.

**Show the fix** offers smooth easing for a sudden start or stop on a joint step. Stop the built film first. The app resolves the linked step and opens a Motions try. **Apply** keeps it and **Reset** restores it. Other remarks give a suggested action. The scan itself changes no steps.

## What the tests found

| Films | Playback | Found | Missed | Wrong alarms |
| --- | ---: | ---: | ---: | ---: |
| Ten randomized crane films, one planted fault each | 54.68 s | 10/10 | 0 | 0 |
| Independent tester, 13 faults and two controls | 114.8 s | 13/13 | 0 | 0 |
| Four View samples, six films, also counted below | 81.41 s | 22 remarks | Unknown | Unscored |
| All 160 tour sets, 104 with films, 143 films | 2625.30 s | 395 remarks | Unknown | Unscored |

The two labelled sets beat the nine-in-ten goal and gave zero wrong alarms per minute. The sample and tour rows count observations. There is no list of every intended crop, hold or motion, so those rows cannot establish the wrong-alarm rate. No film in the survey failed to build or read. The survey measured the rules before publishing notes. It did not run every Go action, render the frames or run Clash check. No surveyed film supplied an existing usable clash result.

- [bench.py](bench.py) uses seed 1040 to vary start, duration, target, distance, fault order and some fault sizes. The faults were a tilt, small subject, pause, brief label, missing hold, draft quality, camera below ground, joint limit, abrupt motion and a supplied client name.
- The independent tester wrote a separate scratch script and planted a long hold, overlapping moves, clamped limit, brief label, draft, open note, missing linked image, 25° roll, tiny machine, edge crop, total occlusion, 6 mm clash and early playback end. First pass found 12/13. Comparing the built time line with the last step caught the missing case. The tester repeated the checks after the fixes. I reran the script after the wheel changes. Both controls stayed quiet. The clash fixture also had a genuine zero hold. Ignore survived all three rebuild trials.
- [survey.py](survey.py) reproduces the survey with the public test models. I ran it in batches while tuning and replaced the affected road, ride and lay results after retesting. I reran the four View projects together. They gave six draft warnings, six short final holds, eight abrupt moves and two crops.
- Across the tour, 138 films used Draft and 99 had less than a quarter second at the end. The other remarks were 72 crops, 31 abrupt moves, 22 hidden subjects, 12 fast camera moves, seven small subjects, five pauses, three tilts, three wheel gaps, two possible parts left behind and one short label. The wheel check now tests the tyre footprint on raised decks and ruts and skips off-screen wheels. The original 44 wheel warnings fell to three on the parked truck placed 100 mm above terrain in the street sample. Using the seabed removed three underwater camera warnings.

## Time and limits

Linux, Blender 5.2.3 bpy, AMD EPYC 7763, four CPU equivalents shared with other tests. The 60 s film ran at 25 fps on a test crane extended with linked cubes, half attached to the moving boom. Times cover the scan after Build, including the final note check. No rendered PNGs or new clash pass were timed.

| Parts | Two runs | Longest uninterrupted work in the last run |
| ---: | ---: | ---: |
| 2,000 | 4.1 s and 5.7 s | 0.26 s |
| 25,000 | 73.6 s and 67.8 s | 2.01 s |

The timer yields between samples. A single Blender evaluation can delay Stop, especially on the large model. Complex geometry, many obstacles and image decoding can take longer. These measurements are headless. I verified frame and subframe restoration on cancellation. I could not verify the live desktop panel or time a physical Esc press with the matching desktop Blender version here.

The app reads only a current result from Clash check for the same film, including cable pairs. Exposure needs the numbered PNG folder. Client checking uses the names supplied and readable text, with no recognition of logos. Framing uses projected part boxes and sampled visibility. Wheel, load and group checks need the corresponding rigs or parent structure. Intentional shots and holds can be flagged, and short faults can fall between samples.

## Verification and handoff

- Seven film-review tests and 13 existing film-note tests passed. Eight selected tour and lesson checks passed. The Full PC line and the scaled Heavy line passed. The new test file has a recorded time.
- The guide builds. Guide, search, settings, undo, client-view and tour checks passed across the runs. The installed Chromium command timed out even on a tiny page. I used a temporary Chromium headless shell through Playwright with the same local test page, viewport and assertions, allowing eight seconds of real time. The expanded Motion and Scene contents overflowed. Closer row spacing on short desktop screens brought both inside 1080p. Browser navigation, fixed-height rows and print checks passed.
- The worker built the feature and integration. The independent tester touched no repository files. No subagent changes needed merging. The brief assigned **GPT-6.3 Astra · High**. The runtime identifies itself as Codex based on GPT-6 and does not expose a more precise model or effort setting. High was appropriate for the geometry and retiming checks.

## GitHub and repairs

The [first full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53217428870) found integration errors. The PC check and the desktop test still stopped at step 17. The base branch had added step 18 for Film notes and this branch adds step 19 for Look through my film. I extended both checks, kept the count of steps done before the Show me pass and checked both final step IDs. The three new UI names are marked as names in the compatibility inventory. The exposure reader is listed as reading output pixels in the colour inventory.

I rewrote the function, PC check and tour references with the three split tests’ `--write` commands. They include both film features from this branch and its base. I checked the differences by ID. Existing stops only changed number. Only the crane set fingerprint changed. The only existing PC line that changed was app.lessons.

Locally, 31 lesson and film review tests, 11 inventory and split tests and 18 compatibility checks passed. The two Full and four scaled Heavy lines all passed, and the two final lesson operators reached the end from a fresh crane import. GitHub also reported a Windows installation timeout and a slow heavy.work measurement. The latter passed locally twice. I left those unrelated timings and limits alone.

One repair run requested under the red-run rule in SECOND-AI.md. No queue or merge by the worker.
