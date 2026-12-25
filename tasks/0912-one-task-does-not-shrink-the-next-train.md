# 0912 – A task that is sent back does not make the next train small

**Found by:** lead, 26 Dec 2026, 00:30 Amsterdam · **Who:** worker · **Model:** Opus · effort High (merge tooling) · **Status:** waits for 0902 on `main` (same file, `tools/merge_train.py`)
**Area:** `tools/merge_train.py`, its tests. **No version** (`--no-version`)

## What was seen

- 26 Dec 00:17: the train "could not be written": the step dump (`tests/data/steps_0585g/dump.json.gz`) had rows nobody's change explained. No task was named, so the next train was cut to one task (`hold`).
- 00:21: that one task, 0854c, was the cause and was sent back. **The limit of one stayed** (`_start` hands the old `hold` on), so the next train takes one task as well, with 21 waiting. A train takes about 45 minutes whether it holds one task or six.

## To do

1. A smaller train whose task or tasks were sent back has done its work: the limit goes, the next train takes up to 6 again. It stays only when nobody was found.
2. When the lists cannot be written for a batch, find out who it is in the same step: write them with each rider alone (or halves), send that one back by name, and go on with the others. A time limit for it; not found within it = as today.
3. Say it in the log: "0854c alone is the cause; the other five ride".
4. Look first at what 0902 brought (finding the guilty task after a red test): use its way, not a second one.

**Independent tester (yes, merge tooling):** two guilty tasks in one batch; two that are guilty only together; the guilty one last; a limit from a red run (stays as it is today).
**Done when:** the tests · one green `[full run]` · queued.
