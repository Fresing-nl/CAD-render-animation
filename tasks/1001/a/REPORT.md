# 1001a – The piling rig in Claude 3D Builds · report · 29 Dec 2026

**Result:** a full-size, invented tracked piling rig, made in 3D Builds in two rounds: 139 placed parts in a named, coloured tree, exported from 3D Builds as one STEP of 10.6 MB. In the pose of the STEP the quick overlap check of 3D Builds finds nothing. The raising, leaning, sliding and falling parts are real joints there, cylinders included.
**The design:** https://claude.ai/artifact/AH6UsH5GbUGSD1z29U2Hxc (private to the owner until he shares it).
**Model · effort:** Claude Opus 5.6; the effort setting cannot be read from inside the chat (the brief asked for High). No subagents.

## Files

| File | What |
| --- | --- |
| `rig.step` | the export of 3D Builds, mm, mast upright, on z = 0, front toward −Y |
| `1-whole.png` | whole rig |
| `2-sides.png` | left, right, front, back |
| `3-machine.png` | base machine, most of the mast hidden |
| `4-hammer.png` | hammer |
| `5-mast-head.png` | mast head, jib, hook line |
| `6-leaning-back.png` | mast 18° back, hammer and pile 3 m down |

The pictures come from the drawing function of 3D Builds, not from its page on screen: the check of the live page did not start, so **how it looks in the page was not seen**. "Six sides": four sides in picture 2, plus from above and below while building.

## Times (UTC)

| Step | Start | End | Minutes |
| --- | --- | --- | --- |
| Reading the task, guides, photos, a rough sketch | 21:38 | 21:39 | 2 |
| **Round 1:** all parts, joints, first whole rig without overlaps | 21:39 | 21:54 | 15 |
| **Round 2:** compared with the photos, mended | 21:54 | 21:57 | 3 |
| Try it, stress test, export, measuring, pictures | 21:57 | 22:01 | 4 |

Start and end of the rounds are read from the clock to about a minute.

**Mended in round 2:** jib now rises to its tip · hook line shorter (it hit the ladder with the mast back) · doors and slots on the bare inner side of the engine house · bolted collar round the mast · wiper and grab rail on the cab · stay lugs, pipes and one tube moved, because cylinders hit them when the mast lies down · thinner tube where the hoist ropes pass.

## The STEP, read back with OpenCascade (not with the app: that is 1001c)

- 139 placed parts, 67 different part names, 139 solids, **0 open shells, 0 invalid shapes**, every part has a colour, 8,871 faces, millimetres.
- Tree: Undercarriage (two tracks) · Upper carriage (Cab inside) · Mast · Hammer; at the top level the mast arm, the cylinders' barrels, middle stages and rods, pins, pile, hook line.
- Read in 5.8 s on the chat's machine.
- **Names:** the file gives each part its title, not my name for the copy: 16 parts are all called "Bottom roller", left and right cylinder have the same name, the right track is "Track 2". Something to know for 1001c.
- **Glass** is a solid light-blue colour, not see-through in the file.

## Sizes, measured on the STEP

| | Table | This model | Off |
| --- | --- | --- | --- |
| Width | 3,490 | 3,490 | 0 |
| Mast up to | 19,500 | 19,500 | 0 |
| Height of the machine without its mast | 3,400 | 3,423 (exhaust; cab lamps 3,410) | **+23** |
| Height with the mast laid down, without hammer | 3,400 | 4,487 (jib, mast head and pile guide stick up) | **+1,087**: these would have to come off or fold |
| Lean | 18° | 18° to the front and the back; **not sideways** | sideways missing |
| Weight without pile | 71.9 t | 71.5 t, **typed in per part**, not from the solids | −0.4 t |
| Hammer | 9.6 t | 9.6 t, typed in; its drop weight is 6.1 t from its own size | 0 |
| Drop weight | 6 t | 6.1 t | +0.1 t |

Other sizes: tracks 5,196 long, 1,000 high, shoes 700; tail 3,600 behind the turning centre; hammer stroke on the mast 10.6 m; drop 1.2 m; pile 350 × 350 × 7,500.

## Rule 2: what moves (joints in 3D Builds, not in the STEP: the STEP holds only the parts and their places)

| | Part or group of its own | Moves in 3D Builds |
| --- | --- | --- |
| Upper carriage | yes | turns. **The mast's foot hits the tracks** when it turns past their corners (at about 41° and 152°) with the foot this low |
| Mast raising | arm, 2 barrels, 2 rods | yes, cylinders follow |
| Mast lean | 2 barrels, 2 middle stages, 2 rods | yes, −18° to +18° and down to lying; cylinders follow |
| Hammer on the mast | yes | yes |
| Drop weight | yes, with its rod | yes, 0 to 1,200 |
| Winch drums | two | turn; ropes do not wind |
| Tracks | one shape each | wheels turn; the track itself does not run. Track beams slide in their sleeves only as shapes, no joint |
| Cab door | yes, with its glass | yes, 0 to 100° |

