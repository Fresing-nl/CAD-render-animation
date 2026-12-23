<a id="camera"></a>
### Camera

<img class="panel" src="img/panel_5_camera.png" alt="Camera">

The cameras are a list: click one to look through it and render from it. **Double-click its name to rename it**
(type, then Return): saved scenes, animation steps ("To camera"), the render queue and the assembly instructions keep
using it under its new name. × removes it.

**Add a camera** in one click:

1. **Whole model**, or **Selection** (click a subassembly on the model first: only that fills the
   picture). **Space around**: **Tight**, **Normal** or **Roomy** (room for a title or logo).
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
- **Sharp at**: the middle of the machine, until you click the eyedropper and then the spot that
  should be sharp (for example the gripper). A small ball marks it in the view; in pictures it moves
  with its part when joints move (a video keeps the sharp distance its start camera has). × makes the
  middle sharp again. The face under the mouse lights up while you choose.

<a id="propose-shots"></a>
#### Propose three shots

<img src="img/three_shots.jpg" alt="Three proposed shots of the test gantry: three-quarter, the other side, a close-up">

No idea where to put the camera? **Propose three shots**, under the camera list, makes three cameras for this machine:

- **Shot 1 – three-quarter**: the machine from the front corner, the picture for a quote or a brochure.
- **Shot 2 – other side**: past the front to the other corner, at another height and lens.
- **Shot 3 – detail**: a close-up of a place where something moves or many parts come together, sharp on that part.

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

Each click is one step for **Ctrl+Z**. After you open the project again the shots are ordinary cameras.
