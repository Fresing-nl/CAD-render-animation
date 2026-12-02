# 0470 – CI: use the organization's 60 job slots (GitHub Team)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0470-ci-team-60-slots`
**Started by:** lead, 2 Dec 2026 00:4x (status check: runs held at 6–8 jobs at once while ~40 slots stood empty) ·
**Model:** Sonnet · effort Medium
**Area:** `tools/ci_precheck.py` (`SLOTS` ~761 and its comment, the module text ~41–44, `WIP_MAX` / the reserves only
if 60 needs it), `tools/ci_helper.py` (only its wording), the CI tools' tests, every text that says "40 slots" / "GitHub
Pro" for this repository's runs (CLAUDE.md, `docs/`, `tools/`).
**Not:** any app code; `.github/workflows/` unless a 40 there means the same thing; `tasks/MERGING.md`.

## Why

Since 1 Dec the repository is in the organization `Fresing-nl` on **GitHub Team: 60 jobs at once for the organization**
(Free 20, Pro 40). The precheck still budgets for the owner's old personal account: `SLOTS = 40  # GitHub Pro`. At the
lead's check (2 Dec 00:4x) six runs used 17 jobs and 46 waited; their "Width:" lines said 6–8 jobs at once and "18 of
40 slots free". A full run (~32 jobs) at width 6 takes hours. House Planner's runs stay on the owner's personal account
and no longer share these slots.

## Do

1. **`SLOTS = 60`**, comment: GitHub Team, organization `Fresing-nl` since 1 Dec 2026 (Free 20, Pro 40, Team 60).
   Check that the width formula (`(SLOTS - reserve) // runs`, `WIP_MIN`, `WIP_MAX`, the claim / idle reserves) fills the
   slots with 1, 3, 6 and 10 work-in-progress runs and keeps the merge path first; change `WIP_MAX` or a reserve only
   if needed and say why in the report (a table: runs → width before / after).
2. **Other repositories in `Fresing-nl`** (ToolBox, toolbox-format, house-scene-format, fresing-render-vessel) now share
   the 60. The helper counts only this repository's running jobs – say in the report whether that matters (they run
   few, short jobs) and put one line about it in CLAUDE.md next to the slots rule.
3. **Texts:** `grep -rn -E '40 (jobs|slots)|GitHub Pro|of 40' CLAUDE.md docs tools .github` → Team / 60 where it means
   this repository's runs (history lines stay).
4. **Tests:** update the CI tools' tests that name 40; add one for the widths with `SLOTS = 60`.
5. **After the merge:** two later runs' precheck "Width:" lines in the report (`python3 tools/ci_status.py --run <id>
   --log precheck | grep -i width`).

## Done when

- [ ] Points 1–5 done, or a report line saying why not
- [ ] Tests of your area locally; **one `[full run]`** green; version claim (or merged without a version if CLAUDE.md
      says so for tools-only changes, as 0466 was); merged; report filled in

## Report (filled in by the chat that did the task)

**Done (2 Dec 2026).** `ci_precheck.SLOTS` 40 -> 60 (comment: GitHub Team, organization Fresing-nl since 1 Dec). The width formula
`(SLOTS - reserve) // runs`, clamped to 2 ... 24, fills the slots as it is: no change to `WIP_MAX` or the reserves.

| work-in-progress runs | width before (idle / claim held) | width now |
| --- | --- | --- |
| 1 | 24 / 24 | 24 / 24 |
| 3 | 11 / 8 | 18 / 14 |
| 6 | 5 / 4 | 9 / 7 |
| 10 | 3 / 2 | 5 / 4 |

The merge path still runs every job at once. Other `Fresing-nl` repositories share the 60; the helper counts only this repository's
jobs. They run few short jobs, so the reserve (6 / 16) covers them – one line in CLAUDE.md says so. Texts changed in CLAUDE.md and
`tools/ci_usage.py` (history lines stay). Tests: the helper sweep tests pin `SLOTS = 40` (their numbers were written for 40, an autouse
fixture); new `test_widths_with_the_organizations_60_slots`; `test_ci_tools.py` 128 passed locally.
Runs: one `[full run]` (46773751500): red once on `test_update_reuse.py[weldment]` (decal count 4 != 2; passes locally, code untouched
by this task – looks flaky, to watch), the failed job re-run green. Point 5 (two later "Width:" lines) is open: the lead can read them
from the next runs' prechecks.

**Merged (2 Dec 2026 ~17:50).** No version raised. Fast-forwarded `main` to 83bb2868 after merging `main` (110 commits; none touched
this task's files) – the last merges only brought task files, so no catch-up run started; `main`'s own full run (46934849778) tests it.
The claim took ~14 h to get (0424, 0461, 0469, 0397 went first). Point 5 (Width lines under 60 slots): not measurable yet – a branch
run reads the precheck of ITS checkout, so only runs of branches that merged `main` after 83bb2868 show the new width. Seen before the
change (run 46933766621, 17:33): "work in progress: 4 jobs at once ... 18 of 40 slots free". The lead can read the first two lines
with "60" from `python3 tools/ci_status.py --run <id> --log precheck | grep -i width`.
