# What each answer of the rented day means for the purchase (task 0876a)

The plan is list B: two processors of 32 cores, 256 GB, ~€5,700. The result (`RESULT.txt`) says behind each number whether it is as expected.
**The expected numbers are calculated, ± 30 %**, from 0788's table. They are higher than there, because the tests grew: 146 Linux pieces and 960 planned
minutes on 24 Dec against 131 and 674 on 21 Dec (x 1.43).

| Step | Question | Expected | Purchase changes at | Then |
| --- | --- | --- | --- | --- |
| c64 | Full run on 64 cores (2 x 32) = list B | ~37 min (up to 40) | **above 55 min** | Do not buy list B as it is. First look at "busy" in the result: below ~70 % = our tests wait for each other, more cores do not help, first cut the longest ones (0877a). Above 85 % = the cores are the limit: two 64-core processors from the start (+ ~€1,050) |
| c32 | Full run on 32 cores (one processor) | ~76 min (up to 80) | **under 50 min** → one processor is enough to begin with (saves ~€1,500 now) · above 110 min → one processor is no option, also not for a start | |
| c96 | Full run on all 96 cores | ~30 min | **less than 15 % faster than c64** | More cores bring nothing: growing to 128 is worth nothing for the tests, do not pay for it |
| c64 | Memory at most | ~100 – 150 GB with the test folders (~1 GB per busy thread, 0788) | **above 180 GB** | 256 GB is too tight beside renders: 8 x 32 GB per processor instead of 16 GB (+ ~€2,300). **Under 80 GB**: 128 GB would carry the tests; 256 GB is then for the renders only |
| disk | The same run, folders on the disk | up to 45 min; ~120 – 170 GB written | **more than 10 min slower than c64** | Keep the test folders in memory for good (that is the plan anyway). Less than 5 min slower: memory is not needed for it, but the disk wears: ~4 TB a day at 50 runs |
| skip | One change: how long until its answer | half within ~10 min | **half above 25 min** | The skipping (0877) saves too little; list B then carries ~20 requests a day, not 50 |
| skip | 10 changes at once | all within ~60 min | **above 120 min** | 64 cores are too few for busy hours: two 64-core processors, or fewer requests |
| speed | Speed checks alone | all pass, ~20 – 30 min | **more than 5 fail alone** | Their limits do not fit this kind of processor: the limits are changed, not the purchase |
| speed beside | The same beside a full run | many fail | – | Confirms that they run at night, alone (0788, idea 7) |

**Not answered by the day:** the graphics cards (Part C of the sheet does), noise, heat, and memory at 2666 (the rented machine has 3200; expected
effect a few per cent).

**How near is the rented machine to list B?** The same processor generation, two processors, 48 cores each, of which the script switches 16 off. Its processors
(EPYC 7R13) are made for Amazon; the speed per thread is written in the result, so the 7513's can be compared later. With cores off, the others may run a
little faster than a real 7513 at 200 W: **count on list B being up to ~10 % slower** than the day shows (my expectation, not measured).

**After the day:** give the file to the lead chat. It compares with this table and says: buy as planned, change, or wait.
