# 1001 – One machine, three ways: our own code, Claude 3D Builds, ChatGPT

**Started by:** lead, 29 Dec 2026 (owner: "Claude 3D Builds. What does that add? How is it better or worse than how we make the models now?", "check against other tools and ChatGPT", yes to this test)
**What it decides:** for which models we use another way than our own code. Findings and one page for the owner; **nothing goes into the app, no version, never merged.**

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 1001a | The piling rig in Claude 3D Builds | a new chat in the claude.ai project · Opus · High | now |
| 1001b | The same in ChatGPT, as CAD made by code | second AI · GPT-6.3 Astra · High | now, beside a |
| 1001c | All three side by side in Fresing Render, page for the owner | Claude Code on the web · Opus · Medium | after a and b |

## The machine

**A tracked piling rig with a hydraulic hammer**, full size, an invented one: about 70 t with its hammer, 3.49 m wide and 3.40 m high for the road, mast up to 19.5 m that leans up to 18°, hammer of about 9.6 t that slides on the mast with a stroke for a pile. Numbers and their sources: `tasks/0891/REF-machines.md`, the row "Piling rig with hammer" and the lines on drill and piling rigs below it; what is not there: from photos, marked as a guess.
**Photos:** the ten links under "Piling rig" in `tasks/0992/b/REVIEW-2nd.md` (Wikimedia Commons) and what they say is different on ours. Look at them yourself. A site that refuses: say which, do not go round it. **No maker's name, logo or livery** on the model or in its file names.

## The same rules for a and b

1. **Do not look at our own model** (`claude/intelligent-einstein-52qvg0`, `tasks/0891_page/g/`), nor at the other's branch.
2. **Must move, each a part or group of its own:** upper carriage on the undercarriage · mast lean and mast raising with their cylinders (barrel and rod apart) · hammer on the mast · the hammer's drop weight · winch drum · both tracks (as one shape each is enough) · cab door.
3. **Must be there:** what one sees at 5 m: cab with glass and seat, steps, rails, hoses as solid tubes with a big loop, ropes and sheaves, counterweight, mast guides, hammer, a pile in it.
4. **Out comes one STEP** with a tree of named parts, colours, in millimetres, standing on z = 0, for a pose with the mast upright. No open shells.
5. **Two rounds, no more:** build, look at it from six sides beside the photos, mend the largest differences once. Stop then: how good it is after the same effort is the question.
6. **Write down:** start and end of each round · number of parts and size of the file · what went wrong · which sizes are off against the table, measured on the finished STEP · what is guessed.
7. **Files:** on your own branch only, in `tasks/1001/a/` or `tasks/1001/b/`: `rig.step`, `REPORT.md`, six pictures up to 300 kB each. A STEP over 50 MB: say so in the report and make it coarser. Commits with `[skip ci]`. No pull request, nothing to `main`.

# 1001a – In Claude 3D Builds

**Branch:** `task/1001a-rig-3d-builds`. Use the artifact type **3D Builds**, not a script or another CAD program. Export the STEP from it, and send it to the owner in the chat too. Also say: does the moving part work there (Try it), and what did its stress test say about one part you choose: is that of use to us?
**Usage:** the owner does not measure it (many other tasks run at the same time). At the end, when the skill `explain-usage` is in your list, use it and put this chat's own tokens in the report; else only the times. Never ask him for numbers.

# 1001b – In ChatGPT

**Branch:** `task/1001b-rig-chatgpt`. CAD by code (build123d, CadQuery or what you prefer, from pip), solids and not a mesh. Keep the script beside the STEP. Say what of it could make a second size of rig by changing numbers. The rule "no code" of `AGENTS.md` does not hold for this folder on this branch.

# 1001c – Side by side

