# 0664 – B12 jobs in the personas' own words (written before the helpers started)

App: **v0.2.523** (tag `v0.2.523`, 43e94f5), real app under xvfb on the 4-core web machine, 1920 × 1080.
Files the personas got (invented test models of the repository, plain names; nothing of the owner's):

| persona file | made by |
|---|---|
| E: `Brackets.step` | `tools/make_test_painted.py` (Inventor-style painted / bare / half-painted brackets) |
| E: `Service crane.step` | `tools/make_test_crane.py` (`test_crane_a.step`) |
| E: `Yard loads.step` | `tools/make_test_loads.py` (IBC, pump skid, …) |
| E: `Spreader beam.step` | `tools/make_test_gear.py` (`test_gear_beam.step`, "LB-6 lifting beam") |
| L: `Pipe and beam.step` | `tools/make_test_wrap.py` (a 6 m pipe Ø610 on two saddles, a 5 m box beam) |
| L: `Yard loads.step` | as above |

## Helper 1 – Ruud, CAD engineer (Inventor every day), new to rendering – Sonnet · High

**E1** "Our Inventor export of a few brackets has painted parts, bare steel parts and one that is half painted. I want
to see that the app shows them as they are – painted orange where we painted, bare steel where we didn't. Then the
service crane: set it up so the boom can go up and down and the trolley can run along the boom. I want one motion I
can call **Boom up**: the boom goes up, the trolley runs out to the tip and the cover on the base swings open – three
things at once with one slider. And a second one, **Show the crane**, that first does Boom up and then brings the
trolley back in – I don't want to set those joints again. At the end I want to pick them from a list and see the
crane move while I drag."

**E2** "Plan a lift of the pump skid from `Yard loads.step`. It has no lifting eyes, so two slings go round it. I
don't want them on the crane hook straight away: our own spreader beam (`Spreader beam.step`, a colleague exported it
from Inventor) hangs on the hook and the two slings hang from it. I'd like to make that beam into lifting gear the app
knows in a few clicks. Then the lift plan for the site – a sheet I can send."

## Helper 2 – Ingrid, lifting engineer (lift plans every week, mobile and overhead cranes) – Sonnet · High

**L1** "The 6 m pipe in `Pipe and beam.step` goes up with two mobile cranes together, one at each end. I want to
hook both cranes, let the app propose how the lift goes, run the whole lift with one slider and see what each crane
carries during the lift. Then a plan sheet for each crane operator – PDF – and a DXF for our drawing office. I will
check the numbers on the sheets by hand."

**L2** "Our workshop is about 30 m by 15 m with a big door at one end. I want to draw it, put an overhead crane in it
and lift the pump skid (from `Yard loads.step`) off the floor and move it along the hall. The crane must move
smoothly when I drag it. And: I often start with the crane already in the project and bring the load in afterwards –
that must work too."
