# Updates: how a new version reaches the PCs

Since 0.2.16 the app updates itself (task 0020). Nobody uploads anything by hand: a version bump
merged into `main` is published by GitHub, and every installed app offers it at its next start.

## The path of a new version

1. A worker chat raises the version (`fresing_render/__init__.py` **and**
   `fresing_render/blender_manifest.toml`), adds it to `CHANGELOG.md` and merges into `main`
   (CLAUDE.md section 7).
2. GitHub tests `main` (`.github/workflows/tests.yml`). Since task 0036 the first job (`precheck`,
   `tools/ci_precheck.py`) looks whether this exact git tree already ran green – the normal case when the
   worker fast-forwarded `main` to its green branch commit. Then no test runs again: the release takes that
   run's installer files, after `release_tools.py verify-run` has checked once more that the run is green and
   was made from this tree. A documentation-only change (docs, CHANGELOG, version line) on top of a green
   commit runs only the build and the documentation checks; anything else runs every test. When the tests
   (or that earlier run) passed and there is no release
   for this version yet, the job **Publish the release** creates it (not yet "latest"): tag
   `v<version>` on the tested commit, title "Fresing Render <version>", the version's `CHANGELOG.md`
   section as text, and the files
   - `FresingRender-<version>-windows.zip` – the installer, for new PCs (and PCs before 0.2.16)
   - `fresing_render-<version>.zip` – the extension, which the app downloads
   - `index.json` – Blender's standard extension listing: the zip **beside it** (`./fresing_render-<version>.zip`,
     task 0790), its size and SHA-256. So the same files work from GitHub, a folder, a share or any web server
   - `changelog.json` – every version's changes, for "What's new" in the app
3. The job **Windows - an installed old version updates itself from the release** then installs an old
   build on a GitHub Windows machine, lets it find the new release and update
   itself, and checks the result (version, app template, update log, the project reopened). It takes the files from a
   folder: the job **Fetch the published files back into a folder** read them **from the release** with the workflow's
   own key (task 0790), so the check does not need the release to be readable without a key. (A job of its own, so that
   "Re-run failed jobs" repeats only that: the publish job run again finds its release there and publishes nothing.) Only when that passes, **Offer the release to the apps**
   makes it the newest ("latest") release and asks GitHub, with the key, whether it is and whether its list names the zip
   it holds (`release_tools.py offered`).
4. On the PCs: a few seconds after the app starts, it reads
   `https://github.com/Fresing-nl/CAD-render-animation/releases/latest/download/index.json` (GitHub sends
   that address to the newest release). Newer than the installed version → **Update available** at
   the top of the Fresing tab, with what's new from `changelog.json`.
   **When "latest" moves on between reading the list and Update now** (a newer release came): the app asks for the zip of
   the version it read about at that version's own release address, so it still gets it. An app from before 0790 asks
   beside "latest", where that zip is gone: it says the download failed (HTTP 404) and installs nothing; **Help > Check for
   Fresing Render updates** (or the next start) finds the newer version. In a newer app a download that
   fails reads the list once more by itself: the message says what happened (a newer version took its place, the folder
   cannot be reached, the file is missing or damaged) and **Try again** takes what is offered now.
