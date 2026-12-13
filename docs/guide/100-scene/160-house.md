<a id="house"></a>
### House from House Planner

<img class="panel" src="img/panel_5_house.png" alt="House from House Planner">

House Planner plans the house; Fresing Render bakes its light. House Planner exports the house with a list of
**moments** to bake (for example a summer morning, a summer evening, a winter afternoon and a winter night) and the
photos it wants. Fresing Render bakes the light of every moment with Cycles – the sun and sky of that moment, the
lamps that are on, the snow of that season – and saves it all in one **bake package**. House Planner opens that
package and shows the baked light at once, also on a phone, and switching between the moments is instant.

The example below is the made-up example house that comes with the app (`example-house.hpscene` in the app's data
folder): three storeys, a gable roof with windows and doors, furnished rooms, a terrace and a planted garden, six
moments in summer and winter. (The small brick-box `sample-house.hpscene` is kept for the tests.)

1. In House Planner: **Export to Fresing Render**. It saves a `.hpscene` file.
2. In Fresing Render: **File > Import House Planner scene…** (in Full access: File > Import > House Planner scene
   (.hpscene)…) and pick that file. The house comes in
   with its rooms, furniture, lamps and plot; it is saved next to your project in a folder "<house> house". Save the
   project first, so the files land next to it. Importing again replaces the house (a new export of the same house
   lines up with the old one).
3. Open **5 Scene & Render > House from House Planner**. It shows the house's title and plan version, the light
   House Planner asked for (**Soft light baked, sun live** or **Everything baked**) and the quality – these are set in
   House Planner's export dialog, not here.
4. Under **Moments to bake**, each season with its moments. The **eye** button (Preview) shows a moment in the view: the sun stands
   exactly where House Planner put it, the clouds and haze of that moment, the season's wet or snowy look, the lamps
   it switches on, bare trees in winter. Switch the 3D view to **Rendered** to see the light. (It sets 5 Scene &
   Render > Weather & time for you.)
5. The line above the button says how long the bake will take on this PC (the graphics card is an estimate).
6. Click **Bake and export…**. The panel shows how far it is; **Cancel** or Esc stops it, and then nothing is saved.
   It bakes every moment, the storeys House Planner wants to see from above with the floors above them left out, a
   snow layer on the roof and the plot for each snowy season, and renders the photos and turntable videos in the
   list.
7. When it is done, the panel shows how long it took and how big the file is. **Show in folder** shows
   `<house>.hpbake` next to your project: open it in House Planner (**Import bake**). Notes from the bake (a
   surface that could not be baked, for example) are listed under it; House Planner shows them too.

**Good to know**

- **A machine next to the house:** import its STEP as usual. The house keeps the materials House Planner gave it –
  sorting (after an import, **Sort parts into groups**, a rule set, a paint scheme) only gives the machine's parts
  their looks.
- The project does not change when you bake: the weather, the camera and what is shown are put back afterwards.
- **Night** moments have no sun: the night sky with stars and the moon, and the lamps that are on. The package says
  how much brighter Fresing Render shows the night, so House Planner can show it the same way.
- **Soft light baked, sun live**: the sky's light and all bounced light are baked; House Planner adds the sun and its
  moving shadows itself. **Everything baked** bakes the sun's shadows too.
- A changed wall in House Planner after the bake: House Planner sees it (every surface carries a fingerprint of its
  shape) and shows live light there until you bake again.
- A house plan from a newer House Planner that Fresing Render cannot read is refused with a message saying which
  app to update; nothing in the project changes.

<a id="house-toolbox"></a>
#### A house from House Planner by itself

Instead of saving a `.hpscene`, importing it and sending the `.hpbake` back by hand, House Planner and Fresing Render
can hand the house to each other through the **Toolbox folder**: `C:\Users\<you>\Toolbox`. Fresing Render makes it
when it is installed (and at every start when it is missing); nothing goes over the internet – it is a plain folder on
your PC.

1. In House Planner: send the house to Fresing Render. Fresing Render may be open or closed; a closed one picks the
   house up when it starts.
2. Within a few seconds **the Fresing Render window comes forward** – restored if it was minimised – with a small box
   in its middle: **From House Planner: <house> – <version>**, with **Bake now** and **Not now**. If Windows does
   not let a program come forward by itself, **its taskbar button flashes** instead: click it and the box is there.
   The same box stays at the top of **5 Scene & Render > House from House Planner** (the panel shows even when your
   project has no house); click elsewhere to close the small box and use the panel's later.
3. Click **Bake now** when the PC can work for a while. Your project stays as it is: the house goes into **a scene of
   its own** ("House – <house>"), which the window shows while it bakes, with the progress and **Cancel** in the
   panel. House Planner shows the same progress.
4. When it is done, the bake package goes back to House Planner by itself, the house's scene is removed, the window
   shows your project again and the panel says **Sent back to House Planner**. House Planner shows the baked light.

**Good to know**

- **Not now** tells House Planner "You said not now in Fresing Render"; send the house again later.
- **A STEP file from Fresing ToolBox** arrives the same way: the window comes forward (or its taskbar button flashes)
  with **From Fresing ToolBox: <file>**, **Import now** and **Not now**. Import now imports it as File > Import does;
  a copy of the file is kept in `Documents\Fresing Render\From the Toolbox`.
- The window comes forward **once per file, only right after it was sent**: not for a file that was already waiting
  when Fresing Render started (it shows only in the panel), not in the Client view, and not while Fresing Render is
  busy with a render, bake or import (the box waits in the panel, and comes up if that ends within two minutes). The
  small box waits until you have finished a drag or another tool in the 3D view.
- While Fresing Render is busy with another long job (a house bake, a Web 3D export, a clash check, the render queue,
  a STEP import) the house waits and the panel says so; press Bake now when it is done.
- Cancel in House Planner stops the bake as Cancel here does; nothing is sent back.
- If House Planner cannot take the result, the package is kept in `Documents\Fresing Render\House bakes` and House
  Planner is told where.
- Fresing Render checks each file before it opens it (its name, its size, and by its content that it really is a house
  or a STEP file). Anything else is refused with a reason, which the sender shows; the panel shows one line about it.
- If House Planner is not reachable for a moment when the bake is done (another program holds its files), the panel
  says **Sending the bake back to House Planner …** and Fresing Render sends it by itself a few seconds later; the
  package waits in `Documents\Fresing Render\House bakes\Waiting to be sent` meanwhile. After half an hour it is
  kept in `House bakes` instead and House Planner is told where.
- **Update both on the same day.** House Planner and Fresing Render must use the same version of the Toolbox folder
  (today 0.2). When House Planner (or another Toolbox tool) is newer, the panel and the status bar say **The other
  Toolbox tools are newer than this Fresing Render – update Fresing Render to take houses from House Planner again**:
  update Fresing Render (Fresing > Check for updates, then Update now). A house an older House Planner sent is refused with "written by an
  older tool": update House Planner and send it again.
- **In the Client view** no house is taken: the panel says **Leave the Client view to bake the house waiting**. Pick
  another workspace in the **Workspace** row at the top of the side panel, then Bake now.
- Two Fresing Render windows open at once never take the same house: the one that took it keeps it. If that one is
  closed, the other takes the house over after about 5 minutes (a bake that was running then ends as "Fresing Render
  was closed while it worked on this"; send it again from House Planner).
- Until House Planner can send houses, `tools/toolbox_send.py <file.hpscene>` (in the source repository) sends one the
  same way. The Learning hub's stop "A house arrives by itself" uses a Toolbox folder of its own next to the tour.