**Branch:** `task/1001c-rig-compare` (waits for "READY" of a and b). Ours: the piling rig of 0891g, from `claude/intelligent-einstein-52qvg0`, as it is.
1. Import both STEP files into the app as a user would. Note: import time, parts, triangles, names, colours, tree, faults.
2. Set up the moves of rule 2 with the app's own tools; how long it takes and what does not work. Ours has them already: say what they can do and what not.
3. The same six pictures of all three: page view, 5 m, close-ups of cab, hammer, mast head, and mast leaning with the hammer down. Same ground, light, camera, pose; paint in the same colours by the app's looks.
4. Count for each the ten differences named in 0992b: there, half, missing. Check the main sizes against the table.
5. **Page for the owner** (`tasks/OWNER-PAGES.md`, its four lines first): the three as **A, B, C in mixed order, without saying which is which**, he picks the best per picture, then a fold shows the names, times, numbers (tokens only where a chat could read its own). Phone and PC.
6. **Findings:** for each kind of model we make (vehicle with many choices, one ship, customer's tool, lifting gear, background thing): which way, what it costs, what has to be built in the app for it. What one variant more costs in each way. Not more than one page.

**Fairness, to be said on the page:** ours had more rounds before and serves many machines of its kind; a and b knew the ten differences, ours was made without them.

## Reports

(a and b in their folders; c here)

### 1001c (30 Dec 2026)

**Page for the owner:** https://claude.ai/artifact/S4jjur4MADz53zJnYChGQ7 (private to him; its source: `tasks/1001_page/`). Waits for his picks.
**Which is which (closed on the page until he opens it): A = ChatGPT (1001b), B = our own code (0891g), C = Claude 3D Builds (1001a).**
Branch `claude/hopeful-franklin-bxac6n` (the session may push only there, not to `task/1001c-rig-compare`). Never merged, nothing in the app.

Measured on the 4-core web machine, with the app as on our rig's branch (26 Dec).

| | A | B | C |
| --- | --- | --- | --- |
| Import (Normal) / drawing | 22.2 s | 7–9 s | 25.1 s |
| Parts | 217 | 53 pieces | 139 |
| Triangles | 445,158 (191,100 in one drum's rope) | ~187,000 | 950,554 (588,000 in 12 hoses) |
| Joints + cylinders made | 8 + 4 | built in | 8 + 4 |
| Find joints…: found / ticked / useful | 6 / 3 / none | – | 24 / 19 / drums and rope wheels only |
| Ten differences: there / half / missing | 10 / 0 / 0 | 2 / 6 / 2 | 8 / 2 / 0 |
| Width; mast top; height without mast (mm) | 3,490; 19,500; 3,400 | 3,490; 19,440; 3,542 | 3,490; 19,500; 3,423 |
| Drop weight | 6.0 t | ~4 t (estimated from its block) | 6.1 t |
| Second size | lower mast: 15 s; narrower tracks: stopped at its own check | one choice, 7 s | not tried |
| Making time | ~8 min | not known for the rig alone | 24 min |

- **Moves.** On A and C every joint moved the right parts and came back exactly. They were made by a script with the
  buttons' own calls; the owner's time by hand was not measured. Hoses and ropes stay behind on both.
- **Cylinders.** C right from 18° back to 18° forward. A's rods start where the barrels end, so they are too short: 951 mm
  at 18° forward, 103 mm at 12° sideways, 256 mm when the boom rises 20°.
- **On ours** the lean, the hammer and an open door were tried, the other moves were not. No machine's tracks run.
- **The comparison is not even.** Ours had more rounds before and serves a family of machines; a and b knew the ten
  differences, ours did not. The differences were counted by eye. Ours has no own colour for hammer and mast yet: for the
  pictures it was drawn in three pieces. In the upright pictures each hammer stands on its own pile, so at another height.

**Findings per kind of model** (one machine, one try each):
- **Vehicles with many choices, lifting gear:** our own code. Give it the differences from photos at the start, and A's and
  C's shapes as the example for its next round.
- **A ship or a machine that exists once:** CAD by code (ChatGPT or Claude); ask for rods that reach into their barrels and
  for hoses grouped with the part they hang on.
- **A customer's tool:** the customer's own STEP, else CAD by code from the drawing.
- **Background:** either way, once; check the triangles first (hoses and drum rope were ~60 % in A and C).
- **3D Builds:** good for trying something in the chat; here three times as long as A and twice the triangles.

**For the app (lead: follow-up tasks?):**
1. The look rule reads the group name "Upper carriage" as a linear guide (`core/part_types_data.py`, word CARRIAGE):
   45 parts of A and 4 of C came in as bare metal.
2. Find joints… does not read names like Hammer, Mast, Winch drum.
3. Hoses from a STEP should be easy to swap for the app's hoses, which follow.

**Checked:** the page in a browser at 1400 and 390 px (no script errors, nothing sticks out, the picks line copies); loaded again
at both widths after the last changes of wording. No tests and no GitHub run: no app code changed. Model: Opus, as planned.
**Open:** the owner's picks.

