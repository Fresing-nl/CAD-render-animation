<a id="platforms"></a>
### Platforms on cylinders

A tilting table on three cylinders, or a platform on six – a gangway that stays still while the ship moves. You click two parts; the
app finds the cylinders between them, and you get sliders for where the **platform** should be. All cylinders follow at once.

<img class="wide" src="img/view_platforms.jpg" alt="A test boat in a rough sea: a gangway on six cylinders stays level, a table on three cylinders tilts beside it">

**Set it up**

<img class="panel" src="img/setup_platform.png" alt="The Set-up window on step 4 of Platform on cylinders: the sliders and Keep still at sea">

1. In 4 Motion > **Platforms on cylinders**, press **Platform on cylinders…**. The [Set-up window](#setup-window) opens.
2. **The base:** in the main window, click the part the cylinders stand on (the ring or plate with their lower sockets) and press
   **Use clicked**.
3. **The platform:** click the part they carry and press **Use clicked**. **Rides on it** lists what goes along; parts that are missing: click them
   and press **Clicked rides along**. Under **Its front looks along**, choose the direction the platform faces.
4. On **Its cylinders**, check the ticked cylinders. Use three or six, each with a ball at both ends. An unticked row
   says why the app was unsure. To add a missing cylinder, click its barrel or rod and press **Add clicked**.
5. **Check and try:** press **Set it up**.

**Move it**

Three cylinders give you height and tilt. Six cylinders under a platform also let you shift it sideways
or forward, and turn it.

| Slider | What it does |
| --- | --- |
| Height | Up and down, from where the model has it |
| Tilt sideways, Tilt forward | Leans to its right, puts its front down |
| Shift forward, Shift sideways, Turn | Only on six cylinders: three cannot hold these |

A slider **stops** at the last place all cylinders reach. The line under the sliders names the cylinder that is nearest to the end of its
stroke and how much it has left.

The sliders are ordinary [joints](#move-joints) ("Platform height", "Platform tilt forward" …): use them in 6 Animation, in
[poses](#poses) and in [lead motions](#lead-motions).

<a id="platform-still"></a>
#### Keep still at sea

Tick **Keep still at sea** and switch on [Vessel motion](#vessel-motion). The platform stays level and in its place, and its cylinders take up everything
the ship does. You can still move it with its sliders.

**How well** says how much of the ship's motion is taken away. 100 % is perfectly still. A real one always leaves a little: 95 % looks
real, 80 % is a poor one.

**Is the stroke long enough?** After **Build & play** the app looks at every cylinder in every frame of the film and says what does not fit, for
example "'LEG.5' runs out of stroke at 1.4 s: needs 1,144 mm, has 900 mm". The film is built all the same. [Review](#review-motions) says it too. Help: a
calmer sea, another height to start from, or a longer stroke.

**Good to know**

- This is for pictures and films. It is **not** a calculation of a real motion-compensated gangway: it knows no forces, no speeds and no control system.
- The strokes are read from the shapes. When they do not show it, the page says that it is a guess: type the real stroke in 4 Motion >
  [Cylinders](#cylinders).
- Three cylinders hold the height and two tilts. What keeps a real platform from sliding sideways (a post, an arm) is not made for you.
- One cylinder alone cannot be moved: with all others standing still the platform could not go anywhere.
- After a [model update](#update-model) the platform finds its parts again, and its joints turn about the new middle. What is gone is named.
- Copy the machine and the copy gets its own sliders; **Use this set-up on…** works too.
- On the [web 3D page](#web3d) the animation and the film are exact. With **sliders** there, a cylinder moved by two sliders at once can be
  up to about 2 cm beside its ball, and a platform kept still stands perfectly still, whatever **How well** says.
- **Remove** (the minus beside the list) takes its joints and the cylinders made for it off; the parts stand as the model has them.
