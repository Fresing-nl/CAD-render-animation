# 0876 – The test and render machine: the next steps (0876a, b)

**From:** studies 0659, 0770, 0788, 0789; the owner, 23 Dec 2026: "need to continue the research into the test / render machine".
**This repository is public:** nothing about the owner's home, network or customers. **Nothing is bought, rented or ordered in these tasks.** Accounts, payment and keys are the owner's.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (0788 T4) | Everything ready for one day on a rented machine | Opus · Medium | **now** |
| **b** (0788 T1) | Tests that fail by chance, by clock or by date | Sonnet · Medium | 0867 (same kind of files) |

The other build tasks (0788 T2, T3, T5 – T7; 0789 R1 – R5) wait for the owner's choices in those two reports.

---

# 0876a – The rented day, prepared

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `tasks/0876/`, `tools/local_run.py` (small repairs). No app code

0788's plan ("Before anything is bought") is an outline by the hour. After this task the day runs from a sheet, and nobody has to think while the meter runs.
1. **One script per hour of the plan,** each stops by itself, writes its result to a file and can be started again. Tried on the web machine with a small sample.
2. **The machine again:** price and availability read today at the source, the euro price with VAT, and one or two others of the same processor kind, also in Europe. What must be asked for days ahead (limits on an account).
3. **What the day has to answer,** with the number expected and the number at which the purchase changes: minutes for a full run on 32 and 64 cores; memory; disk; 10 requests at once; speed checks alone.
4. **Prices of list B again** (0789, dated today): what became dearer or cheaper, what is hard to get.
5. **The owner's sheet:** numbered steps, click by click: make the account, set a spending alarm, start, paste one line, **switch off and delete**, how to see that nothing runs on. The most it can cost if something is forgotten, in euros.
6. **Two small measurements on the owner's PC,** each under 15 minutes of his time: the graphics memory his heaviest project takes (0789, "Measure before buying"), and how long real-app tests take with the window on the card (0788 T7), if a script can do it alone.

**An independent reader** (a subagent) follows the sheet as if it were the owner and names every place where it gets stuck.
**Done when:** scripts tried on the sample · the sheet · price and the most it can cost · what each answer means for the purchase · row "waiting for the owner's yes", `[skip ci]` unless `tools/` changed.

---

# 0876b – Tests that fail by chance, by clock or by date

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – after 0867 · **Branch:** the session's
**Area:** the tests listed in `tasks/0788/REPLAY.md` ("Chance", "Calendar date"); `Reach.state`'s race in the app (`core/locations.py`)

Between 11 and 21 December 122 of the red results were no fault of the code. Helps every task today, with or without a machine.
1. Go through REPLAY.md's lists. What 0791, 0745b and 0867 mended already is ticked off with proof, not done twice.
2. Each one left: the cause in a sentence, then steady: count, processor time, wait for the thing itself, a fixed date. **Never a looser limit without the reason.**
3. `Reach.state`'s race is a fault in the app: a test that failed before, then the fix.
4. Proof: 30 times in a row beside four busy processes, and still red when the app is made wrong on purpose.

**Done when:** the list with a tick per line · one green `[full run]`, report, queued (`--no-version` if only tests changed).
