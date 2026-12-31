<a id="run-motor"></a>
### Run a motor

<img class="panel" src="img/panel_6_motor.png" alt="A Run motor step: 12 rpm for 5 s with 0.5 s ramps, 0.90 turns">

1. Tick **Motor** on the joint in 4 Motion (needed for more than 10 turns).
2. In **6 Animation**, click **+** beside **Steps** and choose **Run motor**. Check **Joint** and the step length
   beside **Lasts**. A new step lasts 5 seconds.
3. Set **Speed** in rpm for a turning joint. A negative speed reverses it. The line below shows how far it goes:
   12 rpm for 5 s at **Constant speed** is "1.00 turns in this step".
4. **Motion** sets the ramps: **Smooth** speeds up at the start and slows down at the end, **Slow
   start** / **Slow stop** only one of them, **Constant speed** none. **Ramp (s)** is how long speeding
   up and slowing down take; with ramps it turns a little less (0.90 turns with 0.5 s ramps).
