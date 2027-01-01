<a id="queue"></a>
## 7 Render queue – render in the background

<img class="panel" src="img/panel_7_queue.png" alt="7 Render queue">

The queue renders pictures and videos with a second copy of the app in the background. Keep working,
or close the app and let it run overnight. To queue a film for later, select it in **6 Animation**, then open
**7 Render queue** and click the button with the animation’s name. It shows as waiting. Click **Start queue**
to render the waiting jobs or pick **Start later**.

<a id="queue-pc"></a>
**One queue for the whole PC.** Jobs you add in any project wait in the same list: open another project and its
jobs join the same queue, and one **Start queue** (or one start at 22:00) renders them all, one after the other.
When the list holds jobs of more than one project, every row ends with its project's name ("Turntable · crane"), and
the box under the list says which project a job belongs to. A job of another project can be **removed** (**−**) or
**moved** up or down (**▲** / **▼** – the queue renders from the top), but it is changed only in its own project.
Each job takes a copy of its project at the moment you add it, so it renders the project as it was then, also when
you close the project or keep working on it (the project you have open when the queue starts renders as it is at
that moment, as before). A project moved or deleted before its job's turn: that job shows **Failed** with one line
("The project 'crane' was moved or deleted before its turn …") and the other jobs go on.

**Sharing a project.** The list stays on this PC. On another PC you see that PC's queue. To share a project
saved with an older version, use **Save Copy** here and send the new copy. You can leave every job waiting.
Earlier files and backups still hold whatever the old version saved.

<a id="kit-films"></a>
**A demo kit's films.** A [demo kit](#demo-kits) may end with its films for the queue. When **Make it** is done they
wait in this PC's queue like jobs you added ("1 film of the demo is waiting in the render queue …"): **Start queue**
renders them from the kit's project file, as any job. They come in **once** – opening the demo project again adds
nothing, and a job you removed or rendered does not come back. Making the demo again replaces its films that were
still waiting. A kit without films adds nothing.
A project you have not saved yet keeps its own jobs (two unsaved projects never mix them up), and **Save As** takes
the project's jobs along to its new name. In the **Client view** the queue's buttons change only the open project's
own jobs: other projects' rows are grey, and **Stop now** stops only this project's jobs while the others go on.

**When the queue's file is busy.** The PC's queue is one small file. If another window, a backup program or a virus
scan holds it for a moment, a click says "The render queue is busy – try again in a moment" and the list stays as it
was: the queue is never emptied by it. A damaged file is read again from its backup copy (`queue.json.bak` beside
it); only when that is damaged too is it kept aside as `queue.json.damaged`, and one line says the queue starts
again empty.

**Memory first.** Before **Start queue** or **Start now** the app works out the memory the background renderer needs
from the open app's current or peak use. For other projects it estimates from the file size plus room for
the renderer. A small saved file can need much more memory when opened. If the estimate exceeds the free
memory, the app asks first – **Start anyway**, or **Later** to close other programs or render tonight with the app closed.

