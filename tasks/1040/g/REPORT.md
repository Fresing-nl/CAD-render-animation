# 1040g · The AI looks at the film

[Five found and five missed](PAGE.md) · [Progress](PROGRESS.md) · [Guide](../../../docs/guide/090-motion/118-film-ai.md)

**Branch** `task/1040g-ai-looks-at-film` from `origin/lead/join-c` at `a77a7f9c6`. Main was at 0.2.758. I brought main’s task documents through `8dceda32f` into the task branch. No queue or push to main.

**Worker** · Codex, GPT-6. The brief specified GPT-6.3 Astra · High. This session exposes neither that exact variant nor the effort setting. High fits the privacy checks, frame and step identities and reversal. No subagents.

## What to try

Save the practice crane, build **Boom up** and pause. In **Review > Film > Ask my AI to look**, prepare a question. Check the totals. Copy a folder, inspect the files and give them to your AI app. Read its JSON answer in the same open project. The link needs a separate click. This feature makes no connection of its own.

A reply can leave up to twenty notes. A matching issue at the same moment is skipped after case, punctuation and spacing are folded. Different wording can still repeat an idea. A named open note can receive a proposal without a second note. A sampled picture at that frame stays with the note for comparison.

In **Changes > Proposed**, try the fix first. Timing uses a copy of the step rules. A camera cut or hidden part shows two Solid views at the same pose. The tick accepts one note’s run. **Take back** reverses it. Stop the built animation before accepting a hide. Rebuild to judge motion.

**Limits** · One question at a time, 160 stills, 1 MB of description, 128 kB of reply. Each part offered for hiding has a unique name. The size is measured. The token count uses four bytes per token and 350 tokens per picture. The example price assumes $3 per million input tokens. Actual charges and how a particular AI app reads folders depend on that app. Pictures use the active built animation. The scene list names saved views. Captions travel as text.

## What I saw in the five films

I made five separate crane films of fourteen shots, ten faults apiece. I read paired stills at the ends of the moves and the corresponding step times, names and targets. I wrote [my calls](findings.json) before opening the [randomized placements](truth.json). I knew the fault types and wrote the generator myself. This exercise used a single crane model. The score cannot predict accuracy on other films.

I counted a hit only for the right fault in the right shot. A wrong diagnosis counts both as a miss and a false call. No clean shot was flagged. I confused two tiny views with blank shots and one blank shot with a tiny view. Two more faults in every film lasted two frames each between the sampled moments. I rendered all ten separately afterwards and saw the obstruction in each. This is why a visual review cannot clear a film for clashes.

| Film | Hits / 10 | Missed | False calls | Stills | Folder bytes | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | 2 | 0 | 56 | 4,629,676 | 75.08 |
| 2 | 6 | 4 | 2 | 56 | 4,420,317 | 70.57 |
| 3 | 8 | 2 | 0 | 56 | 4,558,989 | 88.95 |
| 4 | 8 | 2 | 0 | 56 | 4,367,524 | 70.08 |
| 5 | 7 | 3 | 1 | 59 | 5,015,230 | 91.60 |
| **Total** | **37 / 50** | **13** | **3** | **283** | **22,991,736** | **396.29** |

Linux cloud computer, Intel Xeon Platinum 8573C, four CPU cores of quota, 16 GiB RAM. Blender 5.2.3 as bpy. Preparation through folder copy, including CPU Cycles at two samples, 384 × 216, with other tests running. The app uses Solid views up to 512 px. These times measure the headless exercise only. Reproduce in a disposable folder with [bench.py](bench.py) and seed 1535025739.

## Checks and handoff

- **Local film checks** · 40 passed across the film question, notes, Changes, joined review, undo rules and frozen Client view. I reran all nine film question tests after adding a guard against a generic proposal reaching a film-only field and restoring selection after a hide preview. All nine passed. Tests include the folder operators in Blender, accepting each kind of fix, replay, stale timing, permission changes and taking runs back.
- **Training and checks** · The new practice tour stop and Full PC check passed. The PC check took 4.3 seconds. I regenerated the function, tour and PC check lists and checked the precheck groups, functions, counts and version stamps. Nine additional checks passed for the regenerated PC check and tour lists, their readers and existing helper proposals. I added no saved field or popup and kept the project format unchanged.
- **Guide** · Built the 38.6 MB guide. The tooltip check reported no missing tips. The [panel picture](panel.jpg) shows the isolated controls in Blender 4.3.2 using the first film’s totals, with the link shown open. I tested the operators in Blender 5.2.3 as a Python module. I could not test the complete 5.2.3 desktop or its Solid preview here.
- **For the lead** · Preparation runs on the UI thread, so a long film may take time. Check Solid stills and the two preview pictures in a desktop build. The owner’s live AI app on Windows is for 0775. The on-machine link tests use a test client.
- **Broader suite** · 257 tests passed across the link, AI level, film review, undo, guide and function list. Chromium timed out after 180 seconds in the guide’s command-line browser test, including on a second attempt with a fresh profile. I ran the same browser assertions through Playwright in Chromium with the generated guide in memory. All passed. Searching for “ask my AI to look at the film” returned the new section first and the picture loaded.
- **Delivery** · Four working pushes with `[skip ci]`. The final code push requests `[full run]`. This workspace permits Git over HTTPS for the repository and blocks GitHub API calls, so I cannot verify the Actions run or verdict. The lead has the [branch runs](https://github.com/Fresing-nl/CAD-render-animation/actions?query=branch%3Atask%2F1040g-ai-looks-at-film). I left the shared task list on main to the lead.
