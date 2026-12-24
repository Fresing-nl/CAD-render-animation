# 0876 – The test and render machine: the next steps (0876a, b)

**From:** studies 0659, 0770, 0788, 0789; the owner, 23 Dec 2026: "need to continue the research into the test / render machine".
**This repository is public:** nothing about the owner's home, network or customers. **Nothing is bought, rented or ordered in these tasks.** Accounts, payment and keys are the owner's.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (0788 T4) | Everything ready for one day on a rented machine | Opus · Medium | **now** |
| **b** (0788 T1) | Tests that fail by chance, by clock or by date | Sonnet · Medium | 0867 (same kind of files) |

**The owner's answers, 23 Dec 2026:** the machine with 64 cores and 256 GB, **if it can grow to 128 cores and more graphics cards** · a rented day first, about €50: "sounds good" · our own way of sending renders · tests in a separate virtual machine, skipping what cannot have changed. The build tasks are 0877 and 0878.

---

# 0876a – The rented day, prepared

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `tasks/0876/`, `tools/local_run.py` (small repairs). No app code

0788's plan ("Before anything is bought") is an outline by the hour. After this task the day runs from a sheet, and nobody has to think while the meter runs.
1. **One script per hour of the plan,** each stops by itself, writes its result to a file and can be started again. Tried on the web machine with a small sample.
2. **The machine again:** price and availability read today at the source, the euro price with VAT, and one or two others of the same processor kind, also in Europe. What must be asked for days ahead (limits on an account).
3. **What the day has to answer,** with the number expected and the number at which the purchase changes: minutes for a full run on 32 and 64 cores; memory; disk; 10 requests at once; speed checks alone.
4. **Prices of list B again** (0789, dated today): what became dearer or cheaper, what is hard to get.
5. **Room to grow, checked before anything is bought** (owner, 23 Dec: expandable to 128 cores, more cards later): read at the source, not from memory. Does the board of list B take two 64-core processors of this generation (power, BIOS)? Which card slots and memory places hang on which processor (block diagram in the board's manual)? How many cards of which thickness fit, with and without riser cables, and what comes after three? Which power supply, case and coolers carry the full set-up from the start? Two ways compared in euros: 2 × 32 cores now and both replaced later, or 1 × 64 now and a second one later.
6. **The owner's sheet:** numbered steps, click by click: make the account, set a spending alarm, start, paste one line, **switch off and delete**, how to see that nothing runs on. The most it can cost if something is forgotten, in euros.
7. **Two small measurements on the owner's PC,** each under 15 minutes of his time: the graphics memory his heaviest project takes (0789, "Measure before buying"), and how long real-app tests take with the window on the card (0788 T7), if a script can do it alone.

**An independent reader** (a subagent) follows the sheet as if it were the owner and names every place where it gets stuck.
**Done when:** scripts tried on the sample · the sheet · price and the most it can cost · what each answer means for the purchase · row "waiting for the owner's yes", `[skip ci]` unless `tools/` changed.

---

# 0876b – Tests that fail by chance, by clock or by date

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** (lead, 24 Dec) · **Branch:** the session's
**Area:** the tests listed in `tasks/0788/REPLAY.md` ("Chance", "Calendar date"); `Reach.state`'s race in the app (`core/locations.py`)

Between 11 and 21 December 122 of the red results were no fault of the code. Helps every task today, with or without a machine.
1. Go through REPLAY.md's lists. What 0791, 0745b and 0867 mended already is ticked off with proof, not done twice.
2. Each one left: the cause in a sentence, then steady: count, processor time, wait for the thing itself, a fixed date. **Never a looser limit without the reason.**
3. `Reach.state`'s race is a fault in the app: a test that failed before, then the fix.
4. **Added 24 Dec:** the real-app test `liftdrawing` measures "a few ms a step" by the clock and fails on plain `main` too (0825a: 44 – 77 ms of 20 allowed on the web machine); 0860g mends it on its way in: check that it did, else do it here. Also go through the trains that went red on 23 and 24 December (`tasks/TRAIN.md`, "Left the train").
5. Proof: 30 times in a row beside four busy processes, and still red when the app is made wrong on purpose.

**Done when:** the list with a tick per line · one green `[full run]`, report, queued (`--no-version` if only tests changed).

---

## Report 0876b

**Chat / date:** web session, 24 Dec 2026. Sonnet · Medium – right for it. No subagents.

**In short:** the causes found are fixed. Two of them turned merge trains red today (`locations`, and
`liftdrawing`). One was a small fault in the app: a folder's answer could read "not known yet" although it was there.

### The list

| Check | State | Cause and proof |
| --- | --- | --- |
| `switch`, `quiet`, `names`, `welds`, `libraries` | ✓ done by 0791 | fixed waits, a render-engine freeze, a window taken for a closed one; 0791's table (50 – 100 green each) |
| `lessoni`, `liftdrawing` "no pass while the crane moves" | ✓ done by 0745 | 0745's report |
| `test_modes`, `web3d.surroundings`, "Offer the release" | ✓ done by 0791 / 0790 | 0791's table |
| Speed limits (drag plan, drum, …) | ✓ done by 0745 / 0745b | their reports |
| `test_step_kinds_0585g` dump | ✓ done | keys compared within 1e-4 (`_near`) |
| Calendar: the two ToolBox files | ✓ done by 0762 | the clock set 400 days ahead: 131 of 132 pass; the one left writes a lock file with today's real date, so only the faked clock calls it old |
| `maker_roads`, `test_workshop_gen::test_quick`, `tourui`, `crashstart` (seen after the replay) | ✓ done | in `main`: a wait for the dragged point, the time scaled, 0867, 0832 |
| `startupdate` time box | waits on the train | 0847c raises it to 14 min |
| `leadmotions` (once, 12 Dec) | ✓ fixed here | checks after fixed pauses: 23 of 28 four times in a row beside four busy processes; the Client view's top bar failed on the idle web machine too. Now waits for the thing itself and takes the top-bar pictures again |
| `liftdrawing` "a few ms a step" | ✓ fixed (0860g's file, taken over unchanged) | it timed the runner's screen; now the cost of one working out + how often |
| `locations` red on the trains of 24 Dec 17:33 and 18:34 | ✓ fixed here | `liftingmake` in the same job left its library folder in the settings; each real-app test now starts without it. Reproduced locally (same failure), then 17/17 |
| `Reach.state` race (app) | ✓ fixed here | the answer was in before the helper thread had written it down; new test red before |
| `test_items_of_an_unreachable_folder_are_left_out_quickly` (found here) | ✓ fixed here | 1.1 s beside four busy processes against 1 s: the dead server now never answers during the test, limit 5 s (any wait for it is 8 s or more) |

**Not chance, so not changed:** `test_app_search` top 3 and the guide search against MiniSearch (trains of 24 Dec) are
the same on every machine: they fail when the guide texts of several tasks meet. Green on this branch.

### Proof (4-core web machine, four busy processes beside)

| Check | Green | Red with the app made wrong |
| --- | --- | --- |
| Folder tests (race, unreachable, threads) | 30 of 30 | new race test red without the fix; a 30 s wait for folders: red |
| `leadmotions` | 10 of 10 | timeline never fitted: red (27/28, "never came") |
| `liftdrawing` | 4 of 4 here, 7 of 7 by 0860g (not 30: 4 min a round) | 0860g's report |
| `locations` | not a timing fault: red without the fix, green with it | – |

**Tested:** 648 tests of the areas touched, then `[full run]` 51642592602: green at the first try (12 min, 174 jobs).
**Runs: two** – the first `[full run]` was cancelled by the second push, made after the load proofs found two more tests.
The row "running" went to `main` after the fixes were written, not at the start.

**Open points (for the lead)**
- `tests/test_chain_make.py::test_eight_tracks_…_within_five_milliseconds` (0868b, not on `main`) times the clock
  without `tests/steady.py`; red once on 24 Dec. For 0868b when it comes back.
- 0868b was sent back at 18:34 for `locations` alone as far as the log says: it can queue again once this has landed.
- 0860g carries the same `liftdrawing` file: whichever lands first, the other merges without a conflict.
