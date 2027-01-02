# 1054f – Pictures and films render quicker

**20:59 UTC** · [The report](REPORT.md) has the times, the remaining work and all three sets of choices. The last code push requested the full run. The lead can check it in Actions.
Truck trials from left to right — reference, fewer samples, fewer bounces, higher noise threshold, noise removal off.
![Five truck choices](coast-choices.jpg)

**20:57 UTC** · All three 4K pictures and all 150 frames match pixel for pixel. The coast film took 362 seconds before and 333 after. The PC check now counts nine waits for ten frames.
All 141 local tests passed. Next I’ll add the last five truck pictures and the timing table to the report.
![The full truck on the coast](coast.jpg)

**20:51 UTC** · The new 4K coast matches the original pixel for pixel. Next I’ll compare all 50 frames and separate a camera move from a change of time.
![Truck, reflections and shadows before and after](coast-pair.jpg)

**20:42 UTC** · The 4K wind park matches too. Repeating the studio runs in both orders gave one copy each time and 18% less elapsed time on average. Next comes the 4K coast.
Left before, right after. Top is the 4K timing picture, bottom is frame 50 enlarged. One sample, noise removal off for both.
![Studio before and after](studio-pair.jpg)

**20:35 UTC** · All 50 wind-farm frames match pixel for pixel. I fixed a rounding error the tester found at the edge of a picture. The truck is next.
![Wind park](wind.jpg)
![The same five choices in the wind park](wind-choices.jpg)

**20:29 UTC** · Close-up now skips the detailed size check outside the picture. The sizes and decisions matched for 12,000 boxes in three views. Next I’ll compare the full coast.
Studio trials from left to right — 16 samples, 4 samples, two bounces, higher noise threshold, noise removal off. Only one setting changes at a time.
![Five studio choices](studio-choices.jpg)

**20:26 UTC** · The 4K studio picture and all 50 film frames match byte for byte. The machine’s mesh went to Cycles once instead of 50 times. Full PC check now has a graphics card test for the coast.
![The test machine in the studio, one sample with noise removal](studio.jpg)

**20:20 UTC** · Solid backgrounds made Blender copy the mesh again. The test saw three copies. It now sees two, one at the start and one when the shape changes. Next up are the films.
All 65,536 pairs of opacity and colour matched for each of three backgrounds. Old on the left, new on the right.
![One of the three colour tests](opacity.jpg)

**20:12 UTC** · Started on 1041f. The film already asks Blender to keep the scene between pictures. Next I’ll count what Blender still updates and time the three public examples.
