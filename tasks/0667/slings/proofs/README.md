# Proofs – slings review (run from /home/user/CAD-render-animation)

- `PYTHONPATH=. ~/venv/bin/python -m pytest -q -p no:cacheprovider tasks/0667/slings/proofs/test_hand_calcs.py -s` –
  core hand calculations A–E (choke on a Ø300 pipe, choke shares, basket on a box, edge table). Printed "6 passed,
  5 xfailed" (re-run by the worker: the same): the xfails are findings W1 (×2), W2 (×2), K1 (strict – they pass once fixed).
- `~/venv/bin/python -m pytest -q -p no:cacheprovider tasks/0667/slings/proofs/test_slings_app.py -s` – bpy module: a
  real model update (moved / placed / renamed / removed / shorter), the Put on sentence in Imperial, the words page's
  mesh passes per draw. Printed "7 passed, 1 xfailed" (the xfail = K2); "PUT ON (imperial): On the load: tilt 0.0°,
  rating 1.60 t"; "WORDS PAGE: one draw … = 2 full-mesh distance passes".
- `PYTHONPATH=. ~/venv/bin/python tasks/0667/slings/proofs/make_wrap_variants.py <dir>` – writes base / moved / placed /
  renamed / removed / shorter .step (used by test_slings_app.py).
- `PYTHONPATH=. ~/venv/bin/python tasks/0667/slings/proofs/time_spot_distance.py` – printed "64128 triangles:
  spot_distance 43.6-47.8 ms (median 44.2) per end; two ends per words-page redraw ~88 ms".
