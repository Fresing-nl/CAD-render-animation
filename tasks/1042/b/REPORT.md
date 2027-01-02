# 1042b – Vans

Work in progress on the large chassis-cab tipper and the split-screen classic. Awaiting the two-van review before a full run.

## Joining the six branches

- **0887d** Kept the current paint nodes, shared lamps, test split, wheel pairing and bus options. Fading uses paint age, leaving stripe width free. The earlier floor and handbrake fault was already addressed on main (ce166f409). The merge check regenerated unrelated crane animation curves differently on Linux. Kept the main reference data. Passed 35 older-van tests and eight slot checks. The three timed files took 434–514 seconds under concurrent local load.

- **0887e** Kept the current truck body modules, fitted narrower beams, corrected clearance of the cooler and low lift, and allowed for rear buffers and open curtains. Retained the main crane reference curves. All 67 body tests and 39 selected frame checks passed. The photo references and the independent list of thirty faults are here too.

- **0887f** Replaced the temporary fittings. Kept slots, crane and chassis rules and moved the extra materials into the current van palette. Kept the main crane reference. The 155 fittings checks passed. Of 86 selected frame checks, the lamp housing exceeded the traffic limit. Squared its corners in traffic only and passed all three affected lamp checks.

- **0887g** Used the current seats and glass openings, split long panes, restored the glazed long van, sized the aisle to the inner wall and retained the main blue beacon with a separate ambulance switch. Kept the main crane reference. All 39 passenger tests and 117 selected frame tests passed. Passenger tests draw the installed equipment separately and test the actual long van window cuts on the pressed shell.

- **0887i** Kept current paint, lights, wheels, frame and levels, and the main crane reference. Of 26 classic tests, the two distant outline checks failed. Restored the classic underfloor list for the silhouette measurement and both passed on rerun. Retained the source timing of 105.1 s. The first local pass took 597 s under load.

- **0903c** JOINED. Kept the large van offered as on main, kept the current slots and split tests, and moved plain test pieces off the public shelf. The 18 parts tests passed in 304 s. Kept the main crane reference. The pairwise mesh survey is separate from those tests.

## The two review vehicles

- **Full** The classic has two cargo leaves, a separate luggage hatch, engine lid and fuel flap. Both cabs use the pressed outer leaves and truck pedals. The chassis cab also uses truck seats. The shared truck bridge has a rear pivot and a five-stage lift in Full. Passed five dimensional, reaction, pin and stay tests and 38 selected frame tests. The generic length test had tried to put the dedicated classic platform on a large van. It now checks that refusal and both classic cabs instead.

- **Current main** Refreshed main to 1a0f69da1 on this branch. No vehicle files changed in that update. Both selected CI scheduling tests passed. The local precheck passed on the joined work. No remote run requested.

- **Clearance** Passed seven local Full checks. Tested all five telescoping stages against the frame, both crossmembers and forks at 25 heights. The former one-piece crossmember blocked the cylinder. Split it at the forks and moved the chassis tie. Removed the strip of inner wall between the classic cargo leaves. Tested 24 classic choices through the configurator. The part survey now includes all seven van designs.

- **Wheel travel and quality** Widened the classic cargo entrance and moved its rear hinge, eased the rear edge of each front arch, and made both frame checks permanent. Both assembly tests, eight engineering and choice checks and the existing Full availability test passed. Normal, Traffic and Far were baked separately. Updated the guide and the quality control.

- **Underneath** Cut away the bottom of the pressed cab between the sills and fitted the cradle and the routes to the rear hubs and fuel filter. The ten local tests passed together on these builds. Both vans returned zero 1023g rows with their panels closed and fully open. [Part contact list](CONTACTS.md) covers the standard mounts of all seven designs.
