<a id="run-gcode"></a>
### Run a CNC program

<img class="panel" src="img/panel_6_gcode.png" alt="A Run G-code program step: the program file, its lines, moves and time on the machine, the fit into a video, air blast, the fold Lines, tool changes, toolpath">

<img class="panel" src="img/panel_6_gcode_air.png" alt="A Run G-code program step with Blow the part clean at the end ticked">

1. Set the machine up in 4 Motion > **CNC machine** (above).
2. Add a step **Run G-code program** and pick the program file (`.ngc`, `.nc`, `.tap`). The line under it
   says how many lines and moves it has and how long it takes on the machine – with acceleration on also how
   long it would take without ("2 min 14 s on the machine (1 min 51 s without acceleration)"). A copy is kept in the
   project, so the render queue and another PC have it too. Tip: keep the program (and the tool table)
   in the project's folder or a folder below it, after saving the project: it is then stored next to the
   project, and found there when the folder moves to another PC.
3. **Speed**: **Real time**, **Faster** (for example 10 × faster), or **Fit into** a number of seconds.
   **Rapids faster** lets the moves through the air go quicker again, so the video spends its time on the
   cutting. The line under it says how long the step lasts in the video.
4. **Build & play**. The tool follows the program exactly – also the arcs, between frames too, and while the
   spindle turns (the tip is put on the axis the spindle turns about). Milling reads the tool at every corner of
   the program as well, so a sharp corner is cut right into the corner even at a high feed. With
   **Show toolpath** the path is drawn on the block: cutting moves orange, turning green once cut, rapids
   dashed blue (**Toolpath in renders** shows it in pictures and videos as well).

The fold **Lines, tool changes, toolpath** holds:

- **From line** / **To line**: play only part of the program; the machine starts where the program would
  be at that line.
- **Tool changes**: **Pause at M6**, **Show hand** and **Caption** (manual), **Changer** and **ATC speed** (tool
  changer; a double-arm changer has **ATC speed** only) – see **Tool changes** in 4 Motion above.
- **Spindle**: a real 10,000 rpm spindle looks still or turning backwards in a video of 25 pictures per
  second, so it is slowed down to look right (at most 1/7 turn per picture). **Real speed** turns it at
  the program's S.
- **Go to line …** puts the timeline where the program starts a line.

Under the step's length: **Air: …** says when the program has air on (see **Air blast** in 4 Motion >
Milling), **Coolant** when coolant flows (shown when coolant is on, see **Coolant** in 4 Motion > Milling), and
**Blow the part clean at the end** with **Time at end** adds a final blast that leaves the part clean.

What the app reads (LinuxCNC's G-code, as CAM programs and hand-written programs use it): G0 G1, arcs G2
G3 in all three planes (I J K or R, helical, several turns), G4, G17–G19, G20/G21 inch and mm, G90/G91,
G90.1/G91.1, G93/G94/G95, work offsets G54–G59.3 and G10 L2/L20, G92, G28/G30, G53, the drilling cycles
G81 G82 G83 G73 G85 G86 G89 (G98/G99, repeats), F S T M3 M4 M5 M6 M30, M7 M8 M9 (air and coolant, see Air blast and Coolant), parameters (`#1`, `#<name>`),
expressions in `[ ]`, and O-word subroutines, loops and if/else (also a subroutine file `<name>.ngc` next
to the program). **Details** lists everything the app does not show, with its line numbers: cutter
compensation G41/G42 (the tool follows the programmed line), rotary axes A/B/C, threading, probing and
user M-codes.

How the moves are timed (with **Speed up and slow down** on, 4 Motion > CNC machine > Machine): each move runs at
most at its feed (rapids: its slowest axis at its rapid speed) and speeds up and slows down as fast as the slowest
axis that moves allows (its **accel.**); on an arc it goes no faster than √(acceleration × radius). Where moves meet:
**G61** / **G61.1** stops at every corner; **G64** (the default) slows down at a corner only as much as its angle
needs – a line cut into many short pieces runs straight through, a sharp corner is taken slowly, turning back
stops – and **G64 P** (a tolerance) slows down more at corners, as on the machine. Before and after a dwell, a tool
change, a pause or a spindle run-up (**Spindle run-up**, every M3 / M4 / speed change) the machine stops. The head visibly speeds up and slows down in the video, and the milling, chips,
coolant and tool marks follow it. This is close to LinuxCNC but not its exact planner (no jerk limit, corners not
rounded off in the picture): time one program on your machine and compare with the step's time.

Measured on the 4-core cloud test machine (test gantry): a program of 20,000 lines (short moves and arcs,
about 30 minutes on the machine, 45,349 frames at 25 fps) builds in 2–3 s, toolpath included; reading
60,000 lines takes under a second.

<a id="program-on-timeline"></a>
#### The program on the time line

After **Build & play** the time line has a mark at every tool change ("T2 (M6)"),
and the step shows the line the machine runs at the frame you are on – "line 29: T2 M6" – changing while it plays
("Not running at this frame" before or after the step). A line the app does not show as on the machine (cutter
compensation G41, an M-code it does not know, a tool change without G43) says so under it while it runs; a problem on
a line without a move (G41 on its own line) shows with the next line that moves, with its own line number. **Next
tool change** jumps to the next mark (after the last one, back to the first).

<a id="look-at-the-tool"></a>
#### Look at the tool

**Look at the tool** (beside it) takes the view close to the tool where the time line stands, from a little above, with
everything see-through (X-ray), so the stock and the spindle head no longer hide it – put the time line where you want
to see the drill's depth and press it. It changes only the view, never a picture or the project. The button then reads
**Back from the tool**: the view, its zoom and its shading come back as they were. The parts keep their own colours,
see-through enough to read (not a grey X-ray). The step's box also lists the tool changes with their times ("Tool
changes: T1 at 0.0 s · T2 at 12.4 s"), as the time line's marks can hide in its short strip.

6. **Build & play** (top left, on the [left panel](#left-panel)) builds the animation and plays it in the view;
   <kbd>Space</kbd> plays it again. Here the section says **Built · Space plays it again** (**Built with your own keys**
   when it kept a key you changed, or right after you changed one), and the **X** beside it takes the animation off
   the model, so the joints can be moved by hand again (before it is built: "Not built yet"). The X also lets go of
   the keys you changed by hand in this animation (other animations keep theirs): its tooltip names them. Change a
   step's **Start**, **Duration** or **Motion** while it is built and the line says **Built · changed – Build &
   play**: the view, the clash check ("Check as built before your change") and the video estimate show the animation
   as it was built until you build it again; an old **Time test** result goes (run it again). While an animation is
   built, the keys set the joints: a joint's value in 4 Motion shows where the keys put it, and a value you drag
   there is gone at the next frame – unless you key it ([Your own keys with I](#hand-keys)). Stop animation to move a
   joint by hand without keys.
7. **Fit camera to the whole motion** zooms the film's camera out so nothing leaves the picture: the camera you
   look through, or the one its start scene or Camera steps start from (named in the **Video** box). In a workshop it says
   so when the camera ends above the roof or inside or behind a wall (the picture would show the roof, not the machine).

