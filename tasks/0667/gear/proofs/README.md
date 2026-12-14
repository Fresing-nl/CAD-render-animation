# Proofs – gear area (run from the repository root)

- `test_hand_cases.py` – `~/venv/bin/python -m pytest -q -s -p no:cacheprovider tasks/0667/gear/proofs/test_hand_cases.py`
  (bpy module, ~10 s). Printed case A: angles 32.07°/47.31°, rating 3150 kg, leg 79 %, shackle 53 %, master link 57 %,
  hang 1909.8 / 1397.6 kg, C2 61 %, Imperial 6945 / 5512 / 9722 / 10 472 lb; case B: rating 6615 kg, legs 76 % ok, C3
  104 % red, hang 1301 / 2313 / 0 / 2346 kg, "limited by chain leg A" with leg A slack; Imperial put words "The set
  carries 3.15 t – less than the load's 4.00 t", canvas "Rating 3.15 t · load 4 t". 3 passed.
- `test_hole_sizes.py` – same command with this file. LUG Ø40.4 mm = hand 40.4, PADEYE Ø76.0 = hand 76.0; Imperial:
  main hover "Hole Ø2.992 in", gear window "Hole Ø76 mm – click: lifting point 1". 3 passed.
- `test_gear_list_words.py` – same command (pure Python). "Skid: 4 legs" → "4 legs", "AT-40: tandem" → "tandem",
  "Job12:west" → "west"; hook-only set "Lifting gear set – 1 items"; crane hook counted ("10 items"); tooltip "Bow
  shackle – WLL 4.75 t" and "Chain leg 0.394 in" in Imperial. 3 passed.
- `old_project_make.py` – `git archive v0.2.389 fresing_render tests/test_lifting_rigging.py tests/data | tar -x -C
  <old>`, then `cd <old> && ~/venv/bin/python -I <repo>/tasks/0667/gear/proofs/old_project_make.py <old> <out.blend>`:
  writes a 0.2.389 project (pump skid hung on AT-40, chain 4-leg + shackle 4.75 t). Printed "saved".
- `old_project_open.py` – `~/venv/bin/python -I tasks/0667/gear/proofs/old_project_open.py <repo> <old.blend> <outdir>`:
  format (1, '0.2.389'), rigging words read, plan info OK, PDF 2 pages, Set the load OK, a card takes it off the hook;
  "ALL OK", no traceback.
- `app_undo_gear.py` – real app: `flock <lock> ~/venv/bin/python tools/web_install_app.py --user <user>`, then
  `flock <lock> env BLENDER_USER_RESOURCES=<user> UITEST_OUT=<out> xvfb-run -a -s "-screen 0 1920x1200x24"
  ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 1920 1200 --app-template fresing_render
  --enable-event-simulate --python tasks/0667/gear/proofs/app_undo_gear.py`. Card, 4 picks, Put on, Take off, Remove
  point, own_gear_remove: each Ctrl+Z / redo right, no crash – 26 / 26 PASS.
