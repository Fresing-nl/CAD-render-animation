<a id="keys-on-the-time-line"></a>
### Keys on the time line (States)

<img src="img/key_bars.png" alt="The time line drawn as States: the poses Lifted, Reached and Home as keys in one row, the camera Front and an orbit in the row under it">

The time line can draw the same steps in two ways. Switch with **Moves / States** at the right end of the time line's
header (or in **6 Animation**, under **Steps on the time line**: **Drawn as**):

- **Moves** – every step is a bar from its start to its end (see [Steps on the time line](#steps-on-the-time-line)).
- **States** – you see what is **reached, and when**. A saved pose, a camera, an exploded view is a **key** (a small
  diamond) with its name, at the moment it is there. The bar before the key is the move to it; a thin line after
  the key means it stays like that. What plays – an orbit, a G-code program, a motor – is a bar; Show and Hide are ticks.
  The machine's motion, the camera and the rest have rows of their own, each in its own colour.

Only the drawing changes, the steps stay the same. A new project starts with States, a project made before this version
opens with Moves.

Choose **States** to see a diamond for each pose or camera key. Drag the diamond to change when the film reaches it.

- **Another time for a pose:** drag its key. The move to it and the move after it follow by themselves. A key lands on
  half seconds, on the ends of other bars and on the playhead; hold **Shift** to put it on any frame. It stops at the
  keys beside it. The words beside the mouse say the new time and how long the move takes.
- **The same pose once more:** hold **Ctrl** and drag the key to the other moment. Dropped on another key of the same
  row, it takes that key's place.
- **Wait first, then go faster:** drag the left end of the bar before a key. The machine waits and then makes the move in
  the time that is left.
- **Longer or shorter orbit:** drag its right end.
- **Take one away:** hold the mouse over the key or its bar and press **X** or **Delete**. The next move starts where
  this one started.
- **Play only one step:** drag the small light handle in its bar, as with Moves.

Labels, picture cards, the title and end card and the music stand under the keys and are dragged the same way
([more](#scenes-and-music-on-the-time-line)).

Nothing changes before you let go: until then you see where everything would stand. **Esc** or the right mouse button
gives up, **Ctrl+Z** undoes a drag. Hold a key at the left or right end of the time line and the time line moves on. A
built animation is built again at once.

When something cannot be dragged – a G-code program's end, for example, because it lasts as long as its program – hold
the mouse over it and the words say why. A step that **Starts After above** or **With above** gets a time of its own when
you drag it; the words say that too.
