# 1054m · Blender 5.3.1 trial

**Recommendation — stay on 5.2 LTS until the PC comparison.** The current support window runs to July 2028.
A move now needs both a fix for the compatibility issues below and a clear gain on the PC. Aim for 30 fps
in Live with no pause over 100 ms and no loss of detail in the wires or lettering. If DLSS helps but there are glitches or missed clicks, try 5.4 first. Otherwise wait for the next LTS.
The owner decides. [Six steps](guide.md) · [Trial progress](PROGRESS.md).

## Scope

Base 3272e3df3 (1041f, app 0.2.759). Main had the queue claim and the brief at 5d4d7591f.
This branch is disposable. No release, installer change, queue entry or merge. No change to a project of the owner.
The kit uses the shipped extension, template and four Windows wheels. Only the trial zip extends its manifest
through 5.3. The settings, temporary files, backups policy and results belong to the separate copies.
Windows can look up Documents independently of the profile. A first-start test caught the risk of
creating or reading normal library folders. Each launch now supplies its own empty, already configured
Locations file and setup folder. The trial runs offline after downloading the official Windows ZIPs. The 5.2.3 checksum comes from the installer,
the 5.3.1 checksum from Blender's HTTPS list. Cancel on any mismatch. No results go out automatically.

## What the PC measures

One saved 5.2.3 project from the public village map, 1 km square, with three thin wires, two yellow rails, a small
number plate and a red hose. It represents detailed edges and a built environment. It cannot predict every load in
a real project. No assets pack or private model. To remake it on Linux use a 5.2.3 bpy environment and
`python tools/trial53/scene.py <new-file.blend>`. From the repository root, with the branch-built Windows extension,
`python tools/trial53/build.py <extension.zip> <new-folder>/FR53` writes FR53.zip beside that folder.

- Four fresh full-screen sessions. Plain OpenGL and Vulkan in each version. Live on OpenGL in each, with
  the app's own automatic preview denoiser and 64 preview samples. In 5.3.1 also DLSS at native resolution,
  Quality, Balanced, Performance and Ultra Performance. Only the preview denoiser changes between Live trials.
  The capability check uses the active Cycles devices. An unavailable backend or GPU never gets a substitute score.
- Each row warms up, turns for four seconds, pans for four and rests for one (Plain) or seven (Live).
  A camera move must reach the 3D view's POST_PIXEL callback before another is issued. This measures app redraws,
  including waiting for one pixel from the card. Monitor presentation can differ. The worst gap includes the turn-to-pan change. Stillness needs no target frame rate.
  Clean time is a proxy. Every 0.2 s, compare the central 320 × 160 pixels with the last sample, requiring mean
  absolute error at most two 8-bit levels for the remaining second or longer. Gaps over 0.6 s break the sequence.
  Stable blur can pass. Compare both lossless viewport pictures at actual size.
- The memory column samples total used memory on a single NVIDIA card at the stop through nvidia-smi.
  It includes other programs and may miss peaks. Leave other work closed. The five-minute cap starts after
  setup and includes launching and loading each copy. A slow start can leave missing rows. Each attempt gets
  a fresh results directory. A missing row is inconclusive.

## Move budget in working days

These are estimates for one developer and a PC check, assuming no driver or major API regression.

| Option | Allow | Main risks and checks |
| --- | --- | --- |
| Move to 5.3.1 | 5–9 days | 1–2 for packaging, update and file checks, 2–3 for menus and panels, 2–4 for both backends, first clicks and Windows testing |
| Try 5.4 first | 5–9 days for the first move | Repeat against its final Python, wheels and drivers. This avoids one intermediate rollout. |
| Stay until 5.5 LTS | 0 now, budget 5–9 then | Keep testing 5.2 fixes. A larger API change may increase the first move. |
| Each further move to 5.4 or 5.5 | 3–6 days each | Rebuild, repeat the app, GPU and file checks and roll out again. Two further moves make 11–21 days in all if starting now. |

The brief's May and November 2027 dates are planning estimates. No future version was tested.

## What needs special checking

- The stock 5.2.3 and 5.3.1 Python distributions differ in the 3D header (13 lines removed, 31 added), File
  (3/4), Import (7/48) and Export (6/39). Reconcile the copies in `blender/quiet.py`, including the Project menu.
  Check the first real click after startup and each window switch. Task 0417's lost simulated click remains a risk.
- `blender/panels.py` lines 587, 616, 724 correctly refuse to use 5.2 memory offsets on 5.3. That can leave sections
  in Blender order after changing workspace and the Item tab visible. Check layout before changing any guard.
- I counted 86 literal `draw_handler_add(` calls in this checkout. Exercise the brief's roughly 87 drawing handlers
  on Vulkan and OpenGL, including text, picking, highlights, overlays, two windows, undo and Client view.
  The benchmark itself hides overlays to keep comparison pictures clear. It cannot sign off all drawing handlers.
  The tester found a gap missed between phases, an empty coloured frame scored clean and a broken page after a
  truncated result. Regression tests cover these. Undo, Client view or extra windows interrupt the measurement.
