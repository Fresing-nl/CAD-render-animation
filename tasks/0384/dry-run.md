# 0384 – dry run with a throw-away repository (steps; not run yet)

**State (30 Nov 2026, evening):** the organization is made as **`Fresing-nl`** (owner); the dry run has **not** been done yet. Below are the
steps; the owner makes the two things only he can make (the organization, the test repository), then a worker chat
(or this one, continued) runs the checks. GitHub's own documentation (docs.github.com) cannot be reached from a Claude
Code on the web session (the host does not resolve), so every "GitHub does …" below is **from memory, not checked** –
the dry run is what proves it.

Organization name used everywhere: **`Fresing-nl`** (`<org>`; one place in code: `fresing_render/core/repo.py` `OWNER`).
If it is renamed later (e.g. to `Fresing` after a trademark claim): change that line, and `Fresing-nl/` / `fresing-nl.github.io` in the prepared branch's docs
(one `sed`, the same three patterns as its commit).

## A. Owner, before (about 10 minutes)

1. ~~Make the organization~~ – done 30 Nov evening: `Fresing-nl` on **Team** (https://github.com/Fresing-nl).
2. github.com → **+** (top right) → **New repository** → owner `smholte`, name `move-test`, **Public**, tick "Add a
   README file" → **Create repository**.
3. Tell the worker chat "move-test is made". The worker attaches it (it asks you to allow that) and adds:
   - `.github/workflows/hello.yml` – one job that prints the repository's name and sleeps 4 minutes
     (`workflow_dispatch` + `push`), and one secret-reading step (`echo ${#MY_SECRET}`: its length, never the value);
   - a release `v0.0.1` with two files: `index.json` (like the app's: a version, a size, a sha256, a full download
     address) and `thing.zip`;
   - a Pages page (`.github/workflows/pages.yml` like ours, one `index.html`).
4. You, once: **move-test** → **Settings** → **Secrets and variables** → **Actions** → **New repository secret** →
   name `MY_SECRET`, any value. **Settings** → **Pages** → Source **GitHub Actions**. Then the worker pushes once;
   `https://smholte.github.io/move-test/` must show the page.

## B. Worker, before the move – write down (in this file, section D)

- workflow id of `hello.yml` (`gh api repos/smholte/move-test/actions/workflows`), the run ids, the release id;
- `curl -sIL https://github.com/smholte/move-test/releases/latest/download/index.json` – the chain of addresses;
- the session's `git remote -v` (a web session clones through its git proxy).
- Start a `hello.yml` run by hand right before the move (it sleeps 4 min: "a run in progress").

## C. The move, and the checks right after (owner clicks, worker checks)

1. Owner: **move-test** → **Settings** → bottom **Danger Zone** → **Transfer** → **Specify an organization or
   username** → `Fresing-nl` → type `smholte/move-test` → **I understand, transfer this repository**.
2. Owner: github.com/organizations/Fresing-nl/settings/installations → **Claude** → **Configure** → Repository access
   **All repositories** → **Save**. (Without it the web sessions cannot push to anything under `Fresing-nl`.)
3. Worker, **in the same session that cloned the old address** (nothing re-cloned) – each yes / no with the output:
   | # | Check | Expected (from memory) |
   | --- | --- | --- |
   | 1 | `git fetch origin` | works (redirect) – but the session's git proxy may allow only the repository *names* the session was started with: **this is the main unknown** |
   | 2 | `git push origin HEAD:refs/heads/dry-run-push` (a small commit) | works (redirect), same proxy question |
   | 3 | `gh api repos/smholte/move-test` | the moved repository (`full_name` `Fresing-nl/move-test`) |
   | 4 | `gh api -X POST repos/smholte/move-test/actions/workflows/hello.yml/dispatches -f ref=main` | POST through a redirect: may fail (the CI tools' `--claim` uses git, not this) |
   | 5 | `curl -sIL https://github.com/smholte/move-test/releases/latest/download/index.json` then the zip from its address, `sha256sum` | 301 → 302 → 200, same bytes |
   | 6 | `python3 -c` with the app's `core/updates.fetch_json` + `download(…, sha256=…)` on the OLD address | works (urllib follows 301/302) |
   | 7 | workflow id of `hello.yml`, old run ids readable | same ids |
   | 8 | the run started before the move | finished normally? its log readable? |
   | 9 | a new push: the workflow runs, `MY_SECRET` has its length | secret moved with the repository |
   | 10 | `https://smholte.github.io/move-test/` | **gone** (404) – Pages does not redirect |
   | 11 | `https://fresing-nl.github.io/move-test/` after the next `pages.yml` run | the page (maybe Settings → Pages → Source **GitHub Actions** must be set again: write down whether it had to be) |
   | 12 | a fresh web session started on `Fresing-nl/move-test` | clones, pushes |
4. **The redirect page:** owner makes `smholte/smholte.github.io` (Public) if it does not exist, Settings → Pages →
   Source **Deploy from a branch** → `main` / root, and adds `move-test/index.html` = `tasks/0384/redirect/index.html`
   with `CAD-render-animation` replaced by `move-test`. Check: `https://smholte.github.io/move-test/` now lands on
   `https://fresing-nl.github.io/move-test/`, and `https://smholte.github.io/house-planner/` still shows House Planner
   (a project site wins over a user-site folder of the same name; the user site must **not** get a custom domain –
   that would move every project site of `smholte` with it).
5. **Never** make a new `smholte/move-test` (it would break every redirect). After the checks the owner deletes
   `Fresing-nl/move-test` (Settings → Danger Zone → Delete) – or keeps it for the custom-domain test below.

## C2. Optional: the custom domain (only if the owner and the lead pick one)

DNS at fresing.nl: `render` CNAME `fresing-nl.github.io`. `Fresing-nl/move-test` → Settings → Pages → Custom domain
`render.fresing.nl` → Save → wait for the check → tick **Enforce HTTPS**. Check: `https://fresing-nl.github.io/move-test/`
redirects to `https://render.fresing.nl/` (from memory: GitHub does that for a project site with a custom domain).
For the real page the prepared branch then changes one line: `PAGES_URL = "https://render.fresing.nl/"` in
`fresing_render/core/repo.py` (+ `NEW` in the redirect page).

## D. Results

C2 (custom domain) skipped: the page stays `fresing-nl.github.io/CAD-render-animation/` for now (owner 1 Dec).

**B – before the move (1 Dec 2026, this session; it cloned `https://github.com/smholte/move-test` through its git proxy)**

| What | Value |
| --- | --- |
| Repository id / node id | 1478553249 / `R_kgDOWCDuoQ` |
| Workflow ids | Hello 436301508, Pages 436301509, Release 436301512 |
| Runs | Hello 46534532980 (success after 4 min), Release 46534532967 (success: made v0.0.1), Pages 46534532904 (failure: Pages not switched on yet – expected) |
| Release v0.0.1 | id 464061840, assets index.json 814866085, thing.zip 814866086 (300,222 bytes) |
| `releases/latest/download/index.json` | 302 → `releases/download/v0.0.1/index.json` → 302 → `release-assets.githubusercontent.com/…` → 200 (a HEAD request to the file host answers 401; GET works) |
| App's own update code (`core/updates.fetch_json` + `download` with size + sha256) on the old address | OK |
| Session push to `smholte/move-test` (proxy) | OK |
| Session API calls not allowed by the proxy | `POST repos/…/pages` (switch Pages on), secrets – the owner clicks those |

**A4 (1 Dec 11:34 UTC):** one push to `site/` → Pages run 46637735208 green, deployment "success" at
`https://smholte.github.io/move-test/`; the owner saw the page ("Published from smholte/move-test …"). The session itself
cannot open `*.github.io` (its network does not allow it). Hello run 46637905932 started by hand at 11:35 UTC with a
25-minute sleep – still running when the owner clicked Transfer.

**C – after the move (1 Dec, ~11:45 UTC; the owner moved `smholte/move-test` to `Fresing-nl`)**

The owner's screen right after: `github.com/Fresing-nl/move-test`, 3 commits, release v0.0.1 "Latest", 2 deployments,
and the About link already changed by GitHub to `fresing-nl.github.io/move-test/`.

| # | Check (this session, cloned at the OLD address, nothing re-cloned) | Result |
| --- | --- | --- |
| 1 | `git fetch origin` | **works** (`From https://github.com/smholte/move-test`) |
| 2 | `git push` a new branch (`dry-run-push`) and to `main` (`72c8c96`) | **works** – GitHub's answer already names `Fresing-nl/move-test` |
| 3 | `gh api repos/smholte/move-test` | **refused by the session's proxy**: GitHub redirects to `repositories/<id>`, which the proxy does not allow ("the repository was renamed or transferred") |
| 3b | `gh api repos/Fresing-nl/move-test` (and plain `curl` to api.github.com) | **refused**: the new name is not attached to this session |
| 3c | attach `Fresing-nl/move-test` to the running session (`add_repo`) | **refused**: two repositories named `move-test` cannot share one session – "start a new session with Fresing-nl/move-test" |
| 4 | `POST …/dispatches` on the old name | **refused** (same proxy rule, writes to `repositories/<id>`) |
| 5 | `curl -L https://github.com/smholte/move-test/releases/latest/download/index.json` | **200 after 3 redirects**: old → `Fresing-nl/move-test/releases/latest/…` → `…/download/v0.0.1/index.json` → file host |
| 6 | the app's own update code (`fetch_json` + `download` with size + sha256) on the OLD address | **OK** – 300,222 bytes, sha256 checked (the zip's address inside index.json is still the old one: redirected too) |
| 7 | workflow ids after the move (new session, `gh api …/actions/workflows`) | **same**: Hello 436301508, Pages 436301509, Release 436301512; old run ids readable under the new name |
| 8 | the Hello run started before the move (46637905932, 25-min sleep) | **cancelled** – a run going during the transfer does not finish |
| 9 | first push to `main` after the move (from this session, old address): Hello 46640153228 | **success**: `repository=Fresing-nl/move-test`, `workflow_ref=Fresing-nl/move-test/.github/workflows/hello.yml@refs/heads/main`, `secret length=9` – **the repository secret moved with it** |
| 10 | `https://smholte.github.io/move-test/` (owner's phone, 13:13) | **404** "There isn't a GitHub Pages site here" – Pages does not redirect |
| 11 | `https://fresing-nl.github.io/move-test/` (Pages run 46640153061, same push) | **the page**, "Published from Fresing-nl/move-test (… after the move)"; Settings → Pages → Source still **GitHub Actions** (nothing to set again); GitHub changed the About link to the new address by itself |
| 12 | a NEW web session started on `Fresing-nl/move-test` (session made by this one) | remote `https://github.com/Fresing-nl/move-test`; push of branch `new-session-test` **works**; `gh api repos/Fresing-nl/move-test` → `Fresing-nl/move-test`; runs and workflows readable |

Not checked: C4 (the redirect page on the user site – needs `smholte/smholte.github.io`; the owner makes it on transfer day,
step 9 of the list) and C2 (no custom domain for now, owner 1 Dec).

**What this changes in the transfer-day list (task file, section 6)**

- **Running worker sessions:** git still works on the old address (fetch, push – step 2's "push your branch now" is safe
  even after the move), but **every GitHub API call fails** (`ci_status.py`, `--claim`, `--wait`, run logs): the old name
  is redirected to `repositories/<id>`, which the sessions' proxy refuses, and the new name cannot be attached to a running
  session (two repositories of the same name). So: **no worker may be in its claim / wait / merge steps at the transfer;
  every running worker pushes its branch and ends; each task continues in a NEW session** ("… and continue task NNNN from
  its branch"), which gets the new address and works fully.
- **Runs going at the transfer are cancelled** (#8): transfer when no run on `main` is going (a release publishes from
  `main`'s run) – check Actions before clicking.
- **Secrets, workflow ids, Pages source and the `github-pages` environment move with the repository** (#7, #9, #11): step 8
  of the list is a look, not work. Step 7 is just the first Pages run (the new address is live as soon as Pages runs
  once – the prepared branch's merge does that).
- **Old installs:** the old release address leads through to the file and the app's own update code downloads and checks
  it (#5, #6) – no change needed in installed apps.
- Clean-up for the owner (0385 or now): delete the test repository (`Fresing-nl/move-test` → Settings → Danger Zone →
  Delete) – it holds the branches `dry-run-push` and `new-session-test`, nothing else.
