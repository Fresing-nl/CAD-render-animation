# Task 0584 – the analysis scripts (as run, 10 Dec 2026)

They read a folder of raw GitHub API answers (`RAW`, default `/tmp/0584-raw`, not committed – a few MB):
`claims.txt` (`git log origin/main --since=2026-12-04T23:00 --until=2026-12-10 --format='%H|%aI|%cI|%s' -- tasks/MERGING.md`),
`releases.tsv` (`gh api repos/…/releases` → tag, created, published …), `runs_*.json` (`gh api …/actions/runs?created=…`,
4 Dec 20:00 – 10 Dec 03:00 and 2 – 4 Dec), `jobs/<run>.json`, `prelog/<run>.txt` (the precheck job's log).

Order: `merges.py` (claim log → events.json) → `table.py` (merges.json) → `seg.py` (segments.json: where the hold
goes) → `jobs.py` (jobs of the merge runs) → `why.py` (why each merge run was full, from the precheck's Mode line) →
`idle.py` (green → claim, the free hours) → `replay.py` (the catch-up planner of today on each real merge).
`replay.py` reads `$RAW/replay_in.json` (= `data/merges.json`), runs from inside the repository on 4 processes, writes
`$RAW/replay.json` (= `data/replay.json`); about 1 min per merge on the 4-core web machine.
Their outputs are in `../data/`.