5. **Update now**: with unsaved changes the app first asks (task 0316): **Save and update** (a project never
   saved: **Save as… and update** – Blender's Save As, the update goes on once the file is saved) or **Update
   without saving** (with automatic backups on: one backup copy, marked as dealt with so the next start does not
   offer it; then Blender closes without its "Save changes?" – the preference "Save Prompt" is switched off for
   that close only, the preferences are marked unchanged so it is never written – and the app opens again with the
   project file as it is on disk, or empty for a project never saved). Scripts choose with
   `bpy.ops.fresing.update_install(save='SAVE' | 'DONT_SAVE')`; a never-saved project with 'SAVE' is refused in
   the background. Then the app downloads the extension zip and checks size and SHA-256, saves the project (or not),
   copies `update_helper.py` out of the extension folder and starts it with Blender's own Python, and
   closes. The helper waits until Blender has closed, installs the zip with Blender's own installer
   (`blender --command extension install-file -r user_default -e <zip>`), checks the installed version,
   copies the app template that ships inside the new extension (`app_template_files/`) into place and
   starts the app again with the same project. That start shows "Updated to …" (or what went wrong;
   the steps are in `<Blender config>/fresing_update/update.log`).

The release page also shows the commit, so `CHANGELOG.md` needs no "Commit" line for new versions.

## Code

| Where | What |
| --- | --- |
| `fresing_render/core/updates.py` | versions, `index.json`, `changelog.json`, download with checks; no Blender |
| `fresing_render/blender/updates.py` | start-up check, the panel, Update now, Help > Check for Fresing Render updates, template refresh |
| `fresing_render/update_helper.py` | installs while Blender is closed, starts the app again; plain Python |
| `fresing_render/blender/prefs.py` | "Check for updates at start-up" and the Updates box in the preferences |
| `tools/build_release.py` | puts the app template and `changelog.json` inside the extension; writes `dist/update-repo/` |
| `tools/release_tools.py` | the release job's plan (publish or not), the release's files, release text, is it offered |
| `tools/release_folder.py` | one release's files into a folder, ready for `-UpdateUrl` (task 0790) |
| `.github/workflows/tests.yml` | jobs "Publish the release", the release check and the rehearsal clean-up |

The app template (`app_template/fresing_render/`) ships inside the extension. Besides the helper, the
extension also copies it into place at every start when it differs, so an update made another way
brings the right template too. The files are copied all or none.

**How an update ends (task 0944):** with the expected version or with the old one. The helper copies the installed
extension and the app template aside first; without that copy (disk full) it changes nothing. Only the installer's OK
**and** the expected version count as done; anything else puts both back. The installer is stopped after 15 minutes, with
every program it started; one helper works at a time (`installing.json`). `tests/test_update_end_0944.py` lets every step
of the helper fail once and looks at what is left.

**An update that is stopped (task 0973):** power cut, Task Manager. Before the installer starts, the helper writes
`fresing_update/backup/not_put_back.json` beside the safety copy: what the old and the new version consist of (size and
SHA-256 of every file). It goes only when one of the two stands whole, by its content. Whoever starts next reads it first:

- **the next update** (`update_helper.settle`): a whole version stays, else the copy goes back; then it updates.
- **the app** (`blender/updates.after_stopped_update`, 1 s after the start): whole – the note goes, one line says what
  happened. Half – the app closes and `update_helper.mend` puts the copy back and opens it again, once in 10 minutes at most.
  While another Blender of the install runs (Blender's installer lives on when only the helper was ended), it waits.
- **the app template**, when the extension is gone or does not start: the same.
- **Install.bat**: `update_helper.py --here …` with Blender's Python, then it removes the lock a killed installer of Blender
  leaves (every later install would refuse to work) and installs.

A copy that is damaged itself is never put over anything and never deleted. `tests/test_update_stops_0973.py` ends the
helper at every step (also half-way through a copy, a deletion and the installer), then lets each of the four come next.

## Other update addresses

`Install.bat -UpdateUrl "<address of an index.json>"` writes the address to
`<Blender folder>\portable\config\fresing_update.json`; the app then asks there instead of GitHub, for
example a network folder with the files of a release (`index.json`, `changelog.json`, the extension
zip): `\\SERVER\share\fresing\index.json` (a `file://SERVER/…` address works too). Later runs of
Install.bat keep it; `-UpdateUrl default` goes back to GitHub. An install that used the old Blender
update repository keeps that address. An address that is set but cannot be read (the file damaged, empty, no permission)
stops the check with one line (`core/updates.ADDRESS_UNREADABLE`); the app never asks GitHub instead (task 0944). For tests the environment variable `FRESING_UPDATE_URL` does
the same.

**Which zip the app takes** (`core/updates.package_url`): the one **beside the list** for a folder, a share and a web server
of your own – also when the list, from a release before 0790, names the zip on GitHub. A list on your own server that
names another server's address is followed (`docs/COMPANY-USE.md`, row 2, says so to a company's IT). Online access is asked before
every request, a redirect too (task 0973).

**Fill such a folder** with `python tools/release_folder.py <version> <folder>`: it fetches the version's files (with the
assets pack the release names; `--no-pack` leaves it out), checks them, writes the zips first and `index.json` last, and
can be run again on a folder PCs already use (also by two people at once). With a key in `GH_TOKEN` it also reads a release nobody else can see.

