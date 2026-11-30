# 0384 – Move to the GitHub organization: prepare (findings, a ready branch, the transfer-day list)

**Who:** worker · **Status:** open – can start (findings + a prepared branch, every push `[skip ci]`; **nothing merges before the transfer**) · **Branch:** `task/0384-github-org-move`
**Started by:** lead, 30 Nov 2026 (owner 30 Nov 11:0x: GitHub organization on Team – 60 jobs of its own; House Planner's runs share the account's 40 today) · **Model:** Opus · effort Medium
**Area:** findings in this file; a branch that changes every address of this repository (code, installer, workflows, site, docs, CLAUDE.md) – kept unmerged until transfer day; `tasks/0384/` for the dry-run notes.
**Not:** `tests/data/` (pinned copies of other repositories – never edit them); other repositories' addresses (`house-scene-format`, `toolbox-format`, `house-planner`, `lead-post`, `fresing-render-vessel`, `fresing-assets-src`) – list them, change only the ones the owner's answers move; the lead post.

## Why

The owner moves this repository from his own account `smholte` into a GitHub organization (planned name **`Fresing`**
– he makes it; until then write `<org>` and keep the name in one place in your notes) on the **Team** plan: 60 jobs at
once of its own, no sharing with House Planner. His `smholte` account stays the owner of the organization; the lead post
and House Planner stay on `smholte`. Today ~26 worker sessions run against this repository, the version claim merges one
task at a time, and installed apps check GitHub for updates – so the move must be planned to break nothing that is
running or installed.

What GitHub does on a transfer (check each against GitHub's docs and say so): git clone / fetch / push and web links
to the old repository address are **redirected**; release downloads and the API too; **GitHub Pages is not** –
`smholte.github.io/CAD-render-animation/` stops; a new repository with the old name under `smholte` would **break** every
redirect (never make one); Actions secrets, settings and workflow ids – what moves, what must be set again.

## Do

1. **Every place that names this repository** – `git grep -n -i -E 'smholte|CAD-render-animation|cad-render-animation'`
   outside `tests/data/`, `tasks/`, `CHANGELOG.md`: one table – file, line, what it is (update check `core/updates.py`
   `REPO` ~29 and its `DEFAULT_INDEX_URL` / the `github.com/<repo>` test ~409; installer `-UpdateUrl` text ~28 and the
   uninstall entry's `URLInfoAbout` / `HelpLink` ~491; `core/installed_apps.py`; the guide / photos / company-use links in
   `learning.py`, `ui.py`, `core/about.py`; `tools/ci_status.py`, `ci_precheck.py`, `ci_usage.py` (lower-case
   `smholte/cad-render-animation`); workflows (`pages.yml`, `assets-release.yml`, the run-by-hand dispatch); site
   (`site/`, `tools/build_site.py`, `tests/test_site.py`); README, SECURITY, CONTRIBUTING, issue template, docs,
   CLAUDE.md (start prompts, release link ~1241, the landing page ~784)) – and for each: **must change on transfer day /
   the redirect covers it / leave (history)**.
2. **Old installs:** an app installed today checks `github.com/smholte/CAD-render-animation/releases/latest/download/
   index.json`. Show (with GitHub's docs and the dry run, point 4) that it keeps finding new releases after the move,
   including the download of the zip and its checksum; if not, what an old app needs. The test in `updates.py` ~409
   that compares the address with `REPO` must accept both the old and the new address.
3. **The landing page:** the new address is `<org>.github.io/CAD-render-animation/` (Pages does not redirect). Plan the
   old address: a small redirect page in the owner's user site (`smholte/smholte.github.io`,
   `CAD-render-animation/index.html` with a meta refresh + link) – say whether that works once the project site is gone,
   and what he must click. Note the owner's open choice "fresing.nl subdomains": a custom domain (e.g.
   `render.fresing.nl`) would make the page's address independent of any account – the lead asks him; the branch works
   for either.
4. **A dry run with a throw-away repository** (the owner makes `smholte/move-test` with one workflow, one release and
   Pages, and moves it to `<org>` when you say): before and after the move – does a running Claude Code on the web
   session that cloned the old address still fetch and **push**; does the release download redirect; does `gh api` on
   the old name redirect; do the workflow ids stay; what happens to a run in progress. Notes in
   `tasks/0384/dry-run.md`. If the owner has not made the organization yet, write the steps and stop here – ask him in
   the report's open points.
5. **The prepared branch** (`[skip ci]` on every push): every "must change" place from point 1 moved to the new
   address, with **one** constant per kind where the code allows (`REPO`, the Pages address), the CI tools reading
   `GITHUB_REPOSITORY` first. Kept up to date with `main` until transfer day (merge `main` in, `[skip ci]`).
6. **The transfer-day list** (in this file, numbered, each step with who does it – owner / lead / worker – and how to
   check it): before (no version claim held, how many sessions may still run, what the owner tells them); the transfer
   (GitHub > Settings > Transfer, to `<org>`); right after (Claude's GitHub app on the organization with "All
   repositories"; the Claude Code on the web environment "CAD-render-animation" – what must be pointed at the new
   address; Pages switched on, Actions secrets / variables / environments set again, the Team plan's job limit seen in
   a run); the prepared branch merged with its own full run and release (so installed apps meet the new address); the
   lead post line for the other leads (House Planner, ToolBox – do they pin this repository's files?); the owner's PC:
   one Update now. Then **0385** (clean-up: old notes, the redirect page, anything left).
7. **Other repositories:** list every other repository this one names, and which of them the owner's answers move with
   it (the lead fills `Owner's answers` below before transfer day; today's answer: lead post and House Planner stay).

**Owner's answers (lead fills in):** organization name: `Fresing` planned, **not made yet (30 Nov 13:2x)** ·
**repositories that move (owner 30 Nov 13:4x): this one, `toolbox-format` + `ToolBox`, `house-scene-format`,
`fresing-render-vessel`** – the lead post and House Planner (`house-planner`, `house-planner-dev`) stay on `smholte`.
The two formats are pinned by other projects (House Planner, ToolBox): list for each where this repository pins them
(`tests/data/` copies keep their old address – they are history) and what the move means for those projects; the
Fresing lead coordinates the other leads · custom domain for the page: **the owner decides with the Fresing lead**
(lead post, 30 Nov) – the branch must work for either · transfer day: open (when the claim queue is short).

## Done when

- [ ] Points 1–7 in this file's report, the branch prepared and pushed (`[skip ci]` only – no test run starts)
- [ ] The dry run done, or its steps written and the owner asked (open points)
- [ ] Nothing merged to `main` except this task file and `tasks/0384/` (`[skip ci]`)
- [ ] Report filled in with an **"Owner's to-do"** list (what he clicks, in order) and the open questions

**Running beside it:** about 26 worker sessions, one merge at a time via `tasks/MERGING.md`. This task changes no file
they hold **on `main`**; the prepared branch touches many shared files, so it is brought up to date with `main` again
on transfer day, not merged before. Never push to `main` beyond `tasks/`.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured:**

**Runs:** none (`[skip ci]`)

**Owner's to-do:**

**Open points:**
