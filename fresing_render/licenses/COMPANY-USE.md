# Using Fresing Render in a company

For an IT or legal reader. Plain words; this is a description of what the program does, **not legal advice**. Written
18 Nov 2026 for version 0.2.158. Every statement about the network comes from reading the program's code (file and
line numbers in the table below); what was **measured** and what is only **read from the code** is said each time.
A question this page does not answer: the contact in "Support" at the end.

## What it is

Fresing Render makes photo-realistic pictures and animations of large STEP assemblies (machines, plants, vessels). It is a
**Blender 5.2 LTS extension** with its own app layout, run by Blender's Cycles renderer. It runs on **Windows 11
(64 bit)**; a graphics card (NVIDIA recommended) makes rendering fast but is not needed to start.

It is free software under **GPL-3.0-or-later** (see "The licence in plain words").

## What the installer puts where

`Install.bat` (no administrator rights) does this, in the folder `%LOCALAPPDATA%\FresingRender` (another folder with
`-InstallDir`):

| What | Where |
| --- | --- |
| Blender 5.2.3 LTS, portable (downloaded from `download.blender.org`, SHA-256 checked) | `%LOCALAPPDATA%\FresingRender\blender-5.2.3-windows-x64\` |
| the Fresing Render extension and app layout | inside that Blender folder, `portable\` (settings, extension, app template) |
| the app's settings and small files | `…\portable\config\` – among them `fresing_update.json` (an update address, only if set), `fresing_usage.json` (counts, see below), `fresing_start.json` (what has been shown), `fresing_left.json` (how you left the left panel's folds), `fresing_devices.json` (task 0846e: which button of a game controller does what, only if changed), `fresing_settings.json` (every setting of Fresing > Settings…, see below), `fresing_libraries.json` (task 0506: the libraries by address, and that Online Essentials was switched off once) |
| the in-app update's log | `…\portable\config\fresing_update\update.log` |
| the **Fresing assets pack** (task 0358): Fresing's own looks, data only (no program code), under its own licence (`LICENSE-ASSETS.txt` inside) | `%LOCALAPPDATA%\FresingRender\Fresing Assets\` – the version this app release was tested with (`assets_pin.json` next to `Install.bat`: version, address, size, SHA-256), downloaded and checked by the installer, or taken from `FresingAssets-<version>.zip` next to `Install.bat`; up to about 300 MB. A repair keeps it, **Update now** never touches it, the uninstaller removes it (files a user put into it are kept in `Documents\Fresing Render\Own files from Fresing Assets` unless they answer Y; all files when the pack's list cannot be read). A newer pack the user downloads in the app waits in `Fresing Assets.new\` (the zip in `…\portable\config\fresing_assets_update\`) and is put in place at the next start. The app runs without it, with its built-in looks |
| shortcuts | Desktop and Start menu: Fresing Render only; `%LOCALAPPDATA%\FresingRender\Tools` (self test, PC checks, safe start, user guide) |
| `Fresing Render.exe` | next to `blender.exe`: Blender's own program under the app's name and icon (made by the app; not signed, see below) |
| `Uninstall Fresing Render.lnk` (task 0329) | two shortcuts: in `%LOCALAPPDATA%\FresingRender\` and next to `Fresing Render.exe`; each runs the Installed-apps entry's `UninstallString` (Windows PowerShell with `Tools\Uninstall-FresingRender.ps1`) plus `-Ask` (task 0339: it asks Y/N first; `Uninstall.bat` too). The entry's `UninstallString` and `QuietUninstallString` never ask – the quiet one is the command for scripts; made by the installer, and by the app at its start when missing or wrong |
| the **Toolbox folder** (task 0217) | `%USERPROFILE%\Toolbox\` (made when missing; `TOOLBOX_HOME` names another folder): `toolbox-folder.json` and the app's own `tools\nl.fresing.render\` – its description `toolbox.json`, `alive.json` while it runs, and `inbox\` where other tools on this PC (House Planner) leave files for it. `Uninstall.bat` removes only `tools\nl.fresing.render\` |

What it writes while it works: the user's **projects** (`.blend`) where the user saves them; **renders** in a "Renders"
folder next to the saved project (or `Pictures\Fresing Render`; or an export place of Fresing > Settings… > Exports); a **cache** of read STEP files in the extension's user
folder (`…\cache\`, so the same file opens fast the next time); the **self-test and PC-check reports** on the Desktop;
the **logs** named above. `Uninstall.bat` (or Uninstall in Installed apps, or the shortcut "Uninstall Fresing Render" in the install folder) removes what the installer, Blender and the app put into the install folder (by lists that come with it: `blender-<version>-windows-x64.files.txt` for Blender's files, `installer_files\fresing_render.files.txt` in the extension for the app's, `pack.json` for the assets pack's); any other file in it, one that was changed or saved over, and a folder that cannot be read stay where they are and are named (tasks 0943, 0960); projects and renders are not touched. The installer writes to **two places in the registry, per user** (no admin
rights; nothing for the whole PC). **1.** The key `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\FresingRender`, so the app is listed in Settings > Apps > Installed apps with its version, size and an Uninstall button (task 0265; the app updates its version at **Update now** and checks it at start; the uninstaller removes the key last). **2.** Up to two values in Windows' own key
`HKCU\Software\Microsoft\DirectX\UserGpuPreferences`, one each for the app's `blender.exe` and `Fresing Render.exe` (what Settings > System > Display > Graphics writes): "High performance", so Windows runs the app on the graphics card. A choice made there by the user is kept; the app at its start and **Update now** set the values again when they are missing; the uninstaller removes them. It starts no service (searched in `Install-FresingRender.ps1`).

## The user's settings (one file)

Everything a user sets in **Fresing > Settings…** (default template, rule set and workspace, the
lesson look, backups, update checks …) is kept in **one file**, `…\portable\config\fresing_settings.json`
(task 0283; Blender itself forgets an add-on's preferences while the app's layout is on). It is plain JSON:
`{"format": "fresing-settings", "version": 1, "settings": {…}}`, holding only the settings that differ from the
app's defaults – an empty `settings` means "all defaults". The app reads it at start and writes it within a second
of a change (a temporary file, then a rename). An update – **Update now** or the installer over an older install –
leaves it as it is; `Uninstall.bat` removes it with the install folder, like the other files in `config\`.

**To give every PC the same settings:** set them once on one PC, then copy that file into `…\portable\config\` of
the others (with the app closed). Paths in it (the default template) must exist on each PC – a
network share works. A file that cannot be read is not used: the app starts with the defaults, keeps the file as
`fresing_settings.broken-<date>-<time>.json` and shows one line in Settings > General. A file from a newer version
of the app is read for what this version knows; the rest is kept. For folders, export places and settings for a
whole company or department there is the **set-up file** (below).

## Set up locations for everyone (one set-up file)

The app reads models, logos, stickers, materials, 360° photos, templates, rule sets, workspaces, brand kits and lifting
equipment from **folders per kind**, each marked **Company**, **Department** or **Mine** (Fresing > Settings… >
Locations). A company or department hands out its folders, export places and settings as **one file**,
`<name>.frsetup` – a zip with a `setup.json` and, if wanted, the content itself in folders named `STEP models`,
`Materials`, `Logos`, `Stickers`, `HDRI`, `Templates`, `Rule sets`, `Workspaces`, `Brand kits`, `Lifting equipment`,
`Sea presets`, `Environments`, `Props`, `Places` (so a firm without a network share can hand out everything in one file). Example `setup.json`:

```json
{"format": "fresing-setup", "format_version": 1, "id": "acme-standard", "name": "Acme standard",
 "level": "company", "label": "Acme", "version": 4, "date": "2026-11-23", "made_by": "IT",
 "settings": {"default_rule_set": "Acme", "default_workspace": "CNC milling"},
 "locations": {"logos": ["\\\\server\\share\\Fresing\\Logos"], "rule_sets": ["Rule sets"],
               "step": ["S:\\Engineering\\STEP"]},
 "exports": [{"name": "Marketing share", "path": "\\\\server\\marketing\\Renders", "project_sub": true}],
 "assets": {"online": false, "addresses": [{"name": "Acme parts", "url": "https://assets.acme.example/lib/"}]}}
