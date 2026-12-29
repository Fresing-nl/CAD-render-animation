<a id="turntable"></a>
### Turntable video

<img class="panel" src="img/panel_5_turntable.png" alt="Turntable video">

A video of the camera going once round the machine, as it looks now – in one click.

1. Open **5 Scene & Render > Turntable video**. **Length (s)** starts at 10 seconds for one turn, **Camera height**
   at **Middle** and **Quality** at **Preview**. For a quick test use **Fast preview (EEVEE)** with a graphics card
   or **Draft** on the processor. The panel shows how many frames it will render.
2. To show a saved [exploded view](#exploded-views) all the way round, choose it under **Exploded view** and set how
   far it opens. At 50% it opens halfway. Leave the field empty to film the machine as it is.
3. Click **Make turntable video**. The job appears in **7 Render queue** and starts if the queue is idle. If another
   render is running, wait for it and press **Start queue**. The line under **Make turntable video** shows whether
   the job is waiting, rendering or done. You can close the app while it renders.
4. **Time test: Turntable**, under the button (it is named after the film it tests), renders two frames of this turntable with the length, quality and size set
   here and says how long the whole video will take (the same test as in [Video](#queue-time-test): progress, **Stop**,
   a grey "Changed – test again" when you change the quality, size or length). It makes the turntable first, as the
   button does. A finished test of the same settings is what "about N min on this PC" then uses.

It starts on the side the active camera looks from and keeps the whole machine in the picture all the
way round, with the active camera's lens and background blur (in a turntable, the middle of the
machine stays sharp). The button makes three things you can also look at yourself: the camera
**Turntable camera**, the saved scene **Turntable** and the animation **Turntable** in 6 Animation.
To change the video's size, shape, frame rate or file: change them there, then click **Make
turntable video** again (it fits the camera and the turn to them). Also click it again after
changing the machine or the background; it makes only its own turn ("Once round the machine") anew – steps
you added to the animation "Turntable" stay, and the animation picked in 6 Animation stays picked.

In a hall the panel says that halls take 1.4 to 2.8 times as long to render as the studio (measured
on a test PC without a graphics card) and offers **Use Simple (faster)**.

