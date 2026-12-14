# 0584d – The merge train on GitHub: sessions queue and stop, one version per train run

**Who:** worker · **Status:** open – can start · **Branch:** `task/0584d-merge-train`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** new `.github/workflows/merge-train.yml` (from `tasks/0584/merge-train.yml.draft`), `tools/merge_train.py` (`--step`, a batch's catch-up plan over several green commits, `after_red`), `tools/ci_status.py` / `tools/stamps.py` (the train's calls only), new `tests/test_merge_train.py` (the 19 tests of the study branch `task/0584-study-merges-without-waiting` as the start), CLAUDE.md §2 ("One merge at a time") and §7 – rewritten at the switch-over
**Not:** app code
**Waits for:** nothing (0584a, 0584b, 0584c merged)

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0584-study-merges-without-waiting.md` – §3 (b), §4, §5, §6 point 2, "Choices for the owner" + the owner's answer

## The owner's picks

- 0584 (10 Dec, all ★): our own train run by GitHub; a GitHub App "Fresing merge train" as its key; one version per train run
- Owner 14 Dec: he creates the App when this task asks

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Build the train (workflow + `merge_train.py --step`): takes `tasks/QUEUE.md`, merges up to K green branches onto `main` with the counts driver, `stamps.py --land`'s writing for the batch (version, CHANGELOG from every `changes/` fragment, `"next"` stamps), pushes `train/<version>`, on green fast-forwards `main`; on red `after_red` sends back the task whose files the failing tests name, else halves.
4. **WAITING FOR YOU (the key):** when the workflow needs its token, push the branch and stop with numbered click steps for the owner – create the GitHub App "Fresing merge train" on Fresing-nl (this repository only; Contents + Actions read and write; no webhook), install it, make a private key, and store what the workflow reads as the repository secret `TRAIN_TOKEN` (or the App id + key as two secrets – say which). Say what he should see when it worked.
5. **Dry run first:** a mode that builds and tests a batch on `train/dry-*` and never moves `main`; run it on 2–3 real queued branches (or test branches of your own), report the times.
6. **Switch-over only after the lead's OK** (lead review before merge): until then sessions keep the claim path (0584b); after it, CLAUDE.md §2 / §7 say: green `[full run]` → `changes/` + `"next"` → `merge_train.py --queue` → report push → end the turn. The claim path stays as the fallback (`--claim` still works).

## Done when

- the dry run green on a real batch with its times in the report
- the owner's App + secret in place (WAITING FOR YOU answered)
- lead review before the switch-over commit
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0584d.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
