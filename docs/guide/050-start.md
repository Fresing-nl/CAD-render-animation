<a id="start"></a>
## Getting started: your first render

<a id="install"></a>
### Install (once per PC)

1. Unzip the installer folder (FresingRender-…-windows.zip) anywhere, for example in Downloads.
2. Double-click **Install.bat**. If Windows says "Windows protected your PC", click **More info**, then
   **Run anyway**. Leave the installer window open until it finishes. The installer also puts the
   [Fresing assets pack](#assets-pack) beside the app – Fresing's own looks, a download of its own (it says how many MB);
   on a PC without internet put `FresingAssets-<version>.zip` (from the pack's release page) next to Install.bat first.
   When the pack cannot be had the app is installed anyway, with its built-in looks, and offers the pack in Fresing
   Settings > Updates.
3. Start **Fresing Render** from the Desktop: the shortcut, the Start menu, the window and the taskbar show the
   Fresing **Fr** (the white F with its green swoosh and an r), and the start-up screen carries the Fresing logo. Right-click the taskbar icon
   > **Pin to taskbar** to keep it there. (A PC that had the app before 0.2.136 gets the new icon at the first
   start after **Update now**; if a pinned taskbar icon still shows Blender's, unpin it and pin it again.)
   Task Manager shows the app as **Fresing Render** too: the shortcuts start `Fresing Render.exe`, Blender's own
   program under the app's name and icon, which the app makes next to `blender.exe` (at the first start after
   **Update now** on a PC that had an older version). If Fresing Render ever does not start from its shortcut – a
   virus scanner can remove that copy – use **Safe start** in the app's Tools folder (below): it starts
   the app with Blender's own program, and Task Manager says "Blender" then. While Windows 11's *Smart App Control* is
   on, the app always works this way (that setting blocks programs without a signature).
   Task Manager also says "Blender" while the **self-test** or a **PC check** runs: those short diagnostic runs
   use Blender's own program in a console window on purpose. With *Smart App Control* on, only a signed app could
   change this; the app is not signed yet.
4. Once, recommended: in the app **Fresing > Tools and checks > Run the self-test**. After a few minutes
   "Fresing Render self-test.txt" appears on the Desktop; every line should start with `[ OK ]`
   (see [Troubleshooting](#troubleshooting)).
5. To test every function on your PC (after each update too): **Fresing > Tools and checks > PC check…**
   ([The PC check](#pc-check)).

<a id="tools-and-checks"></a>
#### One shortcut: everything else is in the app and in its Tools folder

The Desktop and the Start menu hold one shortcut only: **Fresing Render**. Everything else is in the app, in the
**Fresing** menu (top bar, after Help) > **Tools and checks**:

- **Run the self-test** – checks the installation in its own window; the report lands on the Desktop.
- **PC check…** – tests every function on this PC ([The PC check](#pc-check)).
- **Record what is slow…** – [time a slow view or click](#speed-recorder).
- **Open the app folder** – opens the **Tools** folder of the app in Explorer
  (`%LOCALAPPDATA%\FresingRender\Tools`). It holds the same things as shortcuts, all with the Fresing **Fr** icon:
  **Self test**, **PC check (quick)**, **PC check (full)**, **PC check (heavy)**, **PC check (stress)**, **Safe
  start** and **User guide**. Drop a STEP file on the quick, full or heavy PC check shortcut there to test your own
  model too.

A PC that had an older version gets this at its first start after **Update now**: the extra shortcuts on the Desktop
and in the Start menu (the folder "Fresing Render" with the self-test, the PC checks, safe start and the user guide)
are removed and made in the Tools folder. Only shortcuts that start this install are removed; a shortcut of your own
is left alone. (Install.bat does the same.)

<a id="remove"></a>
**Remove Fresing Render:** Windows **Settings > Apps > Installed apps > Fresing Render > ⋯ > Uninstall**. A window shows
what is removed and says that your projects, renders and backups stay; close Fresing Render first. The entry shows the
installed version and size, and **Update now** keeps it right. (An older install gets the entry at its next start.)
Two more ways, both the same – these two first ask **"Remove Fresing Render from this PC? Your projects, renders and
backups are kept. (Y/N)"**: press **Y** to remove it; **N**, Esc or closing the window removes nothing (a double-click
by mistake next to Fresing Render.exe is harmless):

- double-click **Uninstall Fresing Render** in the install folder (`%LOCALAPPDATA%\FresingRender`) or next to
  **Fresing Render.exe** in its Blender folder – there when the installer folder is long deleted (an older install
  gets it at its next start);
- double-click **Uninstall.bat** in the installer folder.

The Fresing assets pack goes with the app. Files you put into its folder yourself are asked about (Y removes them too);
without an answer – and from Settings > Installed apps when you do not press Y – they are kept in **Documents\Fresing
Render\Own files from Fresing Assets**.

**Files of your own in the install folder stay.** A project, a render or a folder you saved there (also in Blender's
folder) is not removed: it stays where it is, and the window says how many files stayed and names them. Only what the
app put there goes, and only while it is as the app wrote it: a file of the app that you saved over stays too. The app's
settings go, with the presets and set-ups you saved in it. Other add-ons you installed in this Blender stay. If the window
says that a folder could not be read, it stayed whole: restart the PC and uninstall again. When the assets pack's list is damaged, every file in its folder is kept in Documents, because
yours cannot be told from the pack's.

README.txt in the installer folder has the details: company PCs, updates, removing the app.

<a id="speed-recorder"></a>
### Record what is slow in the view or menus

1. Open **Fresing > Tools and checks > Record what is slow…**.
2. Click **Start**. If the delay just happened, choose **The last 30 seconds were slow** and go to step 4.
3. Work as usual for a minute. Click **Stop** beside the seconds at the top of the view. Recording stops by itself after five minutes.
4. Read the speed and the ten longest waits over 50 milliseconds. Higher peaks mean longer waits. If you closed the page, open the recorder again and choose **Last recording**.
5. Click **Save for Fresing…** and choose a new zip file. Open **speed.json** inside to read it before you decide whether to send it.

The file contains timings, counts and the names of app functions. It leaves out part names, paths, places, coordinates and screen pictures. Nothing is sent automatically.

<a id="updates"></a>
### Updates: one click

New versions come to the app by themselves. A few seconds after the app starts it looks on GitHub for
a newer version. When there is one, **Update available** appears at the top of the left panel:

<img class="panel" src="img/panel_update.png" alt="Update available, with Update now">

1. Open **What's new** to read what changed (it is the same text as on the release page).
2. Click **Update now**. A small window asks:
   - **No unsaved changes:** click **Update now** again.
   - **Unsaved changes in a saved project:** **Save and update** saves them first. **Update without
     saving** leaves them out: the app opens again with the project as you last saved it – the changes
     since then are lost.
   - **Unsaved changes in a project that was never saved:** **Save as… and update** opens Save As; choose
     a name and a folder, and the update goes on by itself once it is saved (Cancel in Save As: nothing
     happens, **Update now** stays). **Update without saving**: the app opens again empty – this project
     is not kept as a project file.
   - With automatic backups on ([Backups](#backups)), **Update without saving** first keeps **one backup
     copy** of the work as it was (the window says "A backup copy is kept"). The next start does not ask to
     restore it – you chose not to keep it –, but it is in **Fresing > Restore a backup…** if you need it.
   - **Cancel** closes the window; nothing is downloaded or changed.
3. The app downloads the update and follows your save choice before it closes. It installs the update and opens
   again. A small window **Fresing Render update**
   shows each step meanwhile, also while the app is closed ([The update window](#update-window)).
4. At the top of the left panel it says **Updated to …**, with what's new. **Close** hides it.

<img class="panel" src="img/panel_update_done.png" alt="Updated to, after the update">

- **Later** hides the notice until the app starts again. **Help > Check for Fresing Render updates**
  asks at any time.
- While the render queue runs or a STEP file is being imported, the update waits until you start it again.
- **Update now refuses** (it says why in a red line, the button stays) when:
  - a colleague has the same project open ("In use by …", [1 Import](#import)): the update saves the
    project before closing and would save over their work. Use **File > Save As** (a new name) or open
    another project, then **Update now**;
  - the project is also open in a second Fresing Render window, or another Fresing Render still runs (a
    second window, a queued render, the PC check): close it first;
  - a model for 3D printing or a STEP file of library parts is still being made: wait until it is in its folder, or
    cancel it (**Esc**).
- **When an update fails** the app opens again with the old version and says **The update did not
  work**, with the reason. It works as before; press **Update now** again later. Even when Windows held
  a file so the new version could not be put in place, or another version than the offered one came out, the app
  puts the old version back first, so the Fresing tab is always there. For that it keeps a safety copy during the
  update: when there is no room for it on the disk, nothing is changed and the message says so – make room, then
  press **Update now** again. If the PC was switched off during an update, the next start of
  Fresing Render finds that out by itself. When the files are not whole, the app closes once, puts the whole old version
  back and opens again (well under a minute); then press **Update now** again. **Install.bat** does the same before it installs.
- Your projects, renders, templates and settings stay as they are.
- Versions before 0.2.16 cannot do this yet: run the newest installer once over them
  ([Install](#start)). A version that needs a newer Blender also comes as an installer; the app then
  says so and links to its release page.
- **Updated to … – not all of it**: the new version works, but its layout files could not be written. The app
  tries again at every start; if the message comes back, run Install.bat of that version.
- If **Check now** or **Update now** says online access is off: click **Allow online access** in **Fresing > Settings… > Updates**
  ([Allow online access](#allow-online)).
- After an update's restart the questions come one at a time: first the one about work that was never saved
  (if there is any), then **What's new**. The "What's new" fold in the left panel starts folded.
- The check needs internet access to github.com. Switch it off in **Fresing > Settings… > Updates > Check for
  updates at start-up**.
- After an update, run the **PC check** once: it tests every main function of the new version on your PC
  ([The PC check](#pc-check)).

<a id="navigate"></a>
### Moving around in the view with or without a middle mouse button

To zoom without a middle mouse button, drag the magnifier at the top right of the view.

| To | Mouse | Without a middle mouse button |
| --- | --- | --- |
| Turn the view (about the part under the pointer) | hold the wheel (middle button) and drag | drag the coloured axis ball, top right of the view |
| Slide the view | <kbd>Shift</kbd> + wheel button, drag | drag the hand icon under the axis ball |
| Zoom (into what the pointer is on) | turn the wheel | drag the magnifier icon |
| Zoom to what is selected | numpad <kbd>.</kbd> | **Zoom to it** in 2 Structure |
| The whole model in view | double-click the wheel button, or <kbd>Home</kbd> | the four-corners button at the right end of the view's header |

How the wheel and the drag follow the pointer: [Zoom and turn where the pointer is](#view-pointer). In Full access
<kbd>Home</kbd> is Blender's View > Frame All (everything, the sea too).

<a id="first-render"></a>
### Your first render

<img class="panel" src="img/panel_1_import_start.png" alt="1 Import before the first import">

1. Click **1 Import** in the right-hand Fresing panel. Leave **Detail** on **Normal**. Leave **Up axis** on
   **Z up** if your CAD model uses Z for height. Choose **Y up** if it uses Y.
2. Click **Import STEP…**, choose your STEP file and click **Import STEP** in the file window. In **Import
   settings**, click **Continue** to use the defaults. If you have told the app to skip that window, it starts
   importing as soon as you choose the file. The model appears in the view when the progress bar finishes.
3. Save the project: **File > Save As**, in the folder of the job. Renders then go to a folder
   "Renders" next to the project file.
4. Look at the header of **3 Looks**. Most parts already have a material. Red "… unsorted"? That can
   wait for a first try; [3 Looks](#looks) explains it.
5. In **5 Scene & Render**, click a **Light look**: **Product studio** looks good straight away. The
   import has already added a camera ("Iso front-right").
6. Under **Image size & render**: Format **Presentation 16:9**, Size **HD (1080p)**, Quality
   **Preview** for a quick first look. Click **Render image**.
7. A render window opens and the picture builds up. Wait for **Saved: …**. **Open** and **Show in folder**
   appear under **Render image**. If it says **Not saved: …**, click **Save picture…** and choose a folder and name.

For a better picture: Quality **Final**, another camera angle (**3/4 hero, low** under **Camera**, or
turn the view and click **Where I look now**), and **Live preview** to judge the light first.

