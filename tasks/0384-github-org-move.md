# 0384 – Move to the GitHub organization: prepare (findings, a ready branch, the transfer-day list)

**Who:** worker · **Status:** done – prepared 30 Nov; **steps 10–11 done 1 Dec: merged and released as 0.2.311 from `Fresing-nl`** (results at the end of this file). **Organization made 30 Nov evening as `Fresing-nl`** – the branch and `tasks/0384/` get the new name (lead's paste line); the dry run waits for `smholte/move-test` · **Branch:** `task/0384-github-org-move`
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

**Owner's answers (lead fills in):** organization name: **`Fresing-nl`** – made by the owner 30 Nov evening (https://github.com/Fresing-nl; `Fresing` was taken by another user account – the owner may claim it later on the trademark, so keep the name in one place where the code allows, `core/repo.py` `OWNER`); it belongs to the business Fresing (KvK), **Team** plan, 1 seat; Pages address `https://fresing-nl.github.io/CAD-render-animation/` until a custom domain is chosen; `smholte/Fresing` (brand repository) is a different thing and keeps its name ·
**repositories that move (owner 30 Nov 13:4x): this one, `toolbox-format` + `ToolBox`, `house-scene-format`,
`fresing-render-vessel`** – the lead post and House Planner (`house-planner`, `house-planner-dev`) stay on `smholte`.
The two formats are pinned by other projects (House Planner, ToolBox): list for each where this repository pins them
(`tests/data/` copies keep their old address – they are history) and what the move means for those projects; the
Fresing lead coordinates the other leads · landing page: **`https://fresing-nl.github.io/CAD-render-animation/` for now (owner 1 Dec 00:12)** – no custom
domain on transfer day, dry run C2 is skipped; `render.fresing.nl` stays possible later (`PAGES_URL` in
`core/repo.py` + one CNAME) · transfer day: open (when the claim queue is short).

## Done when

- [x] Points 1–7 in this file's report, the branch prepared and pushed (`[skip ci]` only – no test run starts)
- [x] The dry run done, or its steps written and the owner asked (open points)
- [x] Nothing merged to `main` except this task file and `tasks/0384/` (`[skip ci]`)
- [x] Report filled in with an **"Owner's to-do"** list (what he clicks, in order) and the open questions

**Running beside it:** about 26 worker sessions, one merge at a time via `tasks/MERGING.md`. This task changes no file
they hold **on `main`**; the prepared branch touches many shared files, so it is brought up to date with `main` again
on transfer day, not merged before. Never push to `main` beyond `tasks/`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 30 Nov 2026.

**What changed:**
- **Prepared branch `task/0384-github-org-move`** (commit 68cf25e, `[skip ci]`, **unmerged** – merge only on transfer
  day): 45 files. One place for the address: new `fresing_render/core/repo.py` – `OWNER = "Fresing-nl"`, `REPO`,
  `OLD_REPOS = ("smholte/CAD-render-animation",)`, `REPO_URL`, `PAGES_URL` (`https://fresing-nl.github.io/CAD-render-animation/`;
  a custom domain = this one line), `DOCS_URL`, `is_ours(url)`. `core/updates.py`, `installed_apps.py`, `toolbox.py`,
  `about.py`, `blender/learning.py`, `blender/ui.py` take their addresses from it; the tools (`ci_precheck`,
  `ci_status`, `ci_usage`, `build_site`, `make_site_projects`, `make_test_stress`, `assets_check`,
  `site_projects/fetch`) read **`GITHUB_REPOSITORY` first**, then `repo.REPO`. `updates.release_page` treats the old
  and the new address as ours (`is_ours`); `assets_check` accepts an assets pin written with the old address. The
  rest (installer `.ps1`, `ci_windows_install.ps1`, workflows' comments, README, SECURITY, CONTRIBUTING, issue form,
  docs incl. both byte copies in `fresing_render/licenses/`, site files, render kit, CLAUDE.md) by text:
  `smholte/CAD-render-animation` → `Fresing-nl/…`, `smholte.github.io/CAD-render-animation` → `fresing-nl.github.io/…`,
  and the repositories that move with it (`house-scene-format`, `toolbox-format`, `fresing-render-vessel`).
  New tests: `test_release_page_for_the_old_and_new_address`, `test_a_pin_from_before_the_move_is_good`.
- **On `main`** (this push, `[skip ci]`, `tasks/` only): this report, `tasks/0384/dry-run.md` (the dry run's steps),
  `tasks/0384/redirect/index.html` (the old landing-page address → the new one, sub-pages kept).
- `TASKS.md` **not** touched (the owner's permission named only the task file and `tasks/0384/`): the lead sets 0384
  to done there.

### 1. Every place that names this repository (outside `tests/data/`, `tasks/`, `CHANGELOG.md`, `TASKS.md`)

**Must change on transfer day** = what a user, a test or a tool sees and that the redirect does not cover or that
should not lean on it for ever; **redirect covers it** = still works after the move unchanged, changed on the branch
anyway so nothing leans on a redirect; **leave** = stays (another owner, or history). All "must" and "redirect" rows
are changed on the prepared branch.

| File : line (on `main`) | What it is | Kind |
| --- | --- | --- |
| `fresing_render/core/updates.py:29-31, 409` | `REPO`, `DEFAULT_INDEX_URL`, `RELEASES_PAGE`, `release_page`'s address test | redirect covers it (old apps); must change so new apps use the new address – now from `core/repo.py`; the test accepts both |
| `fresing_render/core/installed_apps.py:17-18` | Installed apps entry: `URLInfoAbout` / `HelpLink` (written at every start) | `HelpLink` **must** (Pages); `URLInfoAbout` redirect |
| `installer/Install-FresingRender.ps1:28, 491-492` | `-UpdateUrl` help text; the same two registry values at install | must (Pages) / redirect |
| `fresing_render/core/toolbox.py:46` | `HOMEPAGE` in the toolbox entry | **must** (Pages) |
| `fresing_render/core/about.py:17`, `blender/learning.py:19`, `blender/ui.py:38` | company-use, guide and 360°-photos links | redirect |
| `tools/ci_precheck.py:72`, `ci_status.py:44`, `ci_usage.py:32` | API calls of the CI tools (`smholte/cad-render-animation`) | redirect for GET (POST unchecked: dry run C3 #4); `GITHUB_REPOSITORY` first on the branch |
| `tools/build_site.py:1, 56`, `make_site_projects.py:58`, `make_test_stress.py:27`, `assets_check.py:41, 70`, `site_projects/fetch.py:20`, `site_projects/iea15.py:456` | release downloads / API of the site kit, stress model, assets pack | redirect; branch reads `GITHUB_REPOSITORY` |
| `tools/ci_windows_install.ps1:417` | default update-test address | redirect |
| `.github/workflows/pages.yml:3` | comment with the page address | must (text) |
| `.github/workflows/assets-release.yml:4, 90` | clones `smholte/fresing-assets-src` (deploy key) | **leave** – that repository is not on the owner's list (open point) |
| `.github/ISSUE_TEMPLATE/config.yml:4`, `SECURITY.md:5, 12`, `CONTRIBUTING.md:7` | security advisory / issues / releases links | redirect |
| `README.md:3, 16` | test badge; **website link** | badge redirect; website **must** |
| `docs/UPDATES.md:31`, `COMPANY-USE.md:115, 166` (+ byte copy in `fresing_render/licenses/`), `USER-GUIDE.md:77`, `ASSETS-RELEASE.md:22, 31`, `OUTPUT-FORMATS.md:22`, `tools/inventor/README.md:21` | addresses in the documents | redirect (texts changed) |
| `THIRD-PARTY-NOTICES.md:72, 76, 91, 101` (+ byte copy) | `house-scene-format`, `toolbox-format` | moves with it (owner's answer) |
| `core/house_hash.py:2`, `house_scene.py:3`, `house_snow.py:1`, `outputs.py:10`, `tbf/__init__.py:2`, `toolbox.py:3` | docstrings naming the two formats | moves with it (text) |
| `site/CREDITS.md:3`, `site/render_kit/README.txt:4` | page address | must (text) |
| `site/media/media.json:124`, `site/render_kit/placeholders.ini:19-49` | "made with" links | redirect |
| `tests/test_site.py:37`, `tests/test_assets_check.py:369` | expected download addresses | must (now from `build_site.REPO` / `ac.REPO`) |
| `CLAUDE.md:44, 62, 262, 784, 849, 1061, 1241, 1808` (+ 1053 format) | start sentences, layout, page address, release link, `gh api` example, vessel and format repositories | must (the lead's start sentences!) |
| `CLAUDE.md:79` lead post, `:1052` house-planner-dev; `toolbox.py:181-182`, `site/tools.json:5`, `tests/test_site.py:288, 667-672` House Planner / viewer pages | other repositories that stay on `smholte` | **leave** |
| `tests/data/**`, `tasks/**`, `CHANGELOG.md`, `TASKS.md` | pinned copies, history | **leave** |

`tools/release_tools.py` already takes `GITHUB_REPOSITORY` – a release made after the move writes the new
address into `index.json` by itself.

### 2. Old installs (from the code; GitHub's behaviour from memory – docs.github.com is blocked here, the dry run proves it)

An installed app reads `https://github.com/smholte/CAD-render-animation/releases/latest/download/index.json`
(`DEFAULT_INDEX_URL`, or the same address in `fresing_update.json` when installed with `-UpdateUrl`). After the move
GitHub answers that with a redirect to the new repository, which redirects to the newest release's file; Python's
`urllib.request.urlopen` (`core/updates._open`) follows 301/302 by itself, and nothing in `updates.py` checks the
host. `changelog.json` is fetched next to the old address (`sibling_url`) – redirected the same way. The zip's
address comes from `index.json`: releases made after the merge write the **new** address (`release_tools.py` uses
`GITHUB_REPOSITORY`), releases made before keep the old one – both reach the file. Size and sha256 are checked on the
bytes, so a redirect cannot change the result. **So old apps keep updating without a change, as long as nobody ever
makes a new `smholte/CAD-render-animation`.** Proof needed: dry run C3 #5–#6, and on transfer day the owner's own
"Update now" on a PC still on the old address (transfer-day list step 14). `release_page` now accepts both
addresses (test added).

### 3. The landing page

New address `https://fresing-nl.github.io/CAD-render-animation/` (Pages lower-cases the organization). The old address
stops at the transfer. Plan: the owner's **user site** `smholte/smholte.github.io` (make it if it does not exist)
serves `CAD-render-animation/index.html` = `tasks/0384/redirect/index.html` (meta refresh + script that keeps the
sub-page, e.g. `/install/`, + a plain link) and the same file as its root `404.html` for the sub-pages. A user-site
folder is served once no project site of that name exists (from memory; checked in dry run C4 with `move-test`, also
that `smholte.github.io/house-planner/` keeps working). The user site must get **no** custom domain (it would carry
every `smholte` project site with it). **Custom domain** (open choice, owner + lead): `render.fresing.nl` would make the
address independent of any account; the branch then changes one line, `PAGES_URL` in `core/repo.py`, plus the domain
in Settings → Pages and one DNS CNAME (`render` → `fresing-nl.github.io`); dry run C2 has the steps. Either way the
branch works.

### 4. Dry run

**Done 1 Dec 2026** with `smholte/move-test` → `Fresing-nl/move-test` (results: `tasks/0384/dry-run.md` section D). git
clone / fetch / push, release downloads (also through the app's own update code with size + sha256), workflow ids,
repository secrets and the Pages source all carry over; the old Pages address is a 404 and the new one works after one
Pages run. **Two findings change the transfer-day list:** (1) a run going during the transfer is **cancelled**; (2) a
worker session that is running at the transfer can still fetch / push, but **every GitHub API call fails** (old name →
`repositories/<id>`, refused by the session proxy; the new name cannot be attached to a running session) – so no
worker may hold or wait on the claim at the transfer, and every task continues in a new session afterwards.

### 5. The prepared branch

`task/0384-github-org-move`, one commit on `main` 5ee3c79. Local tests of every touched area: `test_site`,
`test_about`, `test_installed_apps`, `test_ci_tools`, `test_updates`, `test_user_guide`, `test_toolbox`,
`test_assets_check`, `test_learning`, `test_house_scene` – **401 passed**; `ci_precheck.py` OK; no GitHub run (`[skip
ci]`, checked: 0 runs on the branch). **Keep it current:** on transfer day (not before – it touches shared files) a
worker merges `main` in (conflicts are only address lines; then `git grep -n -i smholte -- . ':!tests/data/'
':!tasks/' ':!CHANGELOG.md' ':!TASKS.md'` must list only the "leave" rows above), runs it with `[full run]` and
releases it the normal way.

Renamed to Fresing-nl (30 Nov evening, branch commit 0d0e296), 402 tests passed (the same 10 files + a new test that the
installer's fixed addresses equal `core/repo.py`); `python3 -I tools/ci_precheck.py` OK. Found and fixed: my first
rename had also turned the two "old address" tests' `smholte/` into the new address – they test `smholte/` again.

### 6. The transfer-day list

**Before**
1. **Lead:** pick a quiet moment: `python3 tools/ci_status.py --claimed` shows no claim, no task's catch-up running.
   Give no new start sentences from the day before. Check: `--claimed` empty.
2. **Owner:** tells every session still running: "Push your branch now and end; continue in a new session after the
   move." (Dry run: after the move a running session can still push, but `ci_status.py`, the claim and every other GitHub
   API call fail, and it cannot be given the new name.) No session may hold the claim or wait on a run. Check (lead):
   `--claimed` empty, every running task's branch pushed in the last hour (`git for-each-ref --sort=-committerdate
   refs/remotes/origin`).
3. **Owner:** the organization `Fresing-nl` exists on **Team** (made 30 Nov), and the dry run (`tasks/0384/dry-run.md`) is done and
   green. Check: section D of the dry run filled in.

**The transfer**
4. **Owner:** first github.com/smholte/CAD-render-animation/actions – no run going (a run going during the
   transfer is cancelled; dry run #8). Then github.com/smholte/CAD-render-animation → **Settings** → bottom **Danger Zone** → **Transfer** →
   `Fresing-nl` → type the name → **I understand, transfer this repository**. Then the same for `house-scene-format`,
   `toolbox-format`, `ToolBox`, `fresing-render-vessel` (one at a time). Check: github.com/smholte/CAD-render-animation
   opens github.com/Fresing-nl/CAD-render-animation. **Never make a new repository with an old name under `smholte`.**

**Right after**
5. **Owner:** github.com/organizations/Fresing-nl/settings/installations → **Claude** → **Configure** → **All
   repositories** → **Save**. Check: a new web session on `Fresing-nl/CAD-render-animation` can push its branch.
6. **Owner:** claude.ai/code → environment **"CAD-render-animation"** → its repository: pick `Fresing-nl/CAD-render-animation`
   (and the private vessel / format repositories where an environment names them); network list unchanged
   (`download.blender.org`). Check: a new session's `git remote -v` names `Fresing/…`, `tools/web_setup.sh` ends "ready".
7. **Owner:** repository → **Settings** → **Pages** → Source **GitHub Actions** (if it is not still set); then
   **Actions** → **Landing page** → **Run workflow**. Check: https://fresing-nl.github.io/CAD-render-animation/ shows the page.
8. **Owner:** **Settings** → **Secrets and variables** → **Actions**: `ASSETS_SRC_DEPLOY_KEY` still listed (repository
   secrets should move with it – dry run C3 #9); if not, add it again (`docs/ASSETS-RELEASE.md` step 3). **Settings** →
   **Environments**: `github-pages` there. Organization → **Settings** → **Actions** → **General**: allow all actions
   (like today) and "Read and write permissions" for the workflow token if the release jobs need it (today's setting on
   the repository).
9. **Owner:** user site `smholte/smholte.github.io`: add `CAD-render-animation/index.html` and `404.html` from
   `tasks/0384/redirect/index.html` (the lead can give the two files ready to upload). Check:
   https://smholte.github.io/CAD-render-animation/install/ lands on the new install page.
10. **Worker** (Opus · Medium, start sentence from the lead): merges `main` into `task/0384-github-org-move`, renames
    nothing else, pushes `[full run]`, claims a version, catch-up, fast-forward, release – the normal path. Check: the
    release `v0.2.NN` on `github.com/Fresing-nl/CAD-render-animation/releases`, its `index.json` names `Fresing/…`, the run's
    precheck "Width" line shows the organization's own slots (60 on Team – compare `ci_usage.py` after a few runs; the
    precheck's 40-job assumption, `ci_precheck.share`, is a follow-up for 0385).
11. **Worker** (same): `curl -sIL https://github.com/smholte/CAD-render-animation/releases/latest/download/index.json`
    ends in 200 with the new version; the zip from it has the listed sha256. Write it in this file.
12. **Lead:** a line in the lead post to the House Planner and ToolBox leads: the formats are now
    `Fresing-nl/house-scene-format` and `Fresing-nl/toolbox-format` (tags unchanged; their old addresses redirect; they
    should update any pin that names the address – their repositories are not readable from here, so the lead asks
    them); the Fresing Render page moved. Also tell the House Planner lead that `smholte.github.io/house-planner/`
    must keep working (the user-site change of step 9 must not touch it).
13. **Lead:** CLAUDE.md is changed by the branch; the lead's own progress note and start sentences use
    `github.com/Fresing-nl/CAD-render-animation` from now on.
14. **Owner, on his PC:** open Fresing Render (still the old version, old address) → **Update available** → **Update
    now**. Check: it installs the new version; Fresing > About shows it. This proves step 11 on Windows.
15. Then **0385** (clean-up: the redirect page's lifetime, old notes, the precheck's job-slot numbers, anything left).

### 7. Other repositories this one names

| Repository | Where named | Moves? | What the move means |
| --- | --- | --- | --- |
| `house-scene-format` | code docstrings, docs, THIRD-PARTY-NOTICES, CLAUDE.md; pinned copy `tests/data/house/hsf-v1.0.1` | **yes** | the pin is offline (hash checks in `test_house_pinned.py`, no download): nothing breaks; texts changed on the branch; House Planner pins it too – the lead asks its lead |
| `toolbox-format` | `core/tbf`, `core/toolbox.py`, THIRD-PARTY-NOTICES; pinned copy `tests/data/toolbox/tbf-v0.1.1` | **yes** | same – `test_toolbox_pinned.py` is offline; the ToolBox / House Planner leads asked |
| `ToolBox` | not named in this repository | **yes** | nothing here |
| `fresing-render-vessel` | CLAUDE.md | **yes** | its `kit.json` / workflow may name `smholte/CAD-render-animation` – not readable by this task (private, no "Private vessel: yes"): the lead checks it with its own access |
| `fresing-assets-src` | `assets-release.yml:90`, `docs/ASSETS-RELEASE.md` | **not on the list** | stays reachable by its deploy key; open point |
| `lead-post`, `house-planner`, `house-planner-dev` | CLAUDE.md, site tools, toolbox entry | no (stay) | `smholte.github.io/house-planner/` unchanged |
| `smholte.github.io` (user site) | – (new) | no | hosts the redirect page |

**Tested and measured:** 401 local tests of the touched areas passed on the branch; `ci_precheck.py` OK; 0 GitHub runs
(checked). Nothing about GitHub's transfer behaviour is measured yet: docs.github.com does not resolve from this
session, so points 2–4 are from memory and the code, to be proven by the dry run.

**Runs:** none (`[skip ci]`)

**Owner's to-do:**
1. ~~Make the organization~~ – done 30 Nov evening as `Fresing-nl` (a later rename to `Fresing` = `OWNER` in
   `core/repo.py` + the same text rename on the branch).
2. Make `smholte/move-test` (Public, with a README) and say "move-test is made" in a worker chat on this task
   (`… and continue task 0384`): it runs `tasks/0384/dry-run.md` with you (you click Transfer and the Claude app
   access when it says so).
3. Decide with the lead: custom domain for the page (`render.fresing.nl`) – yes or no.
4. Say whether `fresing-assets-src` moves too.
5. Transfer day: follow the list above (the lead says when).

**Open points:**
- Dry run not done (organization not made) – it decides above all whether running web sessions survive the rename
  (git proxy) and whether POSTs to the old API address work.
- `fresing-assets-src`: moves or stays? (The workflow clones it by `smholte/…`; a move needs one line there.)
- Custom domain: owner + lead; the branch needs only `PAGES_URL`.
- House Planner / ToolBox / the private vessel kit: do they pin an address of this repository or the formats? Not
  readable from here – the lead asks their leads / checks the private repository.
- The precheck's share of job slots (`ci_precheck.share`: 40, reserve 16 / 6) assumes the personal account's 40 –
  with Team's 60 for the organization alone it can be raised (0385, after measuring).
- `TASKS.md` still says "open – can start" for 0384: the lead sets it to done (the owner's permission covered only
  the task file and `tasks/0384/`).

---

## Transfer day – steps 10 and 11 (worker, Claude Code on the web, 1 Dec 2026)

**Step 10 – merged and released: [v0.2.311](https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.311)**
(`main` = 49c4f10, checked after the push).
- `main` merged into `task/0384-github-org-move` (31091bf). 9 files conflicted, all address lines (the two format
  repositories' docstrings, THIRD-PARTY-NOTICES / COMPANY-USE + their byte copies, `toolbox.py`): settled by taking
  `main`'s text and moving `smholte/…` to `Fresing-nl/…`; `toolbox.py` `HOMEPAGE` from `core/repo.py` again. One new
  file from `main` named the old address: `core/assets_install.py` (the listing example and `pin_for`'s default) – now
  `core/repo.REPO`. `core/tbf/names.py` keeps `smholte/ToolBox` in a comment: it must stay byte-identical to the pinned
  tag (`test_toolbox_pinned.py`). After the merge `git grep -i smholte` (outside `tests/data/`, `tasks/`, CHANGELOG,
  TASKS.md) lists only the "leave" rows: the lead post, House Planner, `fresing-assets-src`, `OLD_REPOS` and the
  old-address tests.
- Local: 459 tests of the touched areas passed (site, about, installed apps, CI tools, updates, guide, toolbox +
  pinned, assets check / install, learning, house scene); `ci_precheck.py` OK.
- **Runs: 2 + the release.** `[full run]` 46745950306 green (94 min from start to end – runners scarce, see below);
  claim 0.2.311 at 23:45 (Amsterdam); merge of `main` (task files only) + version → run 46763205936 ran as **docs**
  (35 min, mostly waiting for a runner), green; fast-forward; run 46769012236 on `main` = **reuse**: Publish, "an
  installed old version updates itself from the release" (Windows), Offer to the apps and the Landing page all green.
  Claim freed right after the fast-forward (held 36 min).
- The release's `index.json` names `https://github.com/Fresing-nl/CAD-render-animation/releases/download/v0.2.311/…`.

**Step 11 – the old release address (measured from this session, 1 Dec ~23:25 UTC):**
- `https://github.com/smholte/CAD-render-animation/releases/latest/download/index.json` (GET): **301** → `Fresing-nl/…/
  latest/download/index.json` → **302** → `…/download/v0.2.311/index.json` → **302** → GitHub's asset store → **200**;
  the file says version **0.2.311**, `archive_size` 73,245,266, sha256 `f28d5b90…e4f5b5`. (A HEAD request ends in 401 at
  the asset store – the app never sends one; its `urlopen` is a GET.)
- The zip from the listed address: 73,245,266 bytes, sha256 equal to the listing. The same zip through the **old**
  address (`smholte/…/download/v0.2.311/…zip`): 200, same sha256. `changelog.json` through the old address: 200, has
  0.2.311.
- The app's own update code (`core/updates.check` + `download` with size and sha256) given the old address as
  installed 0.2.310: state **available 0.2.311**, 1 What's-new entry, download checked OK. (The check and download
  code is the same as in 0.2.310; only `release_page` is new.)
- So installed apps on the old address keep finding updates. The owner's "Update now" on his PC (step 14) proves it on
  Windows.

**Found on the way (for the lead / 0385):**
- **The organization ran far fewer jobs at once than Team's 60.** In this repository at most **16** jobs ran at the same
  moment between 21:00 and 23:30 UTC, and `ci_usage.py` shows 10–11 running with 56–58 waiting at 21:55–22:01; jobs of
  full runs waited 44 min (median) to 120 min for a runner. That looks like the Free plan's 20-job limit (shared with
  the other moved repositories), not Team – an expectation, not checked (this session cannot read the organization's
  plan). Owner: github.com/organizations/Fresing-nl/settings/billing → check the plan says **Team**. Until then
  `ci_precheck.share`'s 40 is too high for the organization.
- `tests/test_site.py` uses `https://smholte.github.io/viewer/` as a sample tool link (a test fixture only, nothing on
  the page). `Fresing-viewer` moved too (six repositories): if its page was `smholte.github.io/viewer/`, the user
  site's `404.html` does not forward it (its `MOVED` list has only `CAD-render-animation` and `toolbox-format`).
- The landing page's new and old addresses could not be opened from here (`*.github.io` is blocked by this session's
  proxy); the Pages job itself is green. Owner: open https://fresing-nl.github.io/CAD-render-animation/ – it should say
  0.2.311.
- The branch `task/0384-github-org-move` is merged and can be deleted on github.com.

