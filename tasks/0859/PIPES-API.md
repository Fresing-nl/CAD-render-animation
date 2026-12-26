# Pipes, fittings, valves – what 0859b, 0859i and 0859j need to know (task 0859e)

Set "Pipes" of the list. `core/parts/pipes.py`: `pipe` (as it was), `pipe_line`. `fittings.py`: `pipe_tee`, `pipe_reducer`, `pipe_cap`, `flange`,
`flange_joint`, `gasket`, `pipe_clamp`, `pipe_support`. `valves.py`: `valve_gate`, `valve_ball`, `valve_butterfly`. Everything of `PARTS-API.md` holds;
no Blender in any of them, nothing new saved in a project. PN 16, DN 15 – 600 (valves to DN 300).

## Put a fitting on a pipe's end

`kind.ends(s)` → a list of `pipes.End(name, at, along, dn, flange)` in the part's own mm: the middle of the end, the way **out** of the part, its DN, and
whether it is a flange's sealing face (else a weld). `pipes.meet(on, mine, turn)` → the frame (4 x 4, mm) that puts end `mine` of the new part on end `on`
of the other, turned `turn` degrees about the pipe. With both parts in the scene: `parts.attach` as for a bolt. No click for it yet (0859b / 0859i).

- A flanged pipe and a valve: `End.flange` on both sides; two **flange faces** need a gasket between them: move 2 mm (`fittings.GASKET`) or put a
  `flange_joint` with "Is there already" on the pipe's flange: it brings gasket, bolts and the second flange.
- `fit(s, dia)` as for every kind: a round face as thick as the pipe (outside or its bore) sets the DN.

## A pipe along a line (`pipe_line`)

- Its list of corners is the setting `points` (mm, the first 0, 0, 0; the first leg up +z, the second towards +x). **Points clicked in the scene:**
  `t, frame = kind.drawn(s, points)` – `t.s` = the settings, `frame` = where the part stands so that it runs through them.
- `cuts(s)` = the straight pipes to saw, `bends(s)` = (degrees, radius drawn, a real bend's radius), `short(s)` = [(leg, mm too short)]. `notes(s)` says both,
  for the line under the settings: "Between corner 1 and 2: two bends do not fit, 115 mm too short (drawn tighter than a real one)", "Pipe to cut: 796, 896, 596 mm".
- Typed: "DN 100 x 1000 x 1200 x 800" = the size and the legs in their order. Arrow: the last leg. At most 40 points.

## Moving

`parts.turn` ("Make it turn") gives: gate valve – the hand wheel, free; ball valve – the lever 0 … 90° (0 = open), the ball follows; butterfly – the lever 0 … 90°
(0 = **shut**), or the gearbox's hand wheel 0 … 3600°, the disc follows 1 : 40. Nothing touches anything on the way, tested at every size.

## Limits

- The gate valve is drawn open and stays so: its wedge is up in the bonnet, not drawn. Its stem turns with the wheel and does not rise.
- A tee and a reducer that is flat on one side are exact and smooth in the app. **In a STEP file** the tee's bores meet in fine steps and the reducer is
  32 thin cones, each a little further to the side: `step.py` can neither cut a round hole in a round wall nor make a slanted cone. A piece of its own
  for each in `shapes.py` + `step.py` would cure it.
- Flanges PN 16 only; no threads, no pressure or strength is worked out.
