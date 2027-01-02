# 1052g · The map always comes

**21:29 UTC** · I brought in main. All 217 checks passed in a trial with 1052a. Both maps gave the same roof count in the Dutch test village. Next I’ll request the full run.
![Trial merge and checks with a Dutch village](compatibility.jpg)

**21:22 UTC** · All 6,330 objects now match the local reference with the usual server filters. The edge test passes for both cached and regional maps. Next I’ll bring in main and check the final changes.
![Five comparisons using the same OSM extracts](edge.jpg)

**21:20 UTC** · The two branches now fit together in a trial merge. Next I’ll compare the objects at the edges of each square.
![Guide and server list in the trial merge](joined.jpg)

**21:13 UTC** · The PC check and the new tour stop passed. The guide now includes the three steps and picture. Next I’ll check the two map branches together.
![Blender offline checks](checks.jpg)

**21:03 UTC** · From files… now takes a regional map. The offline place and 342 objects survived saving and reopening. Next I’ll add the PC check, tour and guide.
![Three steps to get a map by hand](manual.jpg)

**21:02 UTC** · The regional check read just one byte before permission. Offline use and Delete passed, and the saved map survived. Next I’ll connect the controls to Real place.
![A smaller square from the saved test village](offline.jpg)

**20:59 UTC** · All 11 local backup and cache checks passed. Next I’ll add the regional download, its progress bar and Delete.
![What happened with made-up servers](fallback.jpg)

**20:54 UTC** · The PBF reader matches an independent read of five public squares. Next I’ll test the backup when the map server stops.
![Local map comparison](region.jpg)

**20:50 UTC** · [Compared sources](REF.md). The backup can use static map tiles. This machine's proxy blocked live map requests. Next I’ll compare local files with the usual answer.
![Order of map sources](sources.jpg)
