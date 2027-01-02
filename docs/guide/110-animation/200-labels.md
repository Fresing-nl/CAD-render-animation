<a id="labels"></a>
### Labels

A label is a few words in a box with a thin line to a spot on a part: "Gripper", "Cylinder Ø63", "Max.
25 t". It shows in stills and in MP4 videos, in the brand kit's colours and font.

<img class="panel" src="img/panel_6_labels.png" alt="Labels fold: two labels, the second one picked">

1. Open **6 Animation > Labels** and press **Add a label**. Aim at the machine until the face lights up with
   the part’s name, then click the spot for the line. Press **Esc** to cancel.
2. Type the words in **Words**. The label is in the list; the tick in front of it switches it on or off.
3. The box goes beside the machine by itself, near its spot, never on top of another label. You do not
   place it.
4. The spot belongs to the part you clicked: when that part moves in an animation, the line follows it in
   every frame. When the part is hidden (a **Hide** step, or its subassembly is hidden), its label is hidden too.
5. **Only during**: pick an animation step and the label shows only while that step happens, fading in
   and out. Empty: all the time. In stills every label that is on shows. The same with one click: **Labels** in
   [Add to the animation](#scenes-and-music-on-the-time-line).
6. **Move the point** clicks a new spot; **Select part** shows which part the label points at.
   **Text size** makes all words bigger or smaller; **Draw labels in renders** switches them all off.
   **Show in the camera view** draws them over the 3D view's camera view as the video has them
   ([more](#finish-in-view)).

Labels do not look behind parts: a spot that is hidden behind another part still gets its line.

**Several lines and live numbers.** Type **\n** in **Words** where a new line should start: the box grows with the
lines, which are lined up on the left ("Lay data\nTop tension …"). A label on a **cable that hangs into the sea**
(4 Motion > Cables and paths > Into the sea) can show that cable's numbers, worked out again for every frame of a
video: type **{top}** (top tension, kN), **{bottom}** (tension at the seabed, kN), **{layback}** (m), **{angle}** (how
steeply it leaves the horn, degrees), **{depth}** (water depth, m), **{speed}** (how fast its speed joint pays it out,
m/min), **{laid}** (m on the seabed) or **{hanging}** (m in the water). For example
`Top tension {top} kN\nLayback {layback} m` shows "Top tension 18.9 kN" and "Layback 32.0 m". On any other part
these words stay as typed; a number the cable does not have yet shows "–".

**Labels follow "Units for outputs".** In videos, stills and the 3D page's Film the live numbers are written in the
project's **Units for outputs** ([Fresing > Settings… > Units](#units)): with **Imperial** "Load {load} t" reads "Load 27 558 lb" and
"Layback {layback} m" reads "Layback 105.0 ft" – the unit you typed after the field is replaced by the output's own (a
cable's {speed} in ft/min). With metric units the label keeps the unit you typed (m/min stays m/min); only the decimal
sign and the grouping of long numbers follow the choice. The words you type yourself are never changed.

