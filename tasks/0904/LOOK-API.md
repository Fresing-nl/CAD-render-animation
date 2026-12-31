# Railway tracks in the scene – how others use them (task 0904b, for 0904c – g, 0905, 0906, 0907)

`from fresing_render.blender import rails`. Everything is metres; nets, tracks and kinds: `RAIL-API.md`.

| Call | What it does |
| --- | --- |
| `rails.put(scene, net)` → `Worked` | the scene's tracks become this net (a `Net` or a `Worked`; None = away). With a terrain it is written as the stamp "rails" (0904a's `rail_bed`), without one on the module's own collection. Only squares that changed are written again |
| `rails.net(scene)`, `rails.worked(scene)` | what is there (None = no tracks); `worked` is kept, ask it as often as you like |
| `rails.look(scene, "t1")` → `Look` | how a track looks now: its usual look with the user's own choices over it |
| `rails.set_look(scene, "t1", age="WORN", use=0.2, …)` | changes that; a value of `None` = the usual one again; a wrong value: `ValueError`, nothing changed |
| `rails.remove(scene)` | the tracks away, the ground as it was |
| `rails.sync_for_render(scene)` | before **every** render somebody starts: fills in the stones (2 – 3 s per kind of track the first time in a session) |

**A look** (`core/rail_track.Look`; for 0904c's page): `age` NEW / SLIGHT / WORN (0848's words) · `use` 0 – 1 how much is driven on it (bright
or rusty top) · `dirt` 0 – 1 oil and brake dust · `stones` grey / basalt / red / pale / ochre · `surface` panels / asphalt (only track in paving) ·
`weeds` 0 – 1. The usual one follows the kind and the use of the track.

**Saved:** the net's text and the looks that differ; nothing else. A new choice = a field of `Look` at the end with a default.

**Levels.** By size in the picture (a 35 mm lens, 1,280 points wide): real stones to 115 m (three levels), clips to 26 m, sleepers as
sleepers to 130 m, then boxes. The 3D view shows no stones; from 4,000 sleepers on it shows boxes.

## For 0904d (turnouts)

- A turnout has here its long sleepers and its ballast surface, **no stones, no fastenings**; the rails of both tracks run straight
  through each other, without blades, frog or gaps. Leave the plain rails out where your gear lies in `rail_track`'s `_rails` (it gets
  the metres from / to; `Worked.gear(i).ways` says which) and draw yours with `rail_profiles.outline(rail, level)` swept the same way:
  material `rail_looks.material("rail")`, on each corner `fr_ra_place` (band, metres, which rail), on the object the look's numbers
  (`rails._dress`).
- The stones' `bay` is made for one sleeper of plain track; for long sleepers `rail_ballast` needs a bay of 3.4 m pieces.
- Unevenness is nought inside a turnout and fades out before it (`Rough`), so your rails meet the plain ones exactly.

## Not there

A turntable's bridge · more than one kind of stone along one track · a track that changes its age half way (split it in two) · snow or
rain lying between the rails deeper than the weather's own look.
