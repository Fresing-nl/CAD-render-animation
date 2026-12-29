# 0970b – Update and printed scale model · 29 Dec 2026
Second reviewer · Codex (GPT-6) · assigned GPT-6.3 Astra, Medium per 0970 · main 7f7fda11c including 0944 and 0953.

**Verdict so far – faults.** A hard stop can cost the only complete installation. The next attempt can say the old version works with a file missing.

## Faults

Linux stand-ins below use `env` from `tests/test_update_end_0944.py:38`, a fresh plan per run and the real helper and window text. Paths below start at `fresing_render/`.

1. **The next attempt can erase the good backup.** In a child running `H.run`, have `run_install` remove `old_only.py` and exit immediately with `os._exit(77)`. The backup still matched all original bytes. Run again with `FAKE_BLENDER_FAIL=1`. The file was still missing, the backup gone, and the window said “The old version 0.2.14 still works”. A hard stop leaves no failed-restore note. With the manifest intact, `update_helper.py:1243–1250,1287–1310` replaces the good copy with the incomplete tree.
   - Stop instead just after `os.replace(dst, aside)` in `_swap_back` (1376–1418) during the retry after that deletion. The live folder was absent. The next run reported no installed version and asked for Install.bat despite the intact backup. Record a completed backup before starting the installer and recover interrupted swaps before cleanup.
2. **Different bytes can pass the rollback check.** Have the failing installer replace `old_only.py` contents `old` with `NEW`, restoring the original nanosecond mtime with `os.utime`. Let both tries fail normally. The helper kept `NEW`, discarded the backup and again said 0.2.14 still works. `update_helper.py:1197–1207` uses shallow file comparison. Compare contents even for matching size and time.