**Hoses and ropes are stiff solids.** They fit the pose of the STEP. Move the hammer and its hoses stay behind (picture 6); lean the mast back and the house hoses go up to 45 mm into the tank and a lamp; lay it down and the ropes go through the counterweight.

## The ten differences of 0992b (my own judgement; 1001c counts them again)

There: 1 pile beside the guide · 2 long contrasting hammer casing · 4 wide rear brace · 5 broad hose loop · 7 regular brackets · 8 heavy lower collar · 9 separate pulleys · 10 hanging line. Half: 3 tip (rises, but is short and low beside the real one) · 6 hanging returns beside the guide (only the hammer's own loop).

## Does the moving part work (Try it)?

**Yes, in its calculation; not seen on the page.** Two scenes:
- **Drive the pile:** the 6 t weight is lifted 1 m and falls five times; the pile goes about 40 mm down per blow, 201 mm in all. The soil's resistance (900 kN) is a number I chose, so the depth proves nothing. The arm sagged 2° in this scene, because the joints are held by friction and not by the cylinders.
- **Lean the mast:** 18° back and up again; the cylinders follow.

First try did not run (a joint's friction was too large a number, then the drives were too weak); mended by two changes of numbers.

## Stress test: the arm that carries the mast

- **Load:** 201 kN (20.5 t for mast and hammer) on its two head pins, held by its foot pins and the raising cylinders. Limit chosen before: factor 2.
- **Answer:** an estimated pass, factor 3.2; highest stress 106 MPa in the thin middle of the cross tube; bends 0.9 mm. Solved in seconds.
- **My load was too low:** I guessed 20.5 t before solving; the typed weights add up to 22.5 t. In proportion the factor becomes about 2.9 (worked out, not solved again). The tab still shows 20.5 t.
- **Not in it:** blows, welds, wind, tiredness of the steel, loose pins.
- **Is it of use to us?** For renders: no. For a first look at a bracket of the owner's own: perhaps, one part and one steady load at a time. Here it says little: my arms are solid steel plates 140 thick, real ones are welded boxes.

## Safety look (3D Builds asks for one)

Done by me, not by an independent reviewer. It is a model for pictures, not a design to build. Seen: the foot hits the tracks when turning; a rough balance from the typed weights shows it would tip if it leaned 18° forward, hammer high, while turned sideways on these narrow tracks (centre 1.52 m out, track centre at 1.40 m); pins have no locks. Nothing was changed for this.

## What went wrong on the way

- Mirroring a group turned it round instead, until it got a mirrored frame to stand on.
- A set of copies cannot be put on a typed list of places; it needs real holes as seats.
- The first weight came out at 92 t: solid shapes weigh too much, so weights are typed in.
- Hose clamps and curved hoses ran into each other; the straight part became a straight tube.
- Commons: the chat's shell may not reach commons.wikimedia.org (refused by this session's network settings). The three photos behind the ten links were looked at in the chat's web browser instead. That one first got "too many requests" on the second and third large picture; the second loaded on a later try, the first was seen small only.
- 3D Builds itself was updated by its maker during the task. The design's files are unchanged (compared by checksum); the STEP was made with the version before.

## Guessed (from photos or by feel, no source)

Everything not in the table: track length and height, the house, cab, tank and counterweight, mast section 800 × 800, hammer casing 900 × 860 × 5,400 and its windows, all cylinders and the arm's geometry, sheaves, winches, rope and hose sizes, pile size, colours, weight of each part.

## Making a second size

The design is text, not a mesh. Only a few sizes are knobs so far (pile, pins, winches, window panes, mast plate). Most places are typed as numbers in the machine's own axes, so another size of rig means editing many parts, not turning one knob.

## Usage of this chat

Read with `explain-usage` just before this report was written, so the report, the push and the last answer are not in it. 44 requests: 20,045,756 tokens re-read from cache, 483,661 written to cache, 133,760 written by Claude, 92 other input.

| Share (estimate) | % |
| --- | --- |
| Claude's instructions, re-read each turn | 41.5 |
| Files and commands | 40.0 |
| 3D Builds (its guides and saving) | 10.6 |
| Web browser (photos) | 4.9 |
| The conversation itself | 1.7 |
| GitHub access, memory, the rest | 1.4 |

**READY FOR THE LEAD: 1001a**
