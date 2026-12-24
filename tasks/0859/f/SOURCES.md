# Where the sizes of task 0859f come from (all read 23 Dec 2026, numbers only)

| Numbers | Source |
| --- | --- |
| Motors IEC 60072-1 (frame, feet, shaft, flange, power), worm and in-line gearboxes, couplings, bearings and housings, keys | `12sqawdwq/ForgeSpec-Studio` commit 594cfc3 (MIT): a transcription of the "Machinery Design Handbook", 6th edition; the table numbers are in the head of `drives.py` and `bearings.py` |
| Cylinders ISO 6020-2 | `cadbuildr/cadbuildr-hydraulics` commit 91734f0 (MIT), `tables.py`; it calls the tie rods' distance and some rear-flange rows "estimated", so are they here |
| Chains ISO 606 B, tooth gaps, HTD belts and pulleys, V-belt pulleys (ISO 4183), belt lengths (ISO 4184) | the same: GB/T 1243-2006, JB/T 7512-1994, GB/T 10412-2002, GB/T 11544-2012 |
| Width of a sprocket's teeth | `solidcraft-sprockets` commit 9b38b96 (MIT) |
| Section of the V-belts SPZ and SPA | `cadbuildr-drives` commit 8fcc8cc (MIT) |

**No source found, drawn by us (said in the files):** section of the V-belts SPB and SPC (follows from the groove), pin length of the chain 16B
(between its neighbours), the ball ends of cylinders, second shaft of the in-line gearbox, foot holes of the worm gearbox, castings, hubs,
webs, cages, seals. The chains 40B and 48B are left out: no tooth width was found.

**One book, one transcription:** a maker's catalogue was not opened for these (their sites were refused). Before someone orders a part by these
numbers they should be held against a maker's sheet; for a picture or a clash check they are right.
