# 1026p – The sea makes room

**Keep the sea out of the air inside a hull first.** A wave beside the ship will still leave water in the boat. Keep a second, independent record of which openings water has passed through and how far it has travelled. A moon pool needs the opposite treatment from a hold.

Reading of main `b45f854f6` and 0890f `claude/practical-allen-ll88c4` at `e5ac8e806`. Findings from source. All sketches are generic sections, with `~` for water and `!` for sea in air that should be dry. No tests or renders.

## Where the water first goes wrong

```text
Open boat, rim above water         Lowering a deck, walls still clear
   |       |                           |             |
~~~|!!!!!!!|~~~                     ~~~|!!!!!!!!!!!!!|~~~
    \_____/                            |_____________|
```

Look down into the boat, or lower a level deck just below still water with the ends closed. In `fresing_render/blender/surroundings.py:3914–4003`, the outline feeds the bow, wake and foam. The mesh gets horizon, waves in Detailed and shore. There is no inside boundary in that path. The cut behind the stern (4008–4014) is a viewing box. A crest can show up in the middle before any edge is wet.

0890f's `tasks/0890/MOVES-API.md` explicitly leaves the submerged deck to this sea. In `core/ship_moves.py:144–166` the **mean** of four corner heights drives one returning sheet. The minimum is returned separately. Start level, lower only, and the extra height stays zero. In `blender/ship_water.py:344–376` the film and falls get keys, with one lift for the whole film. Neither removes the sea. The visible water on the way down therefore needs a cut even if the sheet on the way up looks right.

**Handoff.** The 0890f round 2 brief already assigns that ship's front, runoff and local disturbance to its worker. Ask for the edge and wet area at each time. Use those in 1026a instead of drawing a second flood on top.