- The ordinary desktop app and default branch stay on 5.2.3. This trial uses 5.3.1 for the Python test suite,
  with the Linux test archive, fake update listing and asset check adjusted for that version. The standard
  Linux desktop jobs still use the normal installer pin. Windows job j runs this kit's setup, opens the same
  project with both background apps and checks extension registration, object count, settings locations and
  the 5.3 enum. Its artifact is windows-install-j. This does not test the Windows graphics card.

## First 5.3.1 run

[GitHub run on de081f994](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53358884758).
This commit records the four temporary harness changes needed to rerun the Python suite on 5.3.1.
The packaged self-test passed. The full run finished red with 175 successful jobs, nine failed
(including the verdict) and eight skipped. One Linux 5.2.3 real app catch-up job, rest3, reported only
exit code 1. Its cause could not be established from the available annotations. The Windows trial check failed without a detailed annotation. The cloud network
policy blocked its log host. The new screenshot reader needed a colour inventory entry, now tested locally.
No app assertion changed. The control restores the standard Python pins while keeping both Windows versions.

I repeated the six failing app checks individually with the two versions of bpy. All six pass in 5.2.3.
Five failures repeat in 5.3.1 here. To reproduce, run each file below separately under pytest using the
named version of bpy. The test names and the first places to investigate are below.

| What changed | Reproduce in tests/ | Result and action before a move |
| --- | --- | --- |
| Picking a face | test_hover_boxes.py, test_stale_boxes_after_a_move_a_frame_hide_show_add_and_remove | The first move, third ray. The same M30 bolt, face 4 in hover against face 1 in the scene. The points are only 0.00000053 scene units apart but the normals differ by 60°. Check choosing a working face close to an edge. A matching part alone is insufficient. |
| Quay height | test_manoeuvres_app.py, test_what_the_mouse_is_on | GitHub measured 3.000003815 m against 3 m with a 0.000003 m tolerance. Both versions passed locally. Check precision on different processors before drawing conclusions. |
| Light and dark appearance | test_modes.py, test_switch_both_ways_puts_every_field_back | Even the initial dark check differs by 50 fields. 18 header_text, 18 header_text_hi and 14 title fields no longer exist there. Rebuild the theme mapping for 5.3 and compare readability in both modes. |
| Panel order | test_panel_order.py, test_sections_drawn_late_are_put_back_in_their_order and test_sub_panels_are_put_right_among_their_siblings_only | Both fail at the deliberate memory safety guards described above. Keep those guards until the layout is proven. |
| Hall floor materials | test_maker_looks_floors.py, test_the_halls_floors_are_node_for_node_what_they_were | Both signatures contain 2,217 records. Only 20 differ. 12 Attribute nodes gained LightIndex at 0 and 8 Principled nodes gained two dispersion inputs at 0 and 20. Omitting only those new defaults in a separate comparison reproduces the exact 5.2 signature. Confirm with a hall picture before accepting a new signature. |

The old Vector Transform failure from 0417 did not recur. Of these differences, investigate face picking
and the user interface first. The speed trial measures a scripted route and cannot clear either risk.


![5.3.1 CPU sample from the packaged app, not a DLSS result](final.jpg)

## Evidence

- Linux cloud machine, AMD EPYC 9V74, four CPU quota, 16 GiB limit, no GPU. The two Python runtimes are
  bpy 5.2.3 and 5.3.1 with Python 3.13.5. The official Blender download server returned HTTP 403 here.
  The desktop UI, actual clicks, DLSS and 4K frame times still need a Windows PC.
- Both runtimes opened the first village with all 3,071 objects. 5.2.3 opened the copy saved by 5.3.1 with
  the same count and a newer-file warning. The first 960 × 540, three-sample CPU JPEGs differ by 0.154% of
  full scale RMS. This is one shot, before increasing the sign contrast. It cannot certify project compatibility
  or predict GPU speed. The 300 m alternative still contained 2,067 objects. The kit keeps the original extent.
- Both versions read the final fixture with all 3,071 objects and the updated sign. The 16 ground images
  were linked to the build checkout. The trial resolves them in the private extension. Both Linux packages passed the trial check.
  All 16 images resolved in the staged package. Both extension validators passed. Both ZIPs passed CRC checks, the four
  wheels and template were present. Local FR53.zip size 158 MiB.
- 10 kit tests passed on each version, including a simulated Windows launcher check. The 5.3.1 rerun of the update and asset checks with the first six kit
  tests passed 107 of 107. The three colour inventory tests passed on each version.
  The packaged Linux 5.3.1 self-test passed with a writable private profile, three GPU checks skipped.
  A render server test that timed out under load passed alone in 212 s. Two public kit build tests needed
  a writable home and external repositories unavailable here. GitHub did not report those failures.
  Local PowerShell syntax check found no new parse errors. Windows verification is in progress.
- One independent tester tried to break timing, isolation and reporting, read the Windows scripts and
  checked the Cycles API. No other writers. The brief requested GPT-6.3 Astra, High, appropriate for this
  Windows and performance work. Codex identifies this session as GPT-6 and does not expose a picker effort.
