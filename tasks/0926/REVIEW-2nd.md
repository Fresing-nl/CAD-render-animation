# Review of task 0926 – Mixed lifting sets mended (second AI, GPT-6 Codex, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed

## The four faults from 0656a

1. **Extra shackle** – fixed for a new mixed hang. The chain on the 18 mm hole has no shackle in Put on or Hang. An old hang can still show it.
2. **Rounded lengths** – fixed in the reported case. With Distances at two decimals the words now give 2.025 and 2.146 m. I got 0.10° with those and 2.27° with the old 2.02 and 2.15 m.
3. **Project spreader** – Put on found both padeyes at ±3 m on the actual LB-6 kept with Use once. It accepted the mixed set and two 3 m web slings round the beam.
4. **Slack leg** – the leg and Lift points turn amber. Check and the sheet get the colour right but lose the reason.

## Faults (most serious first)

- `core/lifting_mixed.py:460–475`, `blender/lifting_rig.py:881–907` – an old hang can still say “Within entered limits” for an end that cannot fit. I saved the 0.85 t beam with the pre-0926 lifting modules, a 1.75 m, 2 t web sling straight on the 18 mm hole. On reopening, Check still read green, the hang counted as current and “FR shackle Beam 1” was still drawn. Hang again removed it and turned the row red (21 mm eye). The reader marks the row as checked under rule 2 after handling only slack and tilt.
- `core/lifting_path.py:551–569` – on the review’s slack beam, the actual C4 row in Check and the sheet reads “sling on point 2: 23 % of its WLL – amber, your limit is 90 %.” Neither says it carries nothing. The 21 mm eye likewise gives a red 27 % against 90 % without the reason in C4. The gear summary does explain the eye. `tools/ui_test_lifting_mixed.py:224–226` checks the input to Check and that the summary is nonempty.
- `core/gear_layout.py:57–61,249`, `core/lifting_set.py:686–691` – the canvas still counts four places on a project copy of the two-padeye SB-10. With `beam_round_part_set` full, try dropping a third chain on the spreader. `decide` refuses the built-in but returns “add” for the copy even with the lookup. The capacity check never gets it.
- `core/lifting_mixed.py:408–424,451–452` – repeat the two-length case above with Distances in km and zero decimals. It says no length works and advises moving a sling. The search stops at five decimals (10 mm). Six would give the working pair above.

## Smaller points

- `core/lifting_mixed.py:169`, `blender/lifting_wrap.py:703–708,1015–1023` – put a hook between that web sling and the point. Put on accepts it. The fit check skips the eye because of the hook, but both drawings still run the eye through the hole and omit the hook.
- Leg now explains eye to eye. The strap force sums, height and unknown WLL tests are stronger. `tests/test_lifting_mixed_check.py:180–181` still allows empty words without a shackle, but checks the actual force share.
- The box clash test covers a moving arm and leaving the box out. The extra edit to `lifting_rig.result` serves old projects. I found no private material.

## Done when, line by line

1. Regression tests cover all four. The 200 cases use 11 settings. They omit inches alone and km with zero decimals, and skip cases where no length is offered.
2. No changed forces found in the single-kind tests run.
3. The beam checks agree on colour. The final Check and sheet text differ as above.
4. Old slack rows turn amber. Old direct connections can stay green.
5. The report records green run 52377141322. I verified the change note, report, queue and landing in 0.2.706.

## What I could not check (and why)

All 122 selected tests passed on Linux with Blender 5.2.3 as a Python module at `a02368a8a`. I did not repeat the interactive Blender run, Windows tests, undo on a large assembly or GitHub CI.
