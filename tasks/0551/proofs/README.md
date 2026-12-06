# 0551 – proof scripts (findings only, not part of the test suite)

Written by the review's subagents and the worker on the web machine (bpy module, Blender 5.2.3). They are sketches for
the fix tasks, not tests to keep as they are. To run a pytest file: copy it into `tests/` (it needs `tests/conftest.py`)
and run `~/venv/bin/python -m pytest tests/<file> -q -s -p no:cacheprovider` from the repository root; take it out again.
Plain scripts: `~/venv/bin/python tasks/0551/proofs/<file>` from the root (`timer_load.py`: with the real Blender,
`blender -b --factory-startup --python …`). Run 7 Dec 2026 on `main` d002e69: 20 passed, 4 failed – as the table says.

**How to read a result:** "fault = pass" files assert what goes wrong today (a fix makes them fail – turn the assert
round in the fix task); "fault = fail" files assert the right behaviour (a fix makes them pass); "prints" files print
the numbers the report quotes (run with `-s`); "fine" tests are checks that held up.

| File | Finding (report) | Today |
| --- | --- | --- |
| `test_unsaved.py` | 0515 #1 two unsaved projects share one key | fault = fail |
| `wipe.py` | 0515 #3 the queue file wiped | prints 3 jobs → 1 |
| `test_saveas.py` | 0515 #4 Save As leaves the jobs behind | fault = fail |
| `test_resurrect.py` | 0515 #6 undo brings back a removed job | fault = fail |
| `drawcost.py`, `stress.py` | 0515 #8 cost per row; the lock (fine) | prints |
| `test_wedge_reshow.py`, `refshift.py` | 0502 #1 the wedge turns with the value at the click | fault = pass / prints |
| `test_b_xv.py` | 0480c #1, #2, #3, #4, #6 (one test each) | fault = pass |
| `test_b_fp.py` | 0523 #1 (`test_cost_scales_with_whole_source`), #2 (`test_edge_*`); the rest fine | fault = pass / fine |
| `prof_read.py <n>`, `app_only.py` | 0523 #1 seconds for a source with n extra objects | prints |
| `units_probe.py` | 0536a #1–3 | prints |
| `pb.py` | 0514 #1 `PartBoxes` on a big scene | prints |
| `test_c_captions.py`, `test_c_email.py` | 0514 checked and fine (captions cost, the fit) | prints |
| `test_c_sure.py`, `test_c_sure2.py` | 0527 #2, 0528 #1 the Build record made unsure | fault = pass |
| `test_c_remade.py` | 0532a #1 a remade hidden object is shown by the pass | fault = fail |
| `test_c_lens.py` | 0528 #2 Make it a curve loses the zoom | prints 120 → 50 mm |
| `test_c_path.py` | 0528 #3 (`test_remove_to_one_point`, no message), the orbit (fine) | prints / fine |
| `timer_load.py` | 0544 #1 a non-persistent timer is dropped at File > Open | prints True → False |
