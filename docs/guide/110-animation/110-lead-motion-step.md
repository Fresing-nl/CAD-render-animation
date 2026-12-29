<a id="lead-motion-step"></a>
### Lead motion: a whole function in one step

<img class="panel" src="img/panel_6_lead_step.png" alt="A Lead motion step: Boom up and out, from 0 % to 100 %">

In **6 Animation**, click **+** beside **Steps** and choose **Lead motion**. Pick a motion you made in **4 Motion >
Lead motions**, then set **To** (in %) and the seconds beside **Lasts**. For example, "Boom up and out, 0 → 100 % in 6 s". **From where it is** starts
where the joints are at that moment of the animation (after the steps before it): the step finds the slider position
their places fit, and starts there. Untick it to type **From**. The box lists the joints it moves, and the line under
it says where the step starts – before you build: "Starts at 45 % – where the joints are".
A new step from **+** goes **From 0 % To 100 %** when it is the first step of that lead motion in the animation, and
the next one carries on **from where it is** back to the other end (100 → 0 %): a lead motion out and back needs no
other click.

- The quickest way: **+** next to a slider in the Lead motions drop-down adds the step (0 → 100 %, its seconds), and
  **Show every function** adds every lead motion out and back.
- Build gives every joint exactly the value the slider gives at that moment (a key per frame): it works with scripts
  switched off, in the render queue and in saved projects.
- **Two steps on the same joint at the same time** (a Lead motion step and a Move joint step, or two lead motions that
  share a joint): the step that starts later takes over from its start. The step's box says so in red, and Build
  warns "Two steps move … at the same time".
- **A joint that is off the lead motion** when the step starts (a Move joint step put the boom at 37°, and the lead
  motion only goes to 35°): with **From where it is** the step starts at the nearest slider position and eases that
  joint onto the lead motion over its time – nothing jumps, and the earlier step's motion stays as it was. The line
  under the joints says so in red and names the earlier step: "'Boom' stands at 37° after 'Boom → 37°', off 'Boom up
  and out': the step starts near 60 % and eases it on". With **From** typed in, such a joint jumps when the step starts:
  the line says so too, and so does Build.

<a id="there-and-back"></a>
#### And back again

The film opens the doors, brings the table forward and lowers the spindle – and now all of it has to go back. Click
**And back again**, in the Lead motions drop-down on the top bar or in the box of any Lead motion step. It adds the same
steps the other way round after the film's last movement: the last one out is the first one back, and two that ran
together go back together. Each starts **from where it is**, so nothing jumps.

- A lead motion that is back already is left out; when all are, nothing is added.
- The new steps are ordinary steps. Change the way out afterwards and the way back **stays as it is**: delete those steps
  and click again.
- **Make the way back** in the Lead motions window is something else: it makes a second slider, for a way back with an
  order of its own.