```

- **`"assets"`** (task 0507): `"online": false` switches the online asset sources (Poly Haven, ambientCG, Blendkit)
  and the libraries by address a user added himself off on every PC that uses the set-up – the app and Blender send
  them **no request** (the app's guard skips their addresses), and the user cannot add one or switch it on again.
  `"addresses"` are the company's own libraries by address: every PC gets them with the set-up's badge and cannot
  remove them. The strictest set-up wins (one that switches online off is enough). An older app version reads such a
  file without a fault and leaves the block out. **Save as a set-up file…** writes both (ticks **Only Fresing + own
  assets** and **My libraries by address**).

- **`"real_place"`** (task 0863b): may the app fetch the map, the heights and the land cover of a real place (row 12
  below)? `"off"` = never, on every PC that uses the set-up; `"ask"` = each user is shown what goes where and says yes
  once (the standard); `"on"` = no question, the company has said yes for its users. With several set-ups the strictest
  wins. **`"real_place_servers"`** names the company's own servers instead of the public ones, each only as far as it is
  given: `{"map": "https://maps.acme.example/api/", "heights": "https://files.acme.example/dem/", "cover": "https://…/"}` –
  `map` = the folder an Overpass server's `interpreter` lies in, `heights` / `cover` = a web server with the same files under
  the same names as the public store, able to give parts of a file (HTTP range requests); `photo` (task 0863d) = the same for
  the far land's satellite photo: without it a set-up with servers of its own has no photo; `http://` is allowed inside your
  own network. A value or an address the app cannot read counts as `"off"`, never as "ask the public server". A set-up with
  `"assets": {"online": false}` and no `"real_place"` keeps real places off too. An older app version leaves both keys out.

- **Paths** may be UNC (`\\server\share\…`), a mapped drive, a local path, or **relative to the set-up file** (as
  `Rule sets` above): a set-up kept in a folder synced by OneDrive / SharePoint works wherever that folder lands.
- **The `id` makes it the same set-up**, whatever the file is called: a file with the same id and a higher `version`
  is offered as an update with the list of what changes. **Fresing > Settings… > Locations > Save as a set-up file…**
  writes one from a PC that is set up (and raises the version when saving over the old one); **Edit this set-up
  file…** writes back a set-up in use.
