# 0996i – Designer updating a shared assembly | GPT-6 | 29 Dec 2026

**Work lost on the copy.** Move and rename in one STEP update and all 40 renamed blocks count as replacements. Turn disappears, Move still points at it and three hidden parts reappear. The report warns about the joint. I saw no warning about the three visibility changes. Keep A. If CAD can supply a file with the moves and old names first, two updates worked here.

## From empty on 47e6df871

Linux Blender 5.2.3 module. Seconds of operation time. The second designer is simulated with a fresh .inuse record and the app’s background save guard enabled. No real network share.

1. 1.171 – Make two disposable STEP files. A has two rows of 21 distinct blocks at 100 mm pitch, plus five cylinders. B moves Row0 −250 mm and Row1 +350 mm in X. Each row keeps one anchor name and renames the other 20 from Old to New with the same index. Replace the five cylinders with ten different ones. Expected 47 → 52 parts.
2. 2.282 – Import A, Draft. “Imported A.step”. Counted 47 part IDs.
3. 0.011 – Hide Old3, Old24 and Old37. Add Turn on Old1, pose Work at 20°, saved scene Detail and a Move animation.
4. 0.097 – Set Move from where it is (20°) to 30° over one second. Save Shared. Simulate the colleague, try Save. “In use by Designer on Desk2 since 20:54 – not saved: use Save As… to keep your changes”. Open read-only. Original byte-identical.
5. Under 0.001 – Try Update to new revision with B. Refused as promised. “Saving is off: Save As… makes your own copy to work on”. I would need to agree with the other designer whose copy to carry forward.
6. 0.015 – Save As Mine. Read-only cleared. Shared unchanged.
7. 2.007 – Update Mine to B. “Model updated: 2 parts kept, 50 new, 45 missing”. “Joint 'Turn' removed: its moving parts are no longer in the model”. Only the anchors retained their IDs. The renamed shape match uses 5 mm tolerance in world space (fresing_render/blender/reimport.py:146,179–195). The whole row moved much farther. The guide's short answer promises that joints stay (docs/guide/015-how-do-i.md:205–210).
8. 0.012 – Check all 52 pieces. None hidden. Detail and Move still listed. 0.016 – Build Move, 26 frames, “'Turn': joint 'Turn' not found”. 0.076 – Select new parts (“50 new parts selected”), save and reopen Mine. Still no Turn.
9. 1.898 – Reopen Shared, Save As Staged, update to B with just the 40 old names restored. “42 parts kept, 10 new, 5 missing”. 0.119 – Update that to B. “52 parts kept, 0 new, 0 missing”. “Old40 is now called New40: same shape and place, it kept its work”. Apply Work, build without warnings.
10. 0.144 – Save and reopen Staged. New3, New24, New37 hidden. Shared still byte-identical. 0.099 – Rebuild both A and Staged. At frames 1 and 26 both turn 20° → 30°. Pivot X changes from +100 to −150 mm as requested.
11. 25.646 – Save Film and render at 192 × 108, one sample CPU. The old 50 mm camera loses the ends. 0.005 – Project part bounds into the camera. Anchor41 lies entirely off the right edge at 114–123% of picture width. 25.561 – Lens 32 mm, all visible bounds inside at both ends, save and render again. 0.111 – FFmpeg to RevisionB.mp4, 26 frames, 1.04 s.

I checked the named setup above, not every kind of saved work or concurrent editing on Windows. Effort setting unavailable. The comparison with a second STEP export was worth doing.

## Five things that would help most

1. fresing_render/blender/reimport.py – Compare distinct shapes in each moved assembly’s own coordinates and ask about ambiguous matches.
2. fresing_render/blender/ops_import.py – Preview losses before applying the revision, including hidden parts and broken animation steps.
3. docs/guide/060-import.md – Explain the two-export route and when to keep the original open for comparison.
4. fresing_render/blender/cameras.py – Flag saved cameras that lose previously visible parts after an update.
5. docs/guide/190-troubleshooting.md – Show two designers how to hand back a Save As copy and agree which file is current.
