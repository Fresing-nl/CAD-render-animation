# 0438 – The version claim runs out by itself (one quiet session no longer stops every merge)

**Who:** worker · **Status:** running · **Branch:** `ccr-43484216-rc81i6` (the session's branch; claims with `--task 0438`)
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

- [ ] Points 1–6; `python3 -m pytest tests/test_ci_tools.py` green locally
- [ ] Lane run while building (the `tools/ci_*` files run their own checks); **one `[full run]`** green;
      `python3 tools/ci_status.py --claim --no-version` (no version: tools + CLAUDE.md only); merged; report filled in
- [ ] Report: **In short (for the owner)** in plain words – what happens now when a session stops while it holds the claim

**Running beside it:** every task of the 30 Nov night wave (see 0437's block); none of them edits `tools/ci_status.py`
or `tests/test_ci_tools.py`. **0358** holds `tools/ci_precheck.py`. Claim: **0428** holds it at the time of writing (0.2.297)
– queue behind it like any task. The 0382 case (merged, not unclaimed) is point 1's "merged" case: make sure a test
covers exactly it.

## Report (filled in by the chat that did the task)
