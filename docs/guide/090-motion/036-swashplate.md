<a id="swashplate"></a>
### Swashplates

A helicopter's rotor head: two rings under the rotor go up, down and tilt, and a link per blade turns every blade as it goes round. You
click five parts; the app finds the rest, and you get four sliders.

<img class="wide" src="img/view_swashplate.jpg" alt="A test rotor head: the two rings are tilted, and the links turn each of the four blades differently">

**Set it up**

<img class="panel" src="img/setup_swashplate.png" alt="The Set-up window on step 3 of Swashplate: the four sliders, and which cylinder is nearest to its end">

1. In 4 Motion > **Swashplates**, press **Swashplate…**. The [Set-up window](#setup-window) opens.
2. **The five parts:** in the main window click the **housing** (what stands still under the rings) and press the blue button. Do the same with
   the **mast**, the **tilting ring** (the lower one), the **turning ring** (the upper one) and **one blade**. The button always names the part
   it waits for. Under **The helicopter's front looks along**, choose the direction the helicopter faces.
3. **What was found:** the ball the rings tilt on, the cylinders under them, the scissor links or the pin that keep the rings from turning, and
   every blade with its link. A line without a tick was not certain, and the line under it says why. The arrow shows it in the model. One is
   missing? Click its link, cylinder or scissor link and press **Add clicked**. **Moves along** says what goes with the mast, the rings and the
   blade: click a part and press the plus of that line to add it.
4. **Check and try:** press **Set it up**.

**Move it**

<img class="panel" src="img/panel_4_swashplates.png" alt="4 Motion, Swashplates: the list, the four sliders and the line that says how much is left">

| Slider | What it does |
| --- | --- |
| All blades | Both rings up and down: all blades turn alike (pilots say *collective*) |
| Tilt back / forward | Plus puts the front of the rings down (*cyclic*) |
| Tilt left / right | Plus puts their right side down |
| Rotor | Turns the mast with its blades, the upper ring and the links |

A slider **stops** at the last place every link and every cylinder reaches. The line under the sliders names the one that ran out. The line below it
says how far the blades are turned.

The sliders are ordinary [joints](#move-joints) ("Swashplate all blades", "Swashplate rotor" …): use them in 6 Animation, in
[poses](#poses) and in [lead motions](#lead-motions). For a rotor that keeps turning, take a **Run motor** step.

**Good to know**

- Two to eight blades. With three cylinders under the ring, or with none: then only the links stop the sliders.
- What it cannot do: a blade that flaps or bends. Every blade only turns about its own length.
- What it cannot do: two rotors on one mast. Set up one of them.
- It shows how the parts move. It is **not** a calculation: it knows no forces, no lift and no control system.
- A second scissor link of the same ring goes along. Where the drawing does not quite fit, its ball can leave its socket a little when the
  rings tilt; the last page says so before you set it up.
- After a [model update](#update-model) the swashplate finds its parts again. When its balls or hinges moved it is set up again where they are
  now, and says so. What is gone is named.
- For the [clash check](#clash) and [Review](#review-motions), import the model at **Normal** quality or finer. At Draft the round ball and its socket have flat sides
  that cut into each other, and both report that.
- Copy the whole rotor head and the copy gets its own sliders; **Use this set-up on…** works too. A copy of a blade alone has none.
- On the [web 3D page](#web3d) the animation and the film are exact. The page's own **sliders** do not move a swashplate's rings.
- **Remove** (the minus beside the list) takes its joints, its links and the cylinders made for it off, and nothing else; the parts stand
  as the model has them.
