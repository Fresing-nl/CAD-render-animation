<a id="image-size"></a>
### Image size & render

<img class="panel" src="img/panel_5_output.png" alt="Image size & render">

1. **Format**: for screens (Presentation 16:9, Widescreen 21:9, Classic 4:3, Photo 3:2, Website square
   1:1, Social story 9:16, Upright 4:5 (LinkedIn, Instagram) – 1080 × 1350 –, Web banner 3:1), for print (Brochure A4, Flyer A5, Poster A3 and A2, US
   Letter) or **Custom size**. When a new format or orientation makes the picture narrower and the whole model was in
   the camera's picture, the camera moves back along its view until the whole model fits again (the line at the
   bottom says "Camera '…' moved back …"). A camera that showed only part of the model on purpose stays where it is.
2. **Size** for screen formats; **Resolution** (150 or 300 dpi) and **Bleed** for print; and
   **Orientation**. The line under it shows the size in pixels – the size that is saved: at **Draft** it says
   "1920 × 1080 px – Draft saves half: 960 × 540".
3. **Quality**: **Draft** (quick check, half size), **Preview**, **Final** (clean) or **Best** (very
   clean, slow). **Rounded edges** under it: a thin line of light along the parts' edges
   ([Rounded edges](#round-edges)).
4. **Live preview** (top left, on the [left panel](#left-panel)) shows real materials and light in the view; click
   again to switch it off. Use it to judge light and colours before you render.
5. **Render image**. A render window shows the picture building up; it is saved by itself. The line under the button
   – and the right end of the bar at the bottom of the window – says how long it still takes ("about 6 min left")
   once the first samples are done. **Open** and **Show in folder** appear under the button. When a project is not
   saved yet the line says "Saved to Pictures\Fresing Render (the project is not saved yet)".

**Stop a picture:** press **Esc** with the mouse over the picture, or click the **✕** beside
"Rendering… n %" at the bottom of the window. The line then says "Stopped – nothing saved": a stopped picture is never
saved as if it were done (**Save picture…** saves it as far as it came). The app takes clicks again at once. **Make > Picture** says before you start what you get
and how long it should take ("Final, 1920 × 1080 – about 6 min (from your last picture)"; the time shows once this PC
has rendered a picture), with **Draft first look** for a quick half-size picture first.

<a id="round-edges"></a>
**Rounded edges.** In CAD an edge is razor sharp. On a real part it never is, so a thin line of light runs along it. With
the tick on, pictures and videos in **Final** and **Best** show that line. It follows the picture: one to two pixels wide on
a whole machine, 1 mm in a close-up, less on parts smaller than 50 mm. The parts themselves do not change – sizes,
exports and the web 3D page stay as they are.

- **Where you see it:** not in Live preview, Draft and Preview; those stay as quick as they were.
- **What it costs:** up to about a quarter more render time.
- **What stays sharp:** glass, lamps, cables and hoses, and materials you made in Blender yourself.
- **Your older projects** keep the pictures they had: the tick is off there. Switch it on when you want it. A new
  project has it on.

<a id="save-picture"></a>
**Was it saved?** The top row of the picture's window and the line under **Render image** say the same:

- **Saving the picture…** – it is being written and read back; a big picture takes a few seconds.
- **Saved: …** – with **Open** and **Show in folder**. It says so only when the whole file is there. When its own folder
  did not take the picture (the disk is full, no permission, a drive or share that is gone) it goes to
  `Pictures\Fresing Render`, and the line says so with the reason.
- **Not saved: …** – with the reason, and **Save picture…**: pick a folder and a name. The picture gets the logo,
  labels and background a normal save gives it. When a picture of that name is there already the app asks: **Keep
  both** (the new one gets the next number, `Front_002.png`) or **Replace it**. A picture that is open in another program
  cannot be replaced: both are kept, and the line says so. The rendered picture is there until the next render or
  until you close the project.
- After Blender's own render (Render > Blender) nothing is saved by itself; **Save picture…** is there too.

**Videos, lists and sheets too.** A video from the queue is made beside its place, opened again and checked – its length,
the number of pictures, the sound – and only then put in place. An older one of that name stays until then; one that is
open in a player stays, and the new one gets the next number (`film_002.mp4`). See [the render queue](#queue) for a
disk that gets full. PDF sheets, parts lists and other lists are written beside their place first as well: when the disk
is full or the file is open in another program (Excel), the message says so and the older file is as it was. **Also save a
copy to** (Fresing Settings > Exports): when a copy did not get there, the picture's line, the video's job and the Web 3D
model's line say "the copy to … failed" with the reason; the file itself is saved.

**Files & graphics card** (the fold): **File** PNG (sharp; transparency possible) or JPEG (small
files); **Folder** (empty: "Renders" next to the saved project, or Pictures\Fresing Render while the
project is not saved yet); **Graphics card** (on: render on the graphics card; off: on the processor);
**Show in folder** opens the folder of your last picture or video with the file selected (nothing saved yet: the place
where the first one will go). The line above it names the folders: finished files and working files go to
[two folders](#renders-folder). A file is named after the project, the camera and the size, for example
`crane_Low_hero_1920x1080.png`; an earlier render is never overwritten (a number is added).

