<a id="queue-time-test"></a>
### Make the video

1. **Size** (from 960 × 540 to 4K), **Shape** (**16:9**, **1:1**, **4:5** upright for LinkedIn and Instagram
   – 1080 × 1350 at 1080p –, or **9:16** upright for phones; the
   **Finishing** fold has the framing for the last two),
   **File** (**MP4 video**, plus the single frames; or **PNG frames only**) and **Quality**.
   The line under them names the **camera** of the film. It is the one you look through: pick another in 5 Scene &
   Render > Camera, also when the animation is built already, and the film uses that one. A film with a start scene or
   Camera steps has its own: "The film uses Camera 1 (start scene)". To start a film with Camera steps from another
   camera, stop the animation (the **X**), pick the camera, then Build & play.
2. First check the motion with Quality **Fast preview (EEVEE)**: minutes instead of hours. Render the
   real video with **Preview** or **Final**.
3. **Time test (2 frames)** renders the first frame and a typical one with these settings, then shows
   how long the whole video will take. The test frame is kept, so you can check the look. While it renders the box
   says "frame 1 of 2" with the time left, and **Stop the Time test** (or Esc over the side panel) ends it. If you
   change Quality, Size or the piece afterwards, the old result turns grey with "Changed – test again". When it says
   more than half an hour, **Too long?** offers **Quick look** and **From – to** right beside it.
4. **Render animation** puts the video in 7 Render queue and renders only that video; other jobs waiting there stay
   waiting (**Start queue** renders them all).

<a id="film-piece"></a>
#### Only a piece of the film: From – to

In **Make > Animation**, tick **Only a piece of the film** under **File**. **From (s)** and **To (s)** are filled from
the timeline's **Start** and **End** (the whole film when they cover it); change them to the seconds you want. The line
under them says what will be rendered: "Renders 12.0 – 14.5 s (60 frames)". **Draft** and **Final** both render only
that piece, the **Time test** times only the piece, and the file gets the piece in its name
(`…_12.0-14.5s.mp4`), so it never overwrites the whole film. The title and end card, picture cards and music belong to
the whole film and are left out of a piece; captions keep their times. **Build & play** still plays the whole film.
Untick it to render the whole film again. A **Time test** of the whole film stays good for a piece of it: the line then
gives the piece's own time ("130.0 s per frame: about 17 min for 8 frames"), and Render animation uses it. Only a test
of another piece, another quality or another size says **Changed – test again**.

<a id="quick-look"></a>
#### Quick look: the motion as an MP4 in seconds

**Quick look (MP4 in seconds)**, above **Time test** in **Make > Animation**, saves the 3D view's own drawing through
the animation's camera as an MP4 in the Renders folder – the whole film, or only the piece above. It is the 3D view's
look (Solid or Material preview; a **Live preview** view is recorded as Material preview), not a real render: use it to
check the motion, the camera and the timing, or to send a colleague a first look. It is 540 px on its short side in the
video's shape, without the view's grid and arrows. It builds the animation first when it is not built yet; the 3D view
is put back as it was afterwards, and **Ctrl+Z** takes that Build back. **Open** beside the button opens the last quick look. Measured on a 4-core test
machine without a graphics card (its 3D view drawn by the processor): the test crane's 4 s film (97 frames) in 17 s, a
piece of 1 s in 4 s; the 11,228-part stress model's 5 s film in 4.7 min – a real Draft render of it would take about
2 hours there. With a graphics card the 3D view draws much faster (not measured yet). It needs the app's window: in a
background run (the PC check on a server) it says so and makes nothing. Since 0.2.384 the quick look has the
finished video's title card, end card, logo, captions and labels on it, in the same places (a piece leaves the cards
out, as Render animation does).

<a id="email-clip"></a>
#### Short clip for e-mail

**Short clip for e-mail**, in **Make > Animation** and under **Render animation** in 6 Animation's Video box, makes a 5-second video small enough to send: 960 × 540, about 4 MB
(the line under the button says the size before you click). When the project has a film it asks one question:

- **Turn round the model** – the camera goes once round the model in 5 seconds;
- **Start of my film** – the first 5 seconds of the animation selected in 6 Animation, with its own steps.

The camera is fitted to the **whole** model: every part, at every moment of the clip, so a boom that swings up later
stays in the picture. (A film whose own camera steps move the camera in those 5 seconds keeps its camera.) The clip
gets the brand kit's title card (the film's title, or the project's name), the end card with the logo and contact line,
and the logo in the bottom right corner. It says its time first, as every Make does, then renders in the background
(7 Render queue); the MP4 is in the Renders folder. It is an ordinary animation called **E-mail clip** in 6 Animation,
with its camera **E-mail clip camera** and its saved scene **E-mail clip**: change it there if you like; the button
makes it again from your model and film.
The time comes first: nothing is made until you say Start. On a slow PC, where the time is long, the question offers
**Half size (270p)**: the clip at 480 × 270, about a quarter of the work; the project keeps that choice for the next clip.
**It works in the Client view too**, with **Turn round the
model** (your built film stays as it is); **Start of my film** needs the full app.

<a id="time-first"></a>
#### The time first

Every Make that takes a while says before it starts how long it will take: **Render image**, **Render animation**, a
picture added to the queue, **Start queue** and **Turntable** add "about 14 min on this PC" to the line that says they
started (the **Time test** renders only two frames). The
number comes from a short measurement of the camera's picture at the chosen quality (two small renders, a few seconds,
kept for half an hour while the scene does not change) – for a video from the last **Time test** of the same
animation when it is still right. A quick Make (under a minute) says nothing extra. A picture that would take more
than about 10 minutes, or a video or a queue that would take more than about an hour, asks first:

- **Start** – start it as it is;
- **Make it smaller** – **Only a piece** (the timeline's Start – End, or the first 5 seconds), **Draft** or **Half
  size**, each with its own new time; a click changes that setting and asks again with the new time;
- **Cancel** – nothing starts.

The estimate is an estimate: it is never saved in the project, and the line under **Render animation** shows the last
one ("Last estimate: about 2 h 30 min on this PC").

