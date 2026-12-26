# 0438 – The version claim runs out by itself (one quiet session no longer stops every merge)

**Who:** worker · **Status:** done (merged 30 Nov ~17:3x, no version) · **Branch:** `ccr-43484216-rc81i6` (the session's branch; claims with `--task 0438`)
**Started by:** lead, 30 Nov 2026 (owner 07:4x: "there is constantly one task that should go through GitHub but
doesn't and everything gets stuck from that one task") · **Model:** Opus · effort Medium
**Area:** `tools/ci_status.py` (claim functions only), `tests/test_ci_tools.py`, CLAUDE.md section 2 "One merge at a
time" (the claim bullet only) and section 5's `ci_status.py` lines.
**Not:** `tools/ci_precheck.py` (0358 holds it – if the precheck's claim warning must change, do it only after 0358 has
merged, update your branch to `main` first), `tests.yml` / the workflows, `tasks/MERGING.md` by hand.

## Why

The claim (task 0383) lets one task merge at a time. A session that ends its turn while it holds the claim stops every
other merge until the owner notices: 0377 (hours), 0386 (15 h), 0389 (63 min), **0382 (30 Nov: claimed 00:26,
fast-forwarded `main` at 03:51 – 0.2.296 out – but never ran `--unclaim`; freed 07:37 after the owner restarted it,
~10 finished tasks waited behind it)**. Today's rule says "ask the owner – never take
it over", so the owner is the only way out, often at night. That rule goes.

## Do

1. **An expired claim.** In `ci_status.py`, `claim_expired(claim, now, api)` → a reason string ('' = not expired). A claim
   has expired when **all** hold: the claim is older than `EXPIRE_MIN = 45` min; its branch has had **no push for 45
   min** (`_branch_moved`); **no run of its branch is `queued` / `in_progress` / `waiting`** (a catch-up stuck in the
   queue is still a live claim); and `main` does not contain the branch's newest commit (merged = only the unclaim is
   left: the next `--claim` frees it with a line "0382 had merged, claim freed"). GitHub not reachable → never expired.
2. **`--claim` takes an expired claim over.** It writes the new claim line and under it one line
   `took over from task NNNN (0.2.NN, <branch>): no push since <dd Mon HH:MM>, no run going` and prints the same.
   The taker claims the **next free version** as today (`next_version` already skips released numbers; the old
   holder's number is free again unless it was released). Keep `--claimed` and the precheck's warnings working;
   `describe_claim` says "expired – the next `--claim` takes it over" instead of "ask the owner – never take it over".
3. **The old holder finds out.** `--wait` (every exit) and a new `--check` print "You lost the version claim to task
   NNNN at HH:MM: do not fast-forward main; when your branch is green again, `--claim` once more (you get a new
   number)" when the branch's task no longer holds the claim, and exit 3. CLAUDE.md step 4 says: run
   `ci_status.py --check` right before the fast-forward.
4. **`--unclaim --force`** (exists) stays for the lead; CLAUDE.md names it for the lead only.
5. **CLAUDE.md section 2:** replace "never take it over" with the new rule in a few lines; keep "a worker never ends its
   turn while it holds the claim". Section 5's command list: `--check`.
6. **Tests** (`tests/test_ci_tools.py`, a fake `api` as the 0400 tests do): expired / not expired for each condition
   (young claim, recent push, run queued, run in progress, merged, GitHub down), take-over line written and printed,
   the old holder's `--check` / `--wait` exit 3, an unexpired claim still refused with today's text.

## Done when

- [x] Points 1–6; `python3 -m pytest tests/test_ci_tools.py` green locally
- [x] Lane run while building (the `tools/ci_*` files run their own checks); **one `[full run]`** green;
      `python3 tools/ci_status.py --claim --no-version` (no version: tools + CLAUDE.md only); merged; report filled in
- [x] Report: **In short (for the owner)** in plain words – what happens now when a session stops while it holds the claim

**Running beside it:** every task of the 30 Nov night wave (see 0437's block); none of them edits `tools/ci_status.py`
or `tests/test_ci_tools.py`. **0358** holds `tools/ci_precheck.py`. Claim: **0428** holds it at the time of writing (0.2.297)
– queue behind it like any task. The 0382 case (merged, not unclaimed) is point 1's "merged" case: make sure a test
covers exactly it.

## Report (filled in by the chat that did the task)

**In short (for the owner):** a session that stops while it holds the version claim no longer blocks every other
merge. After 45 minutes with no push and no test run on its branch, the next task that runs `--claim` takes the claim
over by itself and notes whom it took it from. A task that already merged but forgot to give the claim back (0382's
case this night) is freed at once by the next `--claim`. If the stopped session wakes up later, its next `--wait` or
`--check` tells it plainly that it lost the claim and must not merge; it claims again and gets a new number. You no
longer need to wake up for it.

**What changed**
- `tools/ci_status.py`: `claim_expired(claim, now, api)` (`EXPIRE_MIN = 45`): expired when the claim is > 45 min old,
  the branch had no push for 45 min (the newer of its head commit's date and its newest run's start), no run of the
  branch is queued / in progress / waiting / requested / pending, and `main` lacks the branch head. Main has the head →
  "merged: …", freed whatever the age (once no branch run is going). Any GitHub error → never expired.
- `--claim` takes an expired claim over: the new claim line + under it `took over from task NNNN (0.2.NN, <branch>): no
  push since <dd Mon HH:MM>, no run going` (merged case: `task NNNN had merged (…), claim freed`), printed too, and in
  the commit subject after "Version claim: V for task T". The next free number as before (the old holder's number is
  free again unless released). The note line goes with its claim line (`write_claim`, `claim_note`).
- `--check` (new) and every exit of `--wait`: "You lost the version claim to task NNNN at HH:MM: do not fast-forward
  main; …", exit 3. Found from the history of `tasks/MERGING.md` on main (`lost_claim`): the task's newest held
  version and the one after it – by task number, or by branch when the branch name has none (session branches).
  A freed-after-merge claim says so and exits 0. `--unclaim` of a lost claim prints the same line.
- `describe_claim` (`--claimed`): "expired – the next `--claim` takes it over" replaces "ask the owner – never take it
  over". `claim_quiet` and the precheck are unchanged (the precheck only reads the claim line; `ci_precheck.py` not
  touched).
- CLAUDE.md section 2: the new rule in place of "never take it over", step 4 runs `--check` first, `--unclaim --force`
  for the lead only; section 5 lists `--check`.

**Tested**
- `tests/test_ci_tools.py`: 111 passed locally (4 new tests: each expiry condition – young claim, recent push, a new
  run, queued / in progress / waiting, merged, identical, GitHub down; a take-over in a local git "GitHub" with the
  line written and printed and the taker getting the unreleased 0.2.297; the old holder's `--check`, `--wait` and
  `--unclaim` (exit 3 / the line), found by branch alone too; the 0382 case merged → freed; an unexpired claim still
  refused with today's text; CLAUDE.md has the rule).
- Live, read-only: `--claimed` / `--check --task 0438` against GitHub; `claim_expired` on 0382's real claim line
  (`task/0382-web3d-light-calibration`) answers "merged: … claim freed".

**Runs:** one `[full run]` (46369709994, green, 30 jobs; no lane run before it: the code was finished and its tests
green before the first push), then after the claim one run of the merge of `main` (46461424365: a **lane** run – a
no-version branch never gets a catch-up, as for 0400 –, green), then the fast-forward; `main`'s own run tests the
combination. The claim took ~6 h to get (green ~11:20 → claimed 17:23): 0419, 0421, 0425 held it in turn – 0425 took
it 17 s after 0421 freed it, between two of my once-a-minute checks, although the owner had put 0438 next. Each was
live by the new rule (a run going), so none was taken over.

**Open**
- `tools/ci_usage.py` counts a taken-over claim as never freed (its "freed" pattern knows only "free again"): its
  "Held min" for the old holder runs on. Small follow-up in the CI lane (not in this task's area).
- `--wait` now does a `git fetch` of main at its end (a second or two).
- **The claim still has no queue** (0400's open point, seen again here): "you are next" cannot be kept by the tool – a
  queue line in `tasks/MERGING.md` that `--claim` respects would.
- **Lead's point of 30 Nov 10:2x (not done – waits for 0358):** `ci_precheck.on_merge_path` should count ANY run of the
  claim holder's branch as the merge path, not only a catch-up (0416a's full run after 0428's `reimport.py` got 2
  jobs at once while the 16-slot reserve stood empty; run 46375560455). 0358 still holds `tools/ci_precheck.py`
  (running, 30 Nov ~10:30), so per the brief it is not touched here. Ready change for whoever does it after 0358:
  in `on_merge_path` drop `mode == "catchup" and` from the claim-holder line (why: "a run of task NNNN, which holds the
  version claim"); flip `tests/test_ci_tools.py`'s line `assert not P.on_merge_path(…"task/0400-x", "lane", claim)` to
  `assert` and add one for mode `full` – the 0416a case. `wip_runs` already leaves every run of the holder's branch
  out of the work-in-progress count, so nothing else changes. Suggested as 0438a (CI lane, Sonnet · Medium).
