<a id="closed-rings"></a>
### Closed rings

Parts often hold each other in a ring: a lever pushes a rod, the rod pushes an arm, and the arm is held by its foot. Move one
and the others **must** follow. Working those angles out by hand is not doable. With a **closed ring** you tell the app where parts
stay together; it works out the joints that follow, and you move only the ones that are left. It works in any
direction, not only in one plane, and with more than one joint of your own: a platform on several rods, a steering.
(For a scissor lift, a four-bar or a crank on its own, **Mechanisms** above is shorter; for a helicopter's rotor head, [Swashplates](#swashplate).)

<img class="panel" src="img/panel_4_closed_rings.png" alt="Closed rings: what holds the lift's ring together, and who moves each joint">

**Close a ring**

1. Give every part that turns or slides its joint, as always (Joints, above).
2. A rod with a ball at both ends: press **Add rod** under Cylinders and click it. Then, in 4 Motion > **Closed rings**,
   press **A rod keeps two parts apart**. If several rods are listed, pick the one you just added.
3. A pin in its hole, a ball in its socket, or a pin or roller in its slot: press **These two stay together here** and
   click the one, then the other. Two round faces on one line: a pin. Two balls: a ball. A round face and a flat side
   of a slot: it slides along the slot.
4. Drag a joint that stayed yours. The ring follows.

**Who moves what.** The list at the bottom names every joint of the ring: **you** or **the app**. A ring leaves a fixed number of
joints to you. To take one that the app works out, press **the app** on its row: it becomes yours, and the app works out another one
instead. A joint that is worked out shows its value everywhere, but takes none: a step, a pose or a slider that wants it says which
joint to move instead.

**When something does not fit** the app says so, and changes nothing:

- *Too much:* what you add says nothing new, or could never close. It is not added.
- *Too loose:* more joints stay yours. Move them, or add what is missing.
- *Out of reach:* a rod would have to be longer or shorter to get there. The ring stays at the last place it can reach, and
  the line under the list names the rod and the millimetres.

**In an animation** you give steps to your own joints only. **Build & play** works the others out for the whole film, also
between two frames when the ring goes fast. Poses and saved scenes keep your joints, and the ring follows. So do lead motions,
Review and the clash check. On the 3D page the film is exact; for its sliders the app says before the export
when a ring is only nearly right between the slider's stops.

**A new revision of the model:** the ring is closed again on the new parts. A ball or pin that moved is named, with the
millimetres. **Copies** and **Use this set-up on…** take their rings along. **−** opens the ring at that place: the parts
and their joints stay where they stand, and the joints are yours again.