- **Bring it to every PC:** put it in the folder of the approved version (the folder `Install.bat -UpdateUrl` points
  at, [below](#holding-one-approved-version)) – every PC picks it up by itself at its next start, linked: when you
  replace it there with a newer version, every PC updates at its next start. Or each user adds it with **Add a set-up
  file…** (copy or link) or drops it on the app window. A PC whose first start of this version finds such a set-up
  makes the user's own folders but switches them off, with one note.
- **Who may change it:** Windows' file rights on the set-up file and its folders are the only guard; make them
  read-only for users. Folders users cannot write to are never offered for saving.
- **The app keeps** a copy of each set-up and its unpacked content in `…\portable\config\fresing_setups\`, and the
  user's folders, set-ups and export places in `…\portable\config\fresing_locations.json`. A folder that cannot be
  reached (network down, VPN off) is looked at in the background and left out until it answers – the app never waits
  for it.
- **Refused** with a plain message: a file that is not a Fresing set-up or is damaged, content of an unknown kind, a
  path that would write outside its folder, a single file over 200 MB or more than 1 GB in all. A set-up from a newer
  app is read for what this version knows; what is left out is named.
- **Export places** in a set-up show next to **Next to the project (Renders)** – the standard – and
  **Pictures\Fresing Render\<project>**; "project_sub" puts each project's outputs in a folder of its own.
- **The first start** (task 0276): a new user gets a short set-up window (their work and the workspace new projects
  start in, a look at the PC, the company's set-up file and their folders, the Learning hub). A set-up file can fill
  it in or skip it, with `first_start` in `setup.json`:
  `"first_start": {"workspace": "CNC & machining", "language": "en_US"}` pre-fills the workspace and the language of
  Blender's own menus (`en_US`, `nl_NL`, `de_DE`; the app's own texts are English) – the user still sees the
  set-up and can change them; **`"first_setup": "skip"`** (at the top of `setup.json` or inside `first_start`) makes
  managed PCs start straight in, without the set-up. A setting in `settings` (as `default_workspace` above) is put
  into Fresing Settings as always. The set-up's look at the PC runs a second Blender on the same PC (the PC check's
  first lines) and reaches no network; the user's ticks stay in `…\portable\config\fresing_start.json`
  (`blender/first_setup.py`, `core/first_setup.py`).
- **The Fresing assets pack** (task 0358): `"assets": {"folder": "\\\\server\\share\\Fresing Assets", "update": false}`.
  `folder` = one pack every PC reads in place (unpack `FresingAssets-<version>.zip` there once; read-only is fine – a
  project takes its own copies of the looks it uses); `update: false` = the PCs never offer a pack download (IT brings
  the approved version, below). Without the key each PC uses the pack its installer put beside the app. A newer pack
  in the shared folder reaches the PCs at their next start.

## Network connections and shared files

The table covers the app, installer and checks. The browser, Blender and separately installed add-ons have
their own settings. The file paths in the last column start in `fresing_render/` except for the installer.

| # | What | When | Where to | In the code |
| --- | --- | --- | --- | --- |
| 1 | **Update check**: reads one small file, `index.json` (the newest version's number, size and checksum), and, for a usable newer offer, `changelog.json` | a few seconds after the app starts, if **Fresing > Settings… > Updates > "Check for updates at start-up"** is on (it is by default) and Blender's online access is on; also when the user clicks **Check now** / Help > Check for Fresing Render updates | `https://github.com/Fresing-nl/CAD-render-animation/releases/latest/download/index.json` (GitHub redirects to its download servers), **or** the address in `fresing_update.json`, **or** a network folder (below) | `core/updates.py` 338 (`_open`), 353 (`fetch_json`), 490 (`check`), 543 (`index_url_from`); `blender/updates.py` 142 (`check_now`), 159 (`check_in_background`), 196 (`_startup_check`); `blender/prefs.py` 38 |
| 2 | **Update download**: the extension zip of the new version, checked against the size and SHA-256 in `index.json` | only when the user clicks **Update now** and Blender's online access is on – asked at the click, before the first byte, before each redirect and all through the download (switched off meanwhile, it stops); when it fails, the list (row 1) is read once more to say why | the zip that lies beside the list the app read (row 1): with a network folder that folder, with your own web server that server, **not GitHub**; else GitHub's file of that version (GitHub redirects to its download servers). **One other host is possible:** a list on your own web server whose `archive_url` is a full address on another server (one on github.com is not followed: the zip beside the list is taken), or a server of yours that redirects, sends the app to that server – whoever writes the list decides, the app adds no host of its own | `core/updates.py` 132 (`package_url`), 445 (`download`); `blender/updates.py` 136 (`may_ask`), 514 (`_download_worker`), 538 (`start_download`) |
| 3 | **The same check, once**, inside the self-test and the PC-check line "Update check" | when the user runs them, with Blender's online access on (also when "Check for updates at start-up" is off) | as 1 | `selftest.py` 290 (`_updates`); `pccheck/lines/app.py` 2495–2504 (`updates_check`) |
| 4 | **Links that open the web browser**. The browser uses its own settings and may send cookies | Click the release page in What's new, free 360° photos, About > Using it in a company, a guide link or Get Blendkit | `github.com/Fresing-nl/CAD-render-animation` (including the company page if missing locally), `fresing-nl.github.io` for a missing local guide, `blendkit.com/get-blendkit` | `blender/updates.py` 1175, `blender/welcome.py` 605, `blender/ui.py` 1242, `blender/about.py` 92, `blender/learning.py` 38–48, `blender/lib_blendkit.py` 381–398 |
| 5 | **The installer downloads Blender** | at install time, unless `blender-5.2.3-windows-x64.zip` is put next to `Install.bat` | `https://download.blender.org/release/Blender5.2/` (an old PowerShell may use BITS) | `installer/Install-FresingRender.ps1` 57 (address), 525 and 530 (transfer) |
| 6 | **Shared folders**. Windows reads and writes files independently of Blender's online setting. A project lock can include the login and PC name | At start, on background checks of Locations and linked set-ups, on Look again and whenever a shared file is opened, saved, backed up or exported | Configured shares for projects, exports, queue output, backups, libraries and set-up files. Include redirected home and Toolbox folders | `core/locations.py` 748–800, `blender/locations.py` 174, 239, 299, `blender/project_lock.py` 56–66 |
| 7 | **The installer downloads the Fresing assets pack** (task 0358): `FresingAssets-<version>.zip`, checked against the size and SHA-256 in `assets_pin.json` | at install time when the pin names a pack and that pack is not installed yet, unless `FresingAssets-<version>.zip` is put next to `Install.bat`; nothing else is downloaded when it is there | the address in `assets_pin.json`: a file of the pack's own release, `https://github.com/Fresing-nl/CAD-render-animation/releases/download/assets-<version>/…` (GitHub redirects to its download servers); an interrupted download goes on at the next try | `installer/Install-FresingRender.ps1` 894 (`HttpWebRequest`), 959 (address) |
| 8 | **Pack update check and download** (task 0358): reads `assets.json` next to `index.json` (the pack's version, size, checksum); downloads the pack only when the user clicks **Download** under Fresing Settings > Updates | the check a few seconds after the start (with row 1's switch and Blender's online access on) and on **Look for a pack update**. Clicking **Allow online access** also checks the pack even with start-up checks off. Never when the pack comes from the company's folder or the set-up says `"update": false` | as 1 – the folder of the approved version or your own web server too: the zip is then taken from there, never from GitHub | `blender/online.py` 88–105, `blender/assets_install.py` 156 (`check`), 177 (`check_in_background`), 205 (`_startup_check`), 220 (`_worker`), 249 (`start_download`); `core/assets_install.py` 136 (`zip_address`) |
| 9 | **Libraries by address** (task 0506): asset libraries a company, a supplier or a partner hosts on a plain web server, added by the user under Fresing Settings > Assets > Libraries by address (or, from task 0507, by the set-up file). **Adding one:** the app reads the library's small `_asset-library-meta.json` and its index (a few kB) to check it is a library – in a helper thread, 10 s time-out, `User-Agent: FresingRender/<version> (asset library)`. **After that, Blender itself** fetches the library's listing and its small pictures (WebP, 1–2 kB each), only with online access on: at the start (at most once a day) and again whenever an asset list is shown (Blender's own Asset Browser; the app's picker, task 0508), and the app also fetches the selected asset file on **Use** or **Keep**. The address identifies the asset. Downloads stay in Blender's cache (`<Blender's cache folder>\remote-assets\<16 hex digits>\`) | when the user clicks **Add**; then at the start (Blender, at most once a day), when an asset list is shown, and on Use or Keep | The addresses the user or set-up file added, subject to redirects | `blender/asset_sources.py` 130–145, `core/libraries.py` 991–1015, 181 (`_get`), 190 (`probe`); `blender/ops_libraries.py` 35 (`_check`), 72 (`start_check`); `blender/libraries.py` 154 (`sync`: the addresses handed to Blender as REMOTE libraries), 177 (`asset_library_add`); Blender's own `bl_pkg/__init__.py` `remote_asset_library_sync` |
| 10 | **Poly Haven** (task 0509): the free CC0 360° photos, textures and models of polyhaven.com, listed in the Assets window. The app reads Poly Haven's list of one kind (`/assets?type=hdris`, `textures` or `models`, ~1–2 MB) **at most once a day** (kept on the PC, in Blender's cache folder `remote-assets\<16 hex digits>\`), the small pictures (256 px) only of the tiles shown (the window shows about 60 a page, so one page asks at most ~60; task 0704), the list of an item's files (`/files/<id>`) and the item's files only on **Use** / **Keep…** – each checked against the size and MD5 Poly Haven gives. **Search words are never sent**: the window searches the list on the PC. Helper threads, 15 s time-out, `User-Agent: FresingRender/<version> (asset library)`; a failure is one grey line in the window, never a pop-up | only while the Assets window shows its tab 360° photos, Materials or Props, and on Use / Keep…; the PC-check line "Poly Haven" asks once (`/types`, a few bytes). **Never** with Blender's online access off, and never on a PC whose set-up file says `"assets": {"online": false}` (Fresing Settings > Locations, **Only Fresing + own assets**) | `https://api.polyhaven.com` (lists), `https://dl.polyhaven.org` (files), `https://cdn.polyhaven.com` (pictures) (initial addresses) | `core/polyhaven.py` 42 (`HOSTS`), 63 (`user_agent`), 105 (`get`), 222 (`fetch_list`); `blender/lib_polyhaven.py` 62 (`allowed`), 100 (`refresh`), 240 (`_fetch_thumb`), 283 (`download`), 406 (`reachable`); `core/libraries.py` 991 (`fetch`) |
| 11 | **ambientCG** (task 0510): the free CC0 360° photos and textures of ambientcg.com, listed in the Assets window. ambientCG is run by one person, so the app is gentle: it reads the list of one kind through their open API v3 (`/api/v3/assets?type=hdri` or `material`, only title, tags, short text and date, pages of 500 – a few hundred KB in all) **at most once a day** (kept on the PC, in Blender's cache folder `remote-assets\<16 hex digits>\`), **one request at a time** with a pause between pages, and **after a failure nothing again for 10 min, then 20 min … at most 6 h**; the small pictures (256 px) only of the tiles shown (about 60 a page; task 0704); the list of an item's downloads (`/api/v3/assets?id=<id>&include=downloads`) and the item's one zip only on **Use** / **Keep…**, never ahead of time. **Search words are never sent**: the window searches the list on the PC. Helper threads, 15 s time-out, `User-Agent: FresingRender/<version> (asset library)` on every request; a server that is down is one grey line in the window ("ambientCG cannot be reached right now – what is on this PC still works."), never a pop-up or a wait | only while the Assets window shows its tab 360° photos or Materials, and on Use / Keep…; the PC-check line "ambientCG" asks once (`/assets?type=hdri&limit=1`, one item of the list). **Never** with Blender's online access off, and never on a PC whose set-up file says `"assets": {"online": false}` (Fresing Settings > Locations, **Only Fresing + own assets**) | `https://ambientcg.com` (list, downloads – the download answers with a redirect), `https://acg-media.struffelproductions.com` (pictures), `https://acg-download.struffelproductions.com` (the zips) (initial addresses and expected redirects) | `core/ambientcg.py` 46 (`HOSTS`), 71 (`user_agent`), 133 (`get`), 185 (`fetch_list`); `blender/lib_ambientcg.py` 73 (`allowed`), 111 (`refresh`), 259 (`_fetch_thumb_now`), 302 (`download`), 451 (`reachable`); `core/libraries.py` 991 (`fetch`) |
| 12 | **A real place** (Surroundings maker > Outdoor > Real place; tasks 0863b, 0863c, 0863d, 0863f, 0906c): the map, the heights and the land cover of one square the user picked; with "Land to the horizon" ticked (it is from the start) also coarser heights and land cover of the land round it, up to 30 km away, from the same two stores; with "Satellite photo on it" ticked (it is not) a satellite photo of that land, from a third; near the Dutch coast, and only when the map shows the sea in the square, also the measured heights of the shore and the sea bed; for a square that lies in the Netherlands altogether also the measured heights of the ground, the true roofs of the buildings and, only when the user ticks "Photo from above on the ground", a photo of the square itself; in the Netherlands, only when railways are wanted and the map shows one in the square, also ProRail's tracks, turnouts, platforms and masts. **What goes out:** to the map server the square's four corners (latitude and longitude); to the file stores the name of a file (1 or 3 degrees wide) and which bytes of it; to the Dutch map service and to 3DBAG the square's corners in the Dutch grid, to Rijkswaterstaat's file store which bytes of its one file, to ProRail's map service the square's corners in the Dutch grid (whole metres). `User-Agent: FresingRender/<version> (real place; +https://github.com/Fresing-nl/CAD-render-animation)`, as the map servers' rules ask. **Never:** the project, its name, the model, part names, the user's name, an account | only when the user asks for a square, **and only after a yes** to the table of what goes where (kept in `…\portable\config\fresing_place.json` with the servers it was given for; another server is asked about again) – or `"real_place": "on"` in the set-up file. One request at a time; a busy server is asked three times in all, when it says so; the same square is not asked again (it lies in `<project>_place\`). **Never** with Blender's online access off, and never with `"real_place": "off"` | `https://overpass.private.coffee` (map; OpenStreetMap data, run by the association Private.coffee, Graz, Austria; its terms allow any project, commercial use too, but no military ones), `https://copernicus-dem-30m.s3.amazonaws.com` (heights), `https://esa-worldcover.s3.eu-central-1.amazonaws.com` (land cover), `https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com` (the satellite photo, only when that is ticked; the user is asked about it by itself), for the Netherlands `https://service.pdok.nl` (the Dutch government's map service: heights, photo) and `https://api.3dbag.nl` (roofs; TU Delft and 3DGI), for a Dutch shore also `https://downloads.rijkswaterstaatdata.nl` (Rijkswaterstaat's sea bed), for Dutch railways `https://maps.prorail.nl` (ProRail's map service, CC BY 4.0) – or the company's own servers (a company that names servers of its own is asked nothing of the Dutch ones and of the satellite photo's, unless it names its own for them: `coast_land`, `coast_bed`, `nl_land`, `nl_roofs`, `nl_photo`, `rail_nl`, `photo`); no other host: an address outside this list or a redirect to another host is refused | the list: `core/place_store.py` 73 (`SOURCES`); the only file that connects: `blender/place_fetch.py` 577 (`_once`), 143 (`question`), 1213 (`start`) |
| 13 | **Your own render server** (tasks 0878a, 0878b; set up under Fresing Settings > General > Render server – **off until a server's address and key are entered on this PC**; without them nothing of it runs). **What goes out:** a full copy of each project in the run, including packed data and saved settings. The desktop lists the copies, outside files and possible earlier frames with sizes before upload. Click **Send** to allow the transfer. Scripts that start the sender directly or run Blender in background mode have no confirmation window. External inputs can include textures, 360° photos, video, picture cards, logos, music, G-code, tool tables, fonts, brand kits and liquid and detailed sea caches. The source STEP and print logo settings never cause an upload. A file also used in a picture can still go as that input. The sender transfers only the parts the server does not have yet. Of a numbered row of pictures (a film on a screen, for example) only those the project's films and pictures show, and the one the project names; all of them when the app cannot know which (a frame number that is animated, or used in Geometry Nodes; pictures in Blender's own video editor). The project and its file list can contain local paths on this PC. When a film resumes, the PC sends earlier pictures that match the film and are missing in the requested range. It also sends job identifiers, the app and Blender versions and the checksums of the files received. The server keeps an unconfirmed render and its project files until the PC confirms receipt and the checksums agree. **What comes back:** the finished pictures and videos. While a film renders the app also reads the server's own log (which card makes which frame). | Test the connection and starting a server render require online access. A separate sender checks the address, key and versions before the file review. It handles transfers and status. Unfinished runs can resume automatically and pending stops go on reconnection. While the card display is open the app checks the log every 10 seconds | **only a computer on a private network address** (this PC, the own network, a VPN such as Tailscale: 10.x, 172.16–31.x, 192.168.x, 100.64–127.x, 169.254.x and the private IPv6 ranges); a host name triggers DNS lookup before the address check. The app refuses public addresses. Use a protected network because HTTP carries the key and files in plain text. Port 8789 unless another is typed. No Fresing server exists | `server/client.py` 63–81, 100–109, `server/sender.py` 174–211, 338–572, 979–1016, `blender/server_link.py` 123–278, 570–845, `blender/ops_server.py` 265–301; the other side, a program that runs on the server only: `server/receiver.py` |
| 14 | **The link for an AI app on the same PC** (task 0781; Fresing Settings > General > AI apps – **off from the start**; off, no port is opened). The app itself sends nothing to the internet: it answers a program on this PC. **What that program gets:** answers about the open project, as far as the project's own **AI level** allows (No AI: nothing; Text only: part names, sizes, joints, settings; Text and pictures: also small pictures). A project marked as a customer's model stays at No AI until the user sets another level with the date of the customer's written answer. **What the AI app then does with it is outside this app:** most send it to their maker (Claude Desktop to Anthropic). For a made place, text includes the map location, names, measurements, guesses and changes. Text and pictures adds small solid views of the place. **Hide my model** starts on for these places. It leaves the imported machine out and blocks ordinary view and film pictures. Turning it off can expose the machine in pictures. It does not hide part names or measurements. The link still needs the project's permission. Review asks before changes. With **Stops when in doubt** on, a sure wall or roof finish can be applied automatically. **Improve with AI** also works by hand. Copy for your AI and Look again write a fresh folder at the chosen location. Text includes the wish, preferences, precise centre, piece identifiers, positions, measurements and current finishes. Pictures adds seven small views subject to Hide my model. Copy wish for linked app puts the wish and preferences on the system clipboard. No AI blocks both exports. Use a local folder and check clipboard sync before copying. Old copies remain when permission changes. The user decides what to share with their provider. Pasting JSON and opening .frworld lists only create local cards. These actions open no network connection (`blender/world_handoff.py`, `blender/ui_world_ai.py`). | only while the user has the setting on and an AI app asks | **only `127.0.0.1`** (this PC), a port Windows picks at each start. Who asks needs a code that is good for one connection; it stands in a file only this Windows user can read (`…\portable\config\fresing_ai_link\<number>.json`), gone when the app closes. Never opened by the render queue or the PC check's own program, except for a moment by the PC-check line that tests it | `core/helper_link.py` (`Door`), `blender/helper_link.py` (off / on), `core/helper_tools.py` (`allowed`: the level), `blender/ai_level.py` |
| 15 | **Checks on this PC (loopback)**. The add-on check reads the list of listening ports and enabled add-ons. The PC check can open a test port. The Web 3D turn test starts a temporary browser, requests `/json/list` and passes a local page address over a debugging WebSocket | The app checks add-ons at start, on opening a project and on choosing Client view. The test connections run during the PC check | This PC (`127.0.0.1`), with no external upload by these tests | `core/addon_guard.py` 96–112, `blender/addon_guard.py` (`check`), `core/web3d_turn.py` 165–200 |
| 16 | **Weather of that day** (0863h) sends only latitude and longitude truncated to four decimals and the same app name, version and GitHub contact as row 12. The server logs coordinates and the IP address. | **Get forecast** only, online access on, with a separate yes per user and server even under `"real_place": "on"`. An authorised person must accept the [terms](https://api.met.no/doc/TermsOfService) before use. Off under `"real_place": "off"`. No automatic updates or history. One request per product, at least three hours between identical requests and never before Expires. The cache is in `weather_cache` beside the permission file, the saved answer in `<project>_weather`. | `https://api.met.no/weatherapi/` for Locationforecast and optionally Oceanforecast, or the company's `weather` service. When own servers are configured without a weather server, only offline use is available. [Based on data from MET Norway](https://api.met.no/doc/License), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). | `core/place_store.py` 150, `blender/place_fetch.py` 698 (`forecast`) and 577 (`_once`) |
| 17 | **Open the map** sends visible tile numbers and zoom, IP address and the app identification in row 12. | Only with online access, Real place enabled and a separate yes for these servers. Pictures expire locally in `place_map` beside the permission file, oldest removed at 200 MB. Last view on this PC only. | [tile.openstreetmap.org](https://operations.osmfoundation.org/policies/tiles/) or the company’s `real_place_servers.tiles` base for `z/x/y.png`. © OpenStreetMap contributors, ODbL. | `blender/place_fetch.py` 1471, 1537 and 579 |
| 18 | **Place search** sends the submitted words, IP and same identification. Keep confidential addresses out. | Enter only, under the separate permission in row 17, even with Real place set to on. | [photon.komoot.io](https://github.com/komoot/photon) for very occasional searches. For regular use set `real_place_servers.search` to an internal Photon API folder. With own servers, omitted viewer services stay off. | `blender/place_fetch.py` 1483 and 579 |

**Redirects in rows 9–11.** The listed hosts are starting points. The web client can follow a redirect to
another host before the app checks the result, including for ambientCG. Enforce destination limits at the
network boundary (`core/libraries.py` 181–215 and 991–1015, `core/polyhaven.py` 105–114, `core/ambientcg.py` 118–144).

**Checks.** The self-test and PC check can request the update list (row 3). With online access and online assets
allowed, the PC check can also contact **Poly Haven** and **ambientCG** (rows 10 and 11,
`pccheck/lines/app.py` 3201 and 3258). Neither probe needs customer data. Local tests are in row 15.

The update request carries only `FresingRender/<version> (update check)` as its `User-Agent` (`core/updates.py`, `user_agent`) –
**no model, file name, user name, project or machine name**. As with any web request, the server sees the PC's
(or the company's) internet address.

**Local work** (read from the code). For every file below, check whether its folder is shared or redirected (row 6).

- The STEP reader (`importer/step_reader.py`) and local queue work on this PC. Two optional features are off by default.
  Your render server can receive projects and other files (row 13). An AI app on this PC can read project data through
  its link and pass it on (row 14). A map or weather request can identify the chosen site (rows 12 and 16).
- The picture log in `portable\config\fresing_pictures.log` can include several customers' paths.
  For support, use **Help > Last picture for support…**, review the two lines and copy only those.
- the **usage counts**: the app counts which functions are used (for "My usage", the favourites bar and "time saved"). They
  stay in `fresing_usage.json` on the PC; the module imports no network library and a test checks that
  (`core/usage.py` line 5, `tests/test_usage.py`). The user can export a profile to a file and hand it on by hand.
- the **Web 3D model** pages the app writes: one file, with the viewer inside; it loads nothing from the internet
  (`fresing_render/web/README.txt`; the only `fetch` is of the page's own in-memory data, `web/fr_page.js` line 2192)
- the **Toolbox folder** (task 0217): tools on the same PC hand files to each other through a plain folder in the user's
  home folder, which Windows can redirect to a share (`core/toolbox.py` imports no network library;
  `blender/toolbox_inbox.py` only looks at that folder every 2 seconds). The app reads only files of the two kinds it
  takes (a STEP file, a House Planner house), checks name, size and kind by content before it opens one, never follows
  a link, and imports or bakes only when the user presses **Import now** / **Bake now**. A house it bakes goes back as a
  file into House Planner's folder there. Like the user's Documents, anything that can write in that folder can offer
  the app a file.
- **demo kits** (task 0228): Help > Make demo project… > **Add a demo kit…** unpacks a zip the user picks into Blender's
  settings folder (`fresing_demo_kits`) and **Make** runs the Python code in it inside the app, like an add-on – it
  can do anything the app can. **A demo kit is Python code that runs in the app: add only kits you made yourself.**
  The app checks the zip's layout and the versions it was made for, not what the code does (`core/demo_kits.py`,
  `blender/demo.py` `_kit_build`). The app itself downloads no kit and reaches no network for one.
- no crash reports, no telemetry, no licence server, no account.

**Blender itself.** The installer switches Blender's **online access on** (`Install-FresingRender.ps1`, the `set_prefs.py`
block), because the update check needs it. Two things in Blender 5.2.3 would then contact Blender's servers at every
start, and the app switches both off:
- **Its extension repository** (`extensions.blender.org`) is set to "sync on start-up" by default
  (`use_sync_on_startup`). **Since 0.2.162 the installer switches that sync off on every remote repository, and an
  install made before it does the same once, at the first start after the update** (`blender/ext_sync.py`; remembered in
  `fresing_ext_sync.json`, so a user who turns the sync back on keeps it on).
- **Blendkit** (task 0511): a separate add-on from blendkit.com that the user installs himself; **Fresing Render does not
  install it, does not call Blendkit's server and does not start its program.** The Assets window's Source list has
  one line: **Get…** opens `https://blendkit.com/get-blendkit` in the user's browser (the browser, not the app,
  connects), **Open** (when their add-on is installed) shows Blender's own side panel with their tab. The add-on itself
  runs its own helper program (`bk_client`), signs in with the user's own Blendkit account, sends usage data (asset ids
  when saving or rendering) unless switched off in its preferences, and stores downloads in `%USERPROFILE%\blenderkit_data`
  and, by default, in a folder next to the project. The app only **reads the names, sizes and licence note of those
  downloads** to list them under "Blendkit (on this PC)" (`blender/lib_blendkit.py`, `core/blendkit.py`). Since task
  0704 the licence notes are read by **a Blender of the app's own, started in the background with an empty project**
  (`blender --background --factory-startup`, script `blender/blendkit_meta.py`; no network, only the files listed) –
  once for the files not read yet, while the Assets window lists Blendkit (`blender/lib_blendkit.py` `read_in_helper`). The set-up
  file's `"assets": {"online": false}` hides the line and the source.
- **Its "Online Essentials" asset library** (task 0506; study 0286, measured): Blender fetches that library's listing
  from `https://cdn.extensions.blender.org/asset-libraries/essentials/` at every start when online access is on and the
  listing is older than a day (`bl_pkg/__init__.py`, `_remote_asset_library_sync_all_periodic`) – and, measured in task
  0506, its own C code asks for it again when the window first shows an asset list, **even with "Include Online
  Essentials" unticked** (7 requests a start). Offline or behind a firewall that gave a red **"Could not read asset
  listing 'Online Essentials'"** at every start. **Before task 0506 this paragraph said the app contacts nothing at start
  but its own update check: that was wrong.** From this version the installer unticks Online Essentials for a new user
  (`Install-FresingRender.ps1` line 296), the app does the same **once** for an existing install at its first start after
  the update (`blender/libraries.py` line 66, `essentials_off_once`; remembered as `essentials_off` in
  `fresing_libraries.json` next to the other settings, so a user who ticks it again in Edit > Preferences > File Paths >
  Asset Libraries keeps it on), and the app keeps Blender's C code from asking for the Essentials listing while it is
  unticked (`blender/libraries.py` line 103, `guard_essentials`: only that one address is skipped; libraries the user
  added still go to Blender). The real-app test `tools/ui_test_libraries.py` starts the app through a proxy that logs
  every request and checks that nothing goes to `cdn.extensions.blender.org`.

At start, allow for app and pack checks, shared folders, configured libraries and unfinished server jobs
(rows 1, 6, 8, 9 and 13). The Windows test of every release checks that no remote repository syncs at start after an install. A
company that wants no Blender traffic at all can also block `extensions.blender.org` and `cdn.extensions.blender.org` –
the app needs neither.

**Switching libraries by address off:** for everyone, a set-up file with `"assets": {"online": false}` (above); on one
PC, switch a library off or Remove it (Fresing Settings > Assets > Libraries by address), or switch Blender's online
access off: then nothing is fetched, and the app lists only what is already on the
PC. Removing a library leaves its downloads in Blender's cache and never touches copies kept in your own folders.

**Real places behind a company's network** (task 0863b): the app uses the proxy set in Windows (Settings > Network & internet
> Proxy, the address typed there) or in the `HTTPS_PROXY` variable. **Not tried:** a proxy that wants a Windows log-in (NTLM /
Kerberos) – its refusal is said in words; a proxy found by an automatic script (PAC / WPAD) is not read – then the app tries
without one. In both cases, or with `"real_place": "off"`, the user can take a map file (`.osm`) and height files (GeoTIFF)
downloaded another way with **From files…**: that reaches no network. What lies in `<project>_place\` holds no path, no user
name and no address of a company server.

**A render server of your own** (task 0878a, row 13): the PC asks, the server never calls a PC. Every question carries a key
that belongs to one user (256 bits); on the server only its SHA-256 is stored, on the PC the key lies in the user's
settings folder (`config\fresing_server.json`, in plain text, as other programs keep theirs: whoever can read that
user's files can use it). A user sees and stops only their own renders. The PC checks every picture and video and sends
the checksums back. Until the server receives confirmation and the checksums agree, it keeps the render and its
project files indefinitely, even across restarts or a lost connection. It then deletes the render.
The 7-day limit applies only to unused project files, counted from their last use. Tick **Delete it there at once when it is done**
to ask for this project's files to go with the render. The request travels with final confirmation. Other active runs
can still need shared files. If deletion fails, the job says so and the server keeps trying.
**The traffic itself is not encrypted by the app:** the VPN (Tailscale) does that; inside a plain office network anyone who
can listen to its traffic can read it. The server renders a project with Blender's "Auto Run Python Scripts" off.

**Switching the update check off:** untick **Check for updates at start-up** (Fresing > Settings… > Updates; the same setting as before in Edit >
Preferences > Add-ons > Fresing Render), or switch Blender's online access off (Edit > Preferences > System > Network). They are not the same:

- **"Check for updates at start-up" off** stops only what the app asks by itself at its start (rows 1 and 8). Still asked, each only
  when the user does it: **Check now** and Help > Check for Fresing Render updates, **Look for a pack update**, **Update now** and
  **Download** of an offer found that way, the self-test and the PC check (row 3), and the button **Update now** a project from a newer version shows.
- **Blender's online access off** stops these update requests and interrupts an app download in progress.
  The installer, browser links, shared folders and a separate sender already running have their own connections.
  Clicking **Allow online access** can start the pack check even with start-up checks off (row 8).

## Holding one approved version

IT can keep all PCs on one tested version and update them by its own schedule:

1. Put the three release files of the approved version in one folder, for example `\\SERVER\share\fresing\`:
   `index.json` (the list), `changelog.json` and `fresing_render-<version>.zip`. By hand: download them from the GitHub
   release page (`https://github.com/Fresing-nl/CAD-render-animation/releases`). Or with Python and a copy of the
   repository: `python tools/release_folder.py <version> "\\SERVER\share\fresing"` – it fetches them, checks size and
   SHA-256, and also takes the assets pack. A release that names a Fresing assets pack has a fourth file, `assets.json`:
   put it there too, with the pack's `FresingAssets-<version>.zip` from the pack's own release (`assets-<version>`, the
   address in `assets.json`) – the PCs then offer exactly that pack and take it from that folder.
2. On each PC, once: `Install.bat -UpdateUrl "\\SERVER\share\fresing\index.json"` (keep the quotes). The app then looks
   in that folder, never on GitHub, and takes the update from it – the PC needs no internet access for this. A file
   address `file://SERVER/share/…` works too, and so do the same files on your own web server
   (`https://server.company/fresing/index.json`).
   When that address is set but cannot be read (`fresing_update.json` damaged, empty or not readable for the user), the app
   asks nobody: Fresing > Settings… > Updates and the self-test say so in one line. It never goes to GitHub instead.
   Running `Install.bat -UpdateUrl …` again puts it right.
3. For the next approved version, put its files in the folder, **the zip first and `index.json` last** (the tool does it
   in that order): a PC that looks meanwhile then never reads about a zip that is not there yet. The PCs offer it at
   their next start. A zip that is missing, incomplete or not the one the list names is refused with a sentence that says
   so; nothing is installed.
4. To go back to GitHub: `Install.bat -UpdateUrl default`.

**Older versions:** the list of a release made before task 0790 (Dec 2026) names the zip on GitHub. A PC with a version from
before that task follows such a list to GitHub even when the list lies in your folder. The tool above writes the list
so that every version from 0.2.16 on takes the zip from the folder; newer releases have such a list from the start.

The installer itself (`FresingRender-<version>-windows.zip`) can come from the same place; a PC without internet access
puts `blender-5.2.3-windows-x64.zip` and `FresingAssets-<version>.zip` (the version `assets_pin.json` names) next to
`Install.bat`. Details: `docs/UPDATES.md`, "Other update addresses" and the
install instructions `docs/README-install.txt`.

## Proxies, SmartScreen and Smart App Control

- **Proxy:** the update check uses the Windows proxy setting (Internet Options). A proxy that needs a Windows login or is
  set by a script (PAC/WPAD) may block the check; the self-test line "Update check" says so. IT can allow
  `github.com` and the download servers it redirects to, or use the network folder above. The installer uses the
  Windows login for its proxy when it downloads Blender (`Install-FresingRender.ps1`).
- **SmartScreen:** the installer is not signed; Windows may say "Windows protected your PC": More info > Run anyway.
- **`Fresing Render.exe` is not signed.** It is a copy of Blender's `blender.exe` with Blender's signature taken off and
  the name and icon changed (`fresing_render/winexe.py`), so Task Manager shows "Fresing Render". With **Windows 11
  Smart App Control** on (or evaluating), Windows blocks unsigned programs; the app then does not make or use that
  copy and starts with Blender's own signed program (shortcut **Fresing Render - safe start**; Task Manager says
  "Blender"). Signing Fresing Render's own program is being looked at; **no date is promised**. IT can also allow the
  install folder in its application-control policy.
- Virus scanners sometimes lock freshly unpacked files; the installer retries for some seconds.

## The licence in plain words

*Not legal advice.* Fresing Render is under the **GNU General Public License, version 3 or later** (`LICENSE`). In
short:

- **You may use it inside the company, for any work, also commercial.** Renders and videos made with it are yours; the
  licence puts no claim on them.
- **Changes kept inside the company need not be published.** The GPL's duties start when you **give the program
  (changed or not) to others outside the company** – customers, partners, another company: then they get the source
  code, under the same licence, and the licence text. Giving it to your own employees or contractors working for you
  on your behalf is the company's own use.
- Using the Fresing **name and logo** for a changed version is not covered: a changed copy given to others has its own
  name (see `THIRD-PARTY-NOTICES.md`, brand note).
- **No warranty** (GPL sections 15 and 16): the program is given as it is, without a promise that it fits a purpose.
- The libraries in it (Blender, OpenCascade, Manifold, three.js …) have their own licences, all of which allow this use:
  `THIRD-PARTY-NOTICES.md`.
- The GPL's own questions and answers: https://www.gnu.org/licenses/gpl-faq.html

## Lifting plans

The section **8 Lifting plan** is a **planning aid**. It checks a plan only against the data entered in it – not against the
real equipment, ground or load. **The competent person's checks and the maker's real load charts decide**, and the plan
must be approved by the competent person (appointed person, lift director) before any lift. The cranes that come with
the app are **invented classes with SAMPLE charts** ("SAMPLE – not for real lifts"); a real lift needs the real crane's
own chart entered. The app never calls a lift "safe". See the user guide, chapter 8.

## Reporting problems without leaking models

The repository is public. Bug reports and ideas: issues on GitHub, **without** confidential models, part names or
screenshots (`CONTRIBUTING.md`; the form has a tick for it). A security problem, or a problem that only shows with a
confidential model: GitHub's private report form (`SECURITY.md`), never a public issue.

## Support, training and custom work

Through **Fresing** (https://fresing.nl). Support, training for your team and work made to your needs are not part of the
free software; ask Fresing.
