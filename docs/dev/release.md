# Installer, updates, release, Windows

Read this for: installer, uninstaller, in-app update, licences in the app, Windows and PowerShell traps. See also: CLAUDE.md section 7, `docs/UPDATES.md`.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/updates.py** – versions, update listing (index.json), changelog.json, checked downloads (no Blender)
- **update_helper.py** – installs a downloaded update while Blender is closed, starts the app again
- **selftest.py** – installation self-test (report on the Desktop)
- **data/** – test models that ship with the extension (copies of tests/data, checked by a test)
- **blender_manifest.toml** – extension manifest (version, bundled wheels)
- **app_template/fresing_render/** – app template: layout, units, switches the extension on
- **installer/** – Install.bat / Install-FresingRender.ps1 (Windows, no admin rights, portable Blender), Uninstall.bat /
  Uninstall-FresingRender.ps1 (task 0265: also what Settings > Apps > Installed apps runs – the install
  folder's Tools\ keeps a copy, started from %TEMP%; a byte copy ships in fresing_render/installer_files/,
  `tests/test_installed_apps.py` says when they differ: change both; the per-user key is written by the
  installer, by core/installed_apps.py at the app's start and by update_helper.py after Update now)
- **LICENSE, THIRD-PARTY-NOTICES.md, SECURITY.md, CONTRIBUTING.md, .github/ISSUE_TEMPLATE/** (task 0205: GPL-3.0-or-later; what
  others made and under which licence; private reports; no outside code for now; issue forms)
- **fresing_render/licenses/** – task 0206: LICENSE, THIRD-PARTY-NOTICES.md, COMPANY-USE.md (byte copies of the root / docs files –
  `tests/test_about.py` says when they differ: change both) and third-party/ (the licence texts of the
  libraries inside the OpenCascade wheel etc., SOURCES.txt says where each came from). Ship in the
  extension zip (so an update brings them) and at the top of the Windows zip (`build_release.py`)
- **blender/updates.py** – in-app updates: start-up check, "Update available" panel, Update now, template refresh

## Learned the hard way

- PowerShell: `$Name:` inside a double-quoted here-string is a scope-qualified variable and a
  parse error -> write `${Name}`. Every installer before 0.2.2 failed on this.
- `.bat` / `.ps1` need CRLF line endings (`.gitattributes`).
- Child processes on Windows: `CREATE_NO_WINDOW`, or every one pops up a console window.
  Python's multiprocessing cannot pass that flag, so the STEP reader starts its own helpers.
- Windows PowerShell 5.1 started from PowerShell 7 inherits PowerShell 7's `PSModulePath` and can
  load the wrong modules: clear it for the child (`tools/ci_windows_install.ps1` does).
- An extension that reaches the network declares `network` under `[permissions]` in its manifest and
  checks `bpy.app.online_access` first.
- Blender resolves a relative `archive_url` in index.json against the address it asked (not the one
  GitHub redirected to): after "latest" moved on, that zip is gone (404). Since task 0790 the list is relative all the
  same (it works from any folder or server) and the app asks for the version's own release (`updates.package_url`).
- Windows PowerShell 5.1 reads a `.ps1` without a byte-order mark in the PC's code page: one "–" in a message of the
  uninstaller became "â€“", whose last byte is a typographic quote that ends a PowerShell string, and the whole script
  failed to parse (task 0217). Installer files stay plain ASCII (`tests/test_toolbox.py`
  `test_the_installer_files_are_plain_ascii`); `tools/ci_windows_install.ps1` runs in PowerShell 7 and may hold accents.
- Setting `$env:USERPROFILE` to another folder makes Windows answer "" for the Desktop and other known folders
  (`[Environment]::GetFolderPath`): the installer stopped at its shortcuts (task 0217; an independent review had judged
  it safe). Change it only for one child process (`ci_windows_install.ps1` does for `ci_toolbox_windows.py`).
- A file Windows has just deleted can keep its name for a moment while something still holds it (a virus scan of a
  program that was started a second ago): a rename onto that name is refused, a rename of it finds no file (WinError 2;
  the app-icon test made `Fresing Render.exe` again right after taking it out of use, task 0242). `winexe.swap_in` tries
  again for up to 3 s; `take_out` waits up to 0.5 s for the name to go.
- The toolbox format's W2 / W3 on GitHub's Windows (task 0245, `tools/ci_toolbox_w2w3.py`, Blender's Python 3.13 and
  Python 3.11): a junction's reparse tag is 0xA0000003 and `is_link` sees it on both (3.11 has no `os.path.isjunction`);
  nothing is taken, followed or deleted through it. `os.replace` onto a `status.json` another process holds open is
  refused for as long as it is held (22–36 refusals in 40 s with a reader holding it 0.5 s, the longest 0.3–0.5 s; a
  reader that opens, reads and closes caused none): a retry of 5 x 50 ms is too short for such a reader – keep the
  write and do it at the next look (`Inbox._later`).
