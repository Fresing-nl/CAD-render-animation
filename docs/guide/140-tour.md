<a id="tour"></a>
## Learning hub – see every function work

After an update you want to see quickly that everything still works. The **Learning hub** is a set of small
projects, made from the app's own test models (a crane, a mill, a gantry, a cylinder, a scissor lift, a way
cover…), with every function already set up: numbered **stops**, from materials and painted faces through
joints, cylinders, hoses, drag chains and G-code to finished videos and the render queue. You look at each stop and say OK or Problem.
Since version 0.2.101 the test models look like small real machines – chamfered frames, ribs, rails, motors, real
bolts and screws – and the crane has a luffing cylinder that follows its boom (the boom stops where the cylinder does).

Only one group of stops is open at a time: opening a group closes the other, and picking a stop in another group
opens that group.

<img class="panel" src="img/panel_tour.png" alt="The Learning hub stops on the left panel: Go and Next, OK, Problem and Change note…, Find stop no., the stops in four groups">

**Make it (once per version)**
1. **Fresing > Open the Learning hub** (or **Help > Make the Learning hub…**, then **Make it**). A card in the middle
   of the 3D view says **Making the Learning hub**: how far it is ("project 4 of 23 – Crane"), about how long it still
   takes, and that you can keep working.

<img class="panel" src="img/hub_card_progress.png" alt="The card Making the Learning hub: a progress bar, project 1 of 5, the time left, Hide and Stop making it">

   **Hide** takes the card away (the bar goes on in the bottom-left corner and on the left panel, where **Show
   progress** brings the card back). **Stop making it** asks once; the projects made so far are kept, and making it
   again finishes the rest.
2. When it is ready, the card comes up again (also when it was hidden): **Open it now**, or **Later** (then
   **Fresing > Open the Learning hub**). If it could not be made, the card says what failed, where the log is, and
   offers **Try again**. Save your own project first: changes that are not saved are lost when another project opens.

<img class="panel" src="img/hub_card_ready.png" alt="The card The Learning hub is ready with Open it now and Later">

(Made from **Help > Test the app – OK / Problem…**, **Open it now** opens the tester's hub – with OK, Problem, Note…
and Copy results; **Try again** keeps it so. Made from the Fresing menu, Help's Make the Learning hub… or the Learn
window, it opens the learner's hub. While the backup question of a new start is on the screen, the card waits for it.)

**Next** above the list sets the next stop up at once (it opens that stop's project when needed) – no **Go** after it.
Picking a stop in the list only shows it; then press **Go**.

It goes to **Documents\Fresing Render\Learning hub**: "Learning hub 0.2.47.blend" (the crane, the one you open)
and a folder "Learning hub 0.2.47 files" with the other projects. It is made new for every version, so it always
shows what this version can do.

<a id="tour-test"></a>
**Test the app – OK / Problem…** (Help menu) is the tester's way in: it opens the Learning hub of this version (and
makes it first when it is not made yet) with **OK**, **Problem**, **Note…** and **Copy results**. A learner never sees
these; Fresing > Open the Learning hub opens the same stops without them.

**Go through the stops**
1. The **Learning hub stops** are on the left panel, under the Learning hub switch (only in a sample project). The stops are in four
   folds: **Look**, **Motion**, **Machining**, **Pictures and videos**; the numbers in brackets say how many
   you have marked.
2. Click a stop, or type its number in **Find stop no.** (above the list). Under the list you see what you should
   see and where the function is in the side panel. **Go** and **Next** stay in one box above the list, whatever the
   stop (for a tester OK, Problem and Note… too).
3. Click **Go**. The app opens the stop's project if needed, sets up its saved scene, builds and plays its
   animation, selects the part and looks through the camera. For functions with a linked side panel, Go opens it.
   Other stops point to a menu or a separate window. Save a copy before switching projects to keep your changes. Where a stop's project holds several models side by side
   (a hose model, a gantry with its chain and an A-frame with its rope; two weldments), the stop shows **only the model it is about**: the others are
   hidden in the view only and come back at the next stop – a saved project never keeps them hidden. Stops about
   all of them together (two copies, a crane with its load, the mill in its workshop) show everything. **Stops about a look** (materials, decals, weather, the sea,
   props…) turn **Live preview** on, so the look shows rendered; the next stop that does not need it turns it off again
   (unless you had it on yourself). The list says "Go turns Live preview on" under such a stop. The **web 3D model**
   stops make their file when you press Go (5 to 40 seconds) and the bottom line says where it went: the Learning hub's
   folder.
4. (**OK**, **Problem**, **Note…**, the marks count and **Copy results** show only when the hub was opened from
   **Help > Test the app – OK / Problem…**, the way a tester does. If you open it from the **Fresing** menu or the
   Learn window you see **Go** at the top of the list and **Next**.)
   Look. Then click **OK** or **Problem** (click again to take the mark off). With a problem, click
   **Note…** and write in a few words what you saw.
5. **Next** goes to the next stop.

**Save a learning project as your own.** File > Save As… on a project of the hub proposes its title in
**Documents** (not the hub's folder). Saved under a new name it is yours: its cameras and saved scenes carry that name
instead of "Tour …", renders and pictures are named after it, and it no longer shows the Learning hub stops. The
hub's own projects are not changed.

Your marks and notes are kept in a file next to the hub ("Learning hub 0.2.47 results.json"), for every
project of the tour, also when you close the app.

**Send the results.** Click **Copy results** and paste the text into the lead chat: the version, your PC,
and every stop with OK / PROBLEM / – and your note. It is also saved as "Learning hub 0.2.47 results.txt".

**Let it run by itself (10 to 15 minutes).** **More > Run every stop by itself** (or **Help > Fresing
Render PC check…** and pick **Learning hub**) makes a fresh tour in the background, goes through every stop, checks
what can be checked with numbers (the boom turned, the rod's eye stays on its pin, the platform is at 1.5 m,
the tools go to their pockets…) and renders a small picture of each stop, or three frames of its motion. At
the end "Fresing Render test tour.html" opens in your web browser (it is on the Desktop too): a card per stop
with its picture, what you should see, and OK or FAILED. Start it, do something else, and later tick OK or
Problem in the panel while you look at the report. Your own marks are not touched. On the 4-core test machine
without a graphics card the whole run took about 3.5 minutes (measured); on your PC it uses the graphics card
and bigger pictures.

**After an update** [What's new](#whats-new-start) offers **Update the Learning hub – 2 lesson models changed** (it
names how many are new and changed). Such a hub holds only those projects: the panel says how many stops have no
project yet, and **Make the whole Learning hub** makes the rest. The stops that are new since the version you had say
"– New" in the list, the changed ones "– Changed".

**More** (tester): **Run every stop by itself**, **Show the Learning hub's folder**, **Make the Learning hub
again…**.

**In the Education & training workspace** a lesson and the hub's sample projects keep that workspace (a learner stays
in it).