**Clashes first.** A film that was not checked for clashes since you last changed it is checked before the queue
starts; the render goes on by itself when there are none ([Clashes before the render](#clash-before-render)).

**Room on the disk.** Before a long render the app looks at the room where the video goes: "The videos may not fit on D: –
about 3 GB needed, 1.2 GB free". It is an estimate and never stops you: the queue starts all the same. When the disk
does get full, the job stops and says so – "Stopped: the disk is full (D:)". The frames made so far are kept: make room,
click **Render again** on its row, and it goes on where it stopped. Every frame is opened again after it is saved, and a job that goes
on looks at the frames that are there: one that is cut off is rendered again, also in a job started before this version. A
video that did not come out whole is never called made; the job says **Failed** with the reason, and **Render
again** makes it again from the frames.

- **Current view** adds a picture of the model exactly as the view shows it now, from the active camera.
  The picture keeps that camera position, lens and paint selection, even if you change them before starting the queue.
  In a built animation that is the frame you are on: its pose, the parts hidden at that moment and the
  camera where it is at that frame, the sea, vessel motion, rain and snow of that frame, and everything that follows the
  parts: a cable in the ground, chains, the ground dug so far, a load that swings. Leave the animation as it is until the
  picture is made. If you change its steps and build it again, the parts still stand as you saw them, but what follows them
  is worked out for that pose alone; the job's message then says "'…' was changed since this picture was added".
  A changed drive can put a moving part in a different place. The row warns you if a drive changed
  after you added the picture. Check the view and add it again if needed.
  **All scenes** adds one
  per saved scene; a scene that is already waiting is left out (the message says how many).
  **Animation '…'** adds the animation selected in 6 Animation without starting it – for the night, with the others.
  **Render animation** in 6 (and in Make > Animation) starts its video at once.
- Every click says where the job went, in the status bar of the window you clicked in: "Added to 7 Render queue – 2
  jobs before it". A second click on a video, time test or saved scene that is still waiting or rendering adds no
  copy: "Already in the queue (place 2)". A job added while the queue runs waits for the next **Start queue** (the
  running queue renders the jobs it started with), and the message says so.
- Each row shows its quality, its height in pixels and how far it is: "Draft 540p · 23 % · 6 min" while it renders
  (6 minutes left), "Final 1080p · 2nd" while it waits (second in line). Click a job: the box under the list says the
  whole size saved ("Draft · 960 × 540" – Draft saves half the size) and, for a waiting job, what it waits behind
  ("Waiting behind 1 picture – the one rendering now has about 6 min left").
- **Every paint scheme** (a fold under it): the same video or picture in every colour option, for a customer,
  rendered overnight in one go. Tick the paint schemes (saved in 3 Looks > Paint schemes; **All** / **None** tick
  them all or none), then click **Animation** (the animation selected in 6 Animation) or **Current view**. The
  queue gets one job per ticked scheme, named "Animation: Boom up in Blue"; each file gets the scheme's name at the
  end ("crane_Boom_up_Blue_1920x1080_final_….mp4", a picture "crane_Camera_1920x1080_Blue.png"). The scheme is only set inside the background render: your
  project keeps the colours it has. Then **Start queue**, or **Start later** for the night. A scheme deleted before
  its job renders makes that job **Failed** (never a video in the wrong colours).
- **Start queue** starts rendering every job that waits. While a film's first picture renders, its row says how far
  that picture is ("picture 1 · 40 %"), and the box "Rendering picture 1 of 240, 40 %"; from then on the row counts
  the film. **Start queue** while the queue already runs says "The queue is running – 3 jobs left".
- <a id="queue-stop"></a>**Stopping, and Render again.** **Stop now** stops only the job that renders (the frame being
  rendered is lost); **Stop after this frame** finishes the frame first (the button then reads "Stopping after
  this frame…" and the panel's title "stopping…"). The queue ends there and the other jobs stay **waiting** for the
  next **Start queue**. A stopped or failed job stays so until you start it yourself: click the round arrow in its row,
  or **Render again** in its box. While another job renders, the job waits for the next **Start queue**. With
  **Start later** set, it waits with the others until the set time. Otherwise only this job starts at once.
  To continue after a power cut, select the failed film and click **Retry and start waiting jobs**.
  This puts that film back in line and starts the waiting jobs in order. Other failed or stopped jobs stay out.
  Once the local renderer has started making pictures, the box shows how many are there after a stop,
  for example “2 pictures are there, 3 to go”. The queue checks them again when it starts.
  **Start now** starts **all** waiting jobs. **Start queue** leaves stopped and failed jobs out, and the panel
  says so: "2 stopped jobs are left out". **Render again** continues a video where it stopped. If you changed
  anything the picture shows in between – a step, a look, the UV map used by a texture, a lamp, the camera, the water, a unit in a label, or the
  **content of a picture file** under the same name – the video starts again from the first frame, so a video never
  mixes old and new frames (the job's message says so). What no picture shows (music, the folder of your renders, another
  animation, a picture file moved elsewhere) keeps the frames.
- **A new name goes on too.** You may save the project for the first time, or under another name (**Save As**), after the
  video was started: **Render again** makes only the frames that are missing. The frames and the video then go into a folder
  of the new name, beside the new project. The frames made before are there as well, and the old folder stays as it is.
  If the old folder changes films while the pictures are copied or its record cannot be read, the queue
  leaves those pictures out.
- **A file name for the customer.** Select the finished MP4 in **7 Render queue**, click **Save customer copy**
  and choose a folder and name, for example **Mail.mp4**. The project name stays out of the copy's file name.
  If that name is taken, the copy gets a number. The video itself stays the same, including any title or logo.
- **An old frame that is open elsewhere.** When a video starts again from the first frame, its old frames are removed
  first. If one cannot be removed – it is open in another program, or write-protected – the job stops and names the file
  ("the older picture frame_0002.png in the folder … could not be removed"). Close it there and click **Render again**.
- **When it is ready.** After a [Time test](#queue-time-test) of a film, every waiting row of that film says how long
  it takes ("Final 1080p · 2nd · 17 min"), and under **Start queue** stands "Ready about 05:40" – all waiting jobs
  together, with the rests of the graphics card. Before you start it says "if started now". A job whose time nobody
  measured yet is not in it, and the line says how many: "without 1 job whose time is not known".
- **Start later** (under the list): pick **In …** and set hours and minutes (0–12 h), or **At …** and a clock
  time (today, or tomorrow when it has passed), then click **Start later**. The panel shows "Starts in 2 h 14 min –
  at 18:30" with **Start now** (starts at once) and **Cancel**. **The PC must stay on** until the time comes.
  Opening, closing or switching projects keeps the start (it belongs to the PC's queue, not to a project). Closing
  the app with **Ctrl+Q** or **File > Quit** asks "3 jobs wait for 22:00 – keep the start?": **Keep the start and
  quit** starts the background renderer now, and it waits for 22:00 by itself (the app may stay closed; **Stop now**
  in the queue cancels it when the app is open again); **Cancel the start and quit** drops it. Closing the window
  with its **×** cannot ask: then the start is kept. With a render still running when you quit, the later start is
  kept too: the question says "A render is still running: the jobs that wait start after it, at 22:00 at the
  earliest", and the new renderer waits for the running one to finish. While it waits, Windows does not go to sleep by itself (shutting
  the PC down or closing the lid still stops it). Saving the project, also under a new name (**Save As**), keeps the
  delayed start.
  At the time it does exactly what **Start queue** does; if a render is still going then (a time test of the day),
  it starts as soon as that one has finished. The same while a **House bake**, a **Web 3D model** export or a
  **Clash check** runs: they change the project for a while (temporary objects, the weather, hidden parts), so the
  queue waits for them, and **Start queue** says "… is running: start the queue when it is done". Save the project
  after such a job too: saving while it runs keeps its temporary state in the file (the app says so).
  While one of them runs, **Ctrl+Z** does nothing ("Undo is off while … runs"): press **Cancel** (or Esc) first.
- **Render animation** and **Time test** while a delayed start waits ask first: **Render this video now** (only
  that job starts now; the others still start at the set time) or **With the others at 22:00** (it joins the list and
  starts with them). **Start now** starts them all at once and drops the set time – its tooltip and message say so.
  **Update now** is refused while a delayed start waits: cancel it, or update when the queue has finished.
- Click a job to see its progress and messages; when it is done, **Open** plays or opens it and
  **Show in folder** opens Explorer with the file selected. A row **Time test · …** made no video, only one test
  picture: press **Render animation** for the video.
- **−** removes the selected job, also a waiting one while the queue runs (the queue then leaves it out) and after
  **Stop now** (it does not come back).
  The brush removes all finished jobs.
- **Open log (time per frame, errors)** shows where a job stopped and why. A picture whose saved scene was deleted, or a
  renderer that could not start, shows as **Failed** with the reason.
- The queue belongs to the PC: open another project while it renders and the list still shows it rendering (also
  after closing and starting the app again). There is only ever one renderer, so two queues never share the graphics
  card. The list itself is kept in the app's settings folder, not in a project. Files typed as `//…` (next to the
  project: 360° photo, logo, font, music, pictures) are found by the queue too.
- A video's sharp spot stays on its part, also when the part moves during the video or the start scene
  puts it elsewhere.

<a id="render-pace"></a>
### Rendering over night: a quieter graphics card

A long render keeps the graphics card at full power for hours: hot and loud. The app can make it rest between frames,
wait when it gets too hot, go quieter at night by itself, and put the PC to sleep or shut it down when the queue is
done. Nothing of this is stored in a project: it is your own setting on this PC.

**Your standard:** Fresing > **Settings** > **General**, under **Graphics card while rendering**:

- **Load** (40–100 %): how hard the card works. At 50 % it rests after each frame as long as the frame took, so the
  render takes about twice as long. 100 % = no rests.
- **Max temperature** (70–85 °C): before each frame the app reads the card's temperature; when it is hotter, it waits
  until the card is 3 °C cooler (at 80 °C it goes on at 77 °C). This needs an NVIDIA card (the app reads it with
  `nvidia-smi`, which comes with the driver). Without one the limit is off, and the app says so once.
- **Quiet hours** (for example **From** 22:00 **To** 07:00, across midnight) with their own **Load** and **Max
  temperature**. A render switches by itself when the quiet hours begin or end, also in the middle of a video.
- **When the queue is done**: **Nothing**, **Sleep** or **Shut down** – your standard for the render queue.
- **Back to full speed** sets all of it back.

**For one render:** the question before a long render (a video, the render queue) has a row for **Full speed** and
one for **Quiet** (the quiet hours' load and temperature at every hour) beside your standard, each with its expected
time – the rests are counted in.

**In 7 Render queue:** each job keeps the limits it was added with; the job's box says "Graphics card: 70 % · quiet
22:00–07:00" and **Change** picks another for a job that still waits. The row ends with the few words ("70 % ·
quiet"). While it rests, the job's line says why ("resting – quiet hours, 60 %", "waiting for the card to cool: 84
°C"); the time left counts the rests, and **Stop** works at once, also during a rest. A job added by an older version
renders at full speed (its box says so). A picture rendered in the app (not in the queue) only waits for the
temperature: when the card is too hot it asks **Wait**, **Start now anyway** or **Cancel**.

**When done** (under the list) is the choice for this queue: it starts as your standard and is used once.
**Sleep** and **Shut down** only happen after the **whole** queue that **Start queue** (or a start at a set time)
began has finished – never after **Stop** or a failed job, never after **Render animation**, **Time test** or
**Current view** started by itself, never while other jobs still wait in the list (the night's jobs) or another render
is still going. First the queue shows "The PC shuts down at 06:12" for 2 minutes: **Cancel** there keeps the PC on,
and so does a new render started in that time.

**Your unsaved work is safe.** The app cannot answer Windows' "close this program?", so before it shuts the PC down
the queue asks every open Fresing Render window itself – at the start of the 2 minutes, every second during them and
once more at the end. A window with **unsaved work** keeps the PC on (a **Sleep** keeps your work in memory, so it may
still sleep), and a window that is busy with a long job – a render, a Web 3D export, a clash check, a House bake –
keeps it on before a sleep too. The queue then says why under **When done**: "The PC stayed on: an open Fresing
Render window has unsaved work ('crane.blend')". Save your work before you leave the PC, or close the app. Other
programs are not asked by the app: Windows' own shut-down (never forced) lets programs that ask about unsaved work
keep the PC on.

The **Time test** always renders at full speed, so it measures the card itself.

<a id="render-server"></a>
### Render on a server of your own

A **render server** is a second computer of your own with one or more graphics cards. It renders for this PC: your PC stays
free, and a film is shared over all the cards of the server. Without one nothing changes: everything renders on this PC.

<img class="panel" src="img/settings_render_server.png" alt="Fresing Settings, tab General: Render server with Address, Key, Test the connection, Remove and what the server answered">
<img class="panel" src="img/panel_7_queue_server.png" alt="7 Render queue with a render server set up: Render on This PC or The server, and how much goes there">

**Set it up once on each PC.** You need the server's **address** and **your own key**; whoever set up the server gives you both.

1. Open Fresing > **Settings** > **General** and go down to **Render server**.
2. Type the **Address**. Paste your **Key**.
3. Click **Save and test the connection**. After a few seconds it says how many graphics cards the server has, how much
   space is free and whether it has **your version of the app**. If not, it says in words what is wrong.

The key is saved on this PC and **never shown again**. A new key: paste it and test again. **Remove** deletes the address and
the key on this PC; everything renders here again.

**Render there.** With a server set up, **7 Render queue** has the row **Render on: This PC · The server**. Pick
**The server** and press **Start queue** as always. **Render animation**, **Time test** and **Render again** go there too.

**Check the files first.** After checking the connection the app shows **Files for the render server**. Check the address,
the project copies and each outside file. The list shows full paths and sizes in bytes. Use **Page** for a long list.
**If needed** marks earlier frames that might save rendering time. Click **Send** to start the transfer or **Cancel** to
leave the jobs waiting. For a delayed start, keep the app open to check the list at the start time. If you quit before
then and keep the start, this PC renders it. A run already sent can carry on with the app closed.

- **What goes there** includes a full copy of each project in this run. Names, paths and packed files inside it stay
  in that copy. The app selects outside files for the jobs starting together. A print logo or STEP file chosen for
  import stays here unless the picture uses that file too. Check the list for extra files when a film's length or a
  texture's frame number can change. The earlier size estimate above **Start queue** covers the whole project.
  Files the server already has can make the transfer smaller. Of a numbered row of pictures
  the app uses the same number of leading zeros as Blender. When you resume a film, the server asks for earlier frames
  only after it knows the film and its length. The PC sends matching pictures missing from the requested range.
- **What is deleted there:** a render as soon as everything is back on this PC, the project's files 7 days after their last
  use. Tick **Delete it there at once when it is done** to delete those at once too; the next render then sends everything again.
  Files of your other projects stay. Could something not be deleted? The job's box says so, and the server tries again by itself.
- **While it renders** the list, the bar and the buttons are the same as for a render on this PC. The job's box also says how much
  is sent and which card has made how many frames. Every finished frame comes to this PC at once, into the usual folder.
- **Stop after this frame**: every card finishes its frame, and those frames still come back. **Stop now**: the frames being
  made are lost. In both cases the frames that are here stay, and **Render again** goes on from there. The server does not answer? Press
  **Stop now** a second time: this PC stops waiting. The next time you connect to the same server with the same
  user name, the app sends the stop. You can use **Test the connection** to do this.
- **You may close the app or switch this PC off:** the server goes on. The frames come when the app is open again.
- **Before it says "Saved"**, the PC reads back every picture and checks its contents. The server waits for matching
  checksums before it deletes the render, even after either computer restarts. An unconfirmed render stays on the server
  beyond the seven days for unused project files. If the job names a missing picture, check the disk space and access
  to both folders, then press **Render again**. If a file arrives shorter than the server promised on all three
  tries, the job names the damaged file and the server keeps the render.
- **Earlier files** with the same frame names go into a separate folder inside the film folder. The job tells you where.
  If a folder is a link, pick a folder you can write to directly and press **Render again**.
- **The server is away** (switched off, no network): the job says since when it does not answer and keeps trying. It goes on by itself.
- **When done > Sleep** or **Shut down** does not count here: this PC does not sleep or shut down by itself after a render on
  the server. The [graphics card's limits](#render-pace) of this PC do not count on the server either.

**When the server does not take a job**, the job's box says why, with the button **Render it on this PC**: it renders that one
job here and leaves **Render on** as it is. The server refuses a project with parts linked from another Blender file, with water
or smoke baked by Blender's own tools, or one that runs its own Python scripts.

**A job you added before the server was set up** cannot go there yet, because the app does not know which files it uses. Its box says
so: **Open its project** opens it. Then add the job again. If a copy has an older list without the uses of its files,
open that project and add the job again too.

**Is it safe?** The app sends only to an address in your own network or VPN; a public address is refused. The app does not
encrypt the connection itself: use a VPN between the two when others can listen in on the network.

