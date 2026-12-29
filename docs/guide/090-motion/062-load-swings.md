<a id="load-swings"></a>
### Loads that swing on the hook

<img src="img/load_swings.jpg" alt="The overhead crane over the test mill has just stopped: its hook and the four falls of rope lean to one side">

When a crane starts, stops or turns, its load swings. The app works that out when you press **Build & play**: the longer
the rope, the slower it swings, and it dies out by itself. There are three choices, **Load swings**:

| Choice | What you see |
| --- | --- |
| **None** | the load always hangs straight |
| **Calm** | a good crane driver: at most 3°, soon still |
| **Lively** | at most 8°, and it goes on for a while |

- **An overhead crane of the Surroundings maker** (also a jib crane or a gantry): **More**, step 6 Cranes, the row under
  the walkway. A new crane starts at **Calm**; a crane that was in your project before stays at **None** until you change it.
- **A crane of 8 Lifting plan** (from the library, or your own from *Set up a crane…*): **Equipment**, the row under the
  hoist rope. A new crane starts at **Calm** too, a crane that was in your project before stays at **None**. See [The load
  swings in the film](#lifting-load-swings).
- **Any hoist joint of your own:** in 4 Motion > Joints pick the joint and unfold **Set-up: what moves, axis, type**. The
  row is there for a slide joint that runs straight up and down. It starts at **None**. Choose **Calm** or **Lively** to turn on swing and show **Hangs from**. This is how far above the
  joint's start the rope comes off its sheave – the point the load swings about. Leave it at 0 when the joint starts
  at the sheave.

The hook block and everything on it swing together, and an overhead crane's rope leans along. When you set a load down, it is
steadied by hand over the last metre: it stands still when it lands. After another choice, press **Build & play** again.

The sliders, the lead motions and the poses always show the load hanging straight; so do the lifting plan and the sliders of
the [web 3D model](#web3d). The web model's **Film** swings as the video does. The clash check looks at the swinging hook too: a load that
swings into the machine is a clash.

A few things it does not do: a load on two cranes hangs straight, wind does not push it, and it does not turn on its rope.
