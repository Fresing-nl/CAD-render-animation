<a id="back-to-cad"></a>
### Back to CAD: undo a pose

<img class="panel" src="img/panel_6_back_to_cad.png" alt="A Back to CAD step for the boom only (Whole model unticked)">

A saved pose (Go to pose) stays where it ends. The step **Back to CAD** brings the machine home again: every joint goes
back to its CAD value and every moved part back to its place, smoothly over the seconds beside **Lasts**, with the **Motion** you choose.

1. Add a step **Back to CAD** (**+** next to the steps) after the pose.
2. **Whole model** (ticked): every joint of the model. Untick it, select a subassembly and press **Use selected**: only
   the joints that move its parts (and its moved parts) go back; the rest stays where it is.
3. A motor (a joint that turns without end) goes to its nearest whole turn: it looks the same as in CAD and does not
   spin back through every turn it made.
4. **Right after a Take apart** of the same subassembly (or with Whole model ticked), Back to CAD plays that Take
   apart backwards, as Put together would: the same paths, the last part out comes in first, so no bolt flies through
   a cover. The box says so. Joints that also have to go back move after that (the last 30 % of the step). In every
   other case all parts go home together on straight lines.

The step only writes keys on the joints, as a Move joint step does: it works with scripts switched off and in the
render queue.

