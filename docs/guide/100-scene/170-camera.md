<a id="camera"></a>
### Camera

<img class="panel" src="img/panel_5_camera.png" alt="Camera">

The cameras are a list: click one to look through it and render from it. **Double-click its name to rename it**
(type, then Return): saved scenes, animation steps ("To camera"), the render queue and the assembly instructions keep
using it under its new name. × removes it.

Open **5 Scene & Render > Camera** and find **Add a camera** below the list.

1. Choose **Whole model** (the default) or **Selection**. For a close-up, pick the part or subassembly in the
   view first. With nothing selected, the camera frames the whole model. Under **Space around**, choose **Tight**,
   **Normal** (the default) or **Roomy** for space beside the model.
2. Click a view: **Isometric** (the technical view without perspective: parallel edges stay parallel),
   **Front**, **Side**, **Top**, **3/4 hero, low** (low from the front right: the machine looks big)
   or **3/4 hero, high**. **More** has Iso front-right, Iso front-left, Iso back-right and Back.
3. Or turn the view until it looks right and click **Where I look now**. The camera keeps exactly your view,
   also with **Whole model** picked: what stood at the edges of the view stands in the picture (a picture of
   another shape than the view shows a little more above and below, or at the sides). While you look through a
   camera, zoomed in, it keeps what you see of that camera's picture. Its name says what it looks at: the
   unit of the model in the middle of the view, after a number – "Camera 3 – Crane". The biggest part, and a
   name another camera has already, give way to the next smaller thing in the middle.

The new camera becomes the active one and the view looks through it.

For the active camera:

- **Fit to the picture** moves it closer or further so the machine (or the selection) just fills the
  picture, keeping the side it looks from.
- **Lens (mm)**: 50 looks natural; 24–35 shows more and looks wider; 85–135 makes the machine look
  flatter. Press **Fit to the picture** after changing it.
- **Background blur**: **None**, **A little** (the background goes soft; the machine stays sharp) or
  **Strong** (like a product photo; parts far from the sharp spot go soft too). It looks the same on
  a small gearbox and on a 25 m crane. Each camera keeps its own. Not for Isometric (no perspective).
- With **A little** or **Strong** blur, the **Sharp at** row appears. It starts at the middle of the machine.
  Click the eyedropper and then the spot that
  should be sharp (for example the gripper). A small ball marks it in the view; in pictures it moves
  with its part when joints move (a video keeps the sharp distance its start camera has). × makes the
  middle sharp again. The face under the mouse lights up while you choose.

<a id="propose-shots"></a>
#### Propose three shots

<img src="img/three_shots.jpg" alt="Three proposed shots of the test mill with its doors open: the whole machine, from the side, close on the spindle">

No idea where to put the camera? **Propose three shots**, under the camera list, makes three cameras for this machine:

- **Shot 1 – whole machine**: from the front corner, the picture for a quote or a brochure.
- **Shot 2 – how far it goes**: the whole machine again, from the side, seen across its longest movement.
- **Shot 3 – close: what moves**: a close-up of a part that moves, sharp on that part. The app looks for it with the
  machine **open** – at the moments of your film (or of your lead motions) when that part moves – and takes the side
  from which most of it is seen: a half-open door does not hide the spindle.

The line under the list says what the picked shot is for. On a machine without movements shot 2 is the **other side**
and shot 3 **a detail** where many parts come together. So set up the movements first, then propose.

They come from the app's own rules of a good picture (which height, which lens, how much of the picture the machine
fills) – no AI and no internet. The first two keep the **whole motion** in the picture: a built animation, or your lead
motions from 0 to 100 %. So nothing is cut off when the boom goes up.

<img class="panel" src="img/panel_5_proposed_shots.png" alt="A proposed shot picked in the camera list">

Click a shot in the list to look through it. Then:

- **Three others** makes three new ones in their place. A shot you **renamed, moved or use** (a saved scene, an animation,
  the render queue) stays.
- **More like this** keeps the shot and makes three new ones that lean towards it. **Less like this** puts another shot
  in its place. The app remembers your taste on this PC, for every project; it is not stored in the project. The round
  arrow beside them forgets it.
- **Use its light and background** sets the light and background that go with the shot. The line above it says what
  they are. Without this click your light and background stay as they are. A machine in a workshop, a house, a landscape
  or a 360° photo keeps the light of that place: then there is no such button.

<a id="shots-in-film"></a>
**Use these in the film** cuts between the shots in the animation picked in 6 Animation: the whole machine first, close
while the part of the close shot moves, then from the side. It takes the shots you kept, or else the proposed ones, and
needs two of them (delete the one you do not want). The cuts are ordinary **Camera** steps: move, change or delete them.
A film that already has Camera steps is asked about first: **Replace** puts the cuts in their place.

Each click is one step for **Ctrl+Z**. After you open the project again the shots are ordinary cameras.