Company proxies: the app uses the Windows proxy setting (Internet Options). A proxy that needs a
Windows login, or one set by a script (PAC/WPAD), may block the check; the self-test line "Update
check" says so. Then IT can allow github.com and its download servers, or the PC gets new versions
by running the installer.

## Tests

| Test | Where |
| --- | --- |
| versions, listing, changelog, download, helper with a stand-in Blender; the real release files in a folder with no network, "latest" moving on, wrong and half files, `release_folder.py` against a stand-in GitHub that wants a key (task 0790) | `tests/test_updates.py` |
| check, panel in every state, Update now (download, save, helper plan, close), save or not (task 0316: Update without saving leaves the file, one backup not offered again, the restart with or without the file, Save as… and update after the save / on Cancel), template refresh, Help menu | `tests/test_updates_blender.py` |
| real Blender, real window: old version (0.0.1 with the 0.2.10 app template) finds the update on a GitHub-like local server, Update now, closes, is updated, starts again; new template and Help menu checked; a second run (task 0316): a new project never saved, **Update without saving** – closes without a question, opens empty, one backup kept and not offered; it takes the files from a folder with every web address cut off (task 0790). By hand with a real old version: `--old-zip <zip> --case save [--from-folder]` | `tools/ci_update_test.py --gui` (real-app job, "update") |
| Windows: old build installed with Install.bat, updates itself from the release's files in a folder with a space and an accent, addressed as a share (`\\localhost\C$\…`), the app without network (task 0790), then Install.bat over it, self-test | `tools/ci_windows_install.ps1 -OldReleaseZip … -UpdateRepo …` (Windows job) |
| the update stopped at the four hardest places with real Blender installs: half of the old version deleted; in the put-back; the new version in place but not judged; helper and Blender's installer killed while it unpacks (its lock stays) – then an update that works, one that fails because a file is held, and Install.bat (task 0973) | `tools/ci_update_stops.py` (Windows part u); the app and its template mend themselves: `ci_update_test.py --gui` (Linux) |
| Windows: old build updates itself from the published release's own files, fetched back with the key | release check job (`-UpdateRepo … -OnlyUpdate`) |
| the real GitHub address from Linux: check and download of the newest release | `tools/ci_update_test.py --github --expect <version>` |

**Rehearsal:** a branch push whose newest commit message contains `[release rehearsal]` runs the release
jobs with a **draft** release `v<version>-rehearsal.<run>`, checks it on Windows and deletes it again. A draft answers
404 without a key, so every rehearsal proves that the release jobs need no public access (task 0790).

## Blender version changes

The extension is pinned to Blender 5.2 (`blender_version_min = 5.2.0`,
`blender_version_max = 5.3.0`). A version that needs another Blender is not installed by the app: it
says "needs a new installer" and links to the release page. When moving to the next LTS:

1. Change `$BlenderVersion`, `$BlenderSeries` and `$BlenderSha256` in
   `installer/Install-FresingRender.ps1` (checksum from download.blender.org/release/BlenderX.Y/).
2. Update the version range and the OpenCascade wheel (Python version of the new Blender)
   in the manifest and `tools/build_release.py`.
3. Run the tests against the new `bpy` version, release, and have every PC run the new installer at
   the same time (files saved in a newer Blender may not open in an older one).
