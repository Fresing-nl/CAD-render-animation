# 0970b – Update and printed scale model · 29 Dec 2026
Second reviewer · Codex (GPT-6) · assigned GPT-6.3 Astra, Medium per 0970 · main 7f7fda11c including 0944 and 0953.

**Verdict – faults, follow-up needed.** A hard stop can cost the only complete installation. The next attempt can say the old version works with a file missing.
Update also overlooks a running print. The preview miscounts scaled copies and omits the cylinder warnings.
A redirect can continue offline, and the company guide misses a possible download host. Medium suited these checks.

## Faults

Linux stand-ins below use `env` from `tests/test_update_end_0944.py:38`, a fresh plan per run and the real helper and window text. Paths below start at `fresing_render/`.

1. **The next attempt can erase the good backup.** In a child running `H.run`, have `run_install` remove `old_only.py` and exit immediately with `os._exit(77)`. The backup still matched all original bytes. Run again with `FAKE_BLENDER_FAIL=1`. The file was still missing, the backup gone, and the window said “The old version 0.2.14 still works”. A hard stop leaves no failed-restore note. With the manifest intact, `update_helper.py:1243–1250,1287–1310` replaces the good copy with the incomplete tree.
   - Stop instead just after `os.replace(dst, aside)` in `_swap_back` (1376–1418) during the retry after that deletion. The live folder was absent. The next run reported no installed version and asked for Install.bat despite the intact backup. Record a completed backup before starting the installer and recover interrupted swaps before cleanup.
2. **Different bytes can pass the rollback check.** Have the failing installer replace `old_only.py` contents `old` with `NEW`, restoring the original nanosecond mtime with `os.utime`. Let both tries fail normally. The helper kept `NEW`, discarded the backup and again said 0.2.14 still works. `update_helper.py:1197–1207` uses shallow file comparison. Compare contents even for matching size and time.

3. **Update allows a print to be interrupted before delivery.** Start a real `print_model.Task` with the cubes in 5. Set `ops_print_model.STATE` to running with that task, as at `blender/ops_print_model.py:131–136`. Stand in for an installed repo and online access. With the worker still running, `blender/updates.py:212–254` returned an empty reason both before and after download. The worker exited 0 with all files in staging and no destination folder. Only calling `Task.poll()` placed them (`blender/print_model.py:557–599`). The update can quit the parent at lines 602–627 of `blender/updates.py`. Wait for placement or cancellation at both checks.
4. **A redirect still makes a request after online access is switched off.** Call `core.updates.check` with a live `allowed` flag. On the loopback server set it false as soon as /index.json arrives, then reply 302 to /next. The log showed GET /index.json with access on and GET /next with access off. The check returned error after /next returned 404. `core/updates.py:327–339` lets urllib follow redirects without another check. This matters even for the normal GitHub redirect.
5. **The window counts every copy as too small if one is small.** In Blender 5.2.3 put a 1 m cube named Pad under Outer → Inner. Link two copies with the same part name at x = 2 and 4 m, both scaled to 10%. Hide the last. At 1 ∶ 100 with a 2 mm cutoff, `before_words` said “2 × Pad” left out. Make reported “1 × Pad” left out. The STL measured 10 × 10 × 10 mm and the plate 3MF contained one 12-triangle cube. `blender/print_model.py:379–411` applies the thinnest copy's size to all. `core/print_model.py:131–142` decides per copy.
6. **The preview skips the two cylinders.** Use `tests/test_print_left_out.py`’s luffer at 1 ∶ 100, 0.1 mm cutoff. `Reading.left` had four assemblies of three parts each. `before_words` returned six thickening warnings and empty omission and joint lists. Make correctly listed all four omissions and one working joint. `blender/ops_print_model.py:81–93,277–286` never shows `r.left` under “At this size”.
7. **The company network list misses a possible ZIP server.** Serve the index from `test_update_end_0944.py:706` on 127.0.0.1 with an absolute archive URL on localhost at a second port and the matching one-byte size and checksum. Run `check` then `download`. Server one logged /index.json and /changelog.json, server two /x.zip. This is intentional (`core/updates.py:132–148`, `docs/UPDATES.md:95–97`). Both copies of `COMPANY-USE.md:139` promise the company's own server.

## Checks and limits

**Hard-stop sweep for 1.** Repeat `test_every_step_fails_once` with its App stand-in and no heartbeat or sleeps. Fork a fresh `H.run` for each call counted by `_Faults`, exiting the child at that call instead of raising. Inspect the live extension immediately. In 43 successful-install stops the old tree remained 20 times and the new manifest 23 times. With 0.2.16 expected and 0.2.15 supplied, 25 of 63 stops left 0.2.15 and two left no folder. With a failed swap, 21 of 55 left no folder. These are interruption points, not probabilities.

- 100 distinct tests passed across runs of `test_update_end_0944.py`, `test_updates_blender.py` and `test_print_left_out.py`. Two blocked socket fixtures passed on the loopback rerun. One warning in the rerun showed a background heartbeat taking an injected crash at `test_update_end_0944.py:515`. The sweep above disabled heartbeats in fresh children.
- The arm's three STLs and both 3MFs including the gap test had zero flat triangles on readback. The hidden slide, nested parts and separately ticked joint tests passed. No private material seen in the reviewed changes.
- **Not proved** – Windows restart, real power loss, the final quit during printing, external network traffic, interactive clicks, slicing and physical prints. The sweep covers the calls counted by the fixture, not every instruction inside Blender or the OS.

## Fix rows

| # | Follow-up | Files | Size |
|---|---|---|---|
| 1 | Recover interrupted swaps before cleanup | update_helper.py, tests/test_update_end_0944.py | M |
| 2 | Verify rollback contents | update_helper.py, tests/test_update_end_0944.py | S |
| 3 | Wait for print delivery before updating | blender/updates.py, tests/test_updates_blender.py | S |
| 4 | Recheck access on redirects | core/updates.py, tests/test_update_end_0944.py | S |
| 5 | Count omissions per copy | blender/print_model.py, core/print_model.py, tests/test_print_left_out.py | S |
| 6 | Show assembly omissions before Make | blender/ops_print_model.py, tests/test_print_left_out.py | S |
| 7 | Name alternate ZIP hosts | docs/COMPANY-USE.md, fresing_render/licenses/COMPANY-USE.md | S |
