# 1041f – The world goes in

2 Jan 16:35 UTC · All 12 accepted changes survived two Makes on the four maps. The 20 place checks, seven AI checks, two far-land checks and precheck passed. Main still lists 0.2.758. The lead can check the full run and the [report](REPORT.md).
![Canal](cards-canal.jpg) ![Bridge approach](cards-bridge.jpg) ![Park](cards-park.jpg) ![Chapel](cards-chapel.jpg)

2 Jan 16:29 UTC · Main at 0459f359c merged cleanly here. It still lists 0.2.758. All three generated lists match. The village rebuild and 107 checks passed. Next I’ll finish the combined checks and look for the release again.
![Canal after making it twice](cards-canal.jpg)

2 Jan 16:27 UTC · The park and chapel also kept all three changes, with 218 and 240 objects respectively. The new hand-drawn front test failed on six extra openings, then passed with the blank spaces kept. Next I’ll merge main into this branch and repeat the checks.
![Park street after the second Make](cards-park.jpg) ![Houses by the chapel after the second Make](cards-chapel.jpg)

2 Jan 16:25 UTC · The bridge test now checks the confirmation before Make and the moved path and deleted water afterwards. Removing distant land adds no edit. Both Undo and the second scene passed. Next I’ll check the remaining streets and a hand-drawn front.
![Three accepted finishes on the bridge approach after the second Make](cards-bridge.jpg)

2 Jan 16:25 UTC · Three accepted colours stayed on the canal houses through Make. All 214 objects were accounted for. Taking a card back after reopening now restores the original wall finish. Next I’ll compare the bridge, park and chapel.
![Two red brick homes and one yellow after the second Make](cards-canal.jpg)

2 Jan 16:21 UTC · Round 3. I removed the middle house and made the canal again. The house, garden and path stayed gone. The village rebuild also passed. Next I’ll check the wall colours after accepting and taking back a card.
![Before removing the middle home](canal-before.jpg) ![After making the canal again](canal-remade.jpg)

2 Jan 13:40 UTC · The garden edits and village tour passed. Both searches find the Dutch crossing and the precheck passed. The full run will repeat the desktop checks, including the crane window.
2 Jan 13:33 UTC · All 108 village gardens now have meshes. The drive leaves the garden’s path free. Nine canal homes used the numbered street designs on their editable walls. I’m checking the tour, the guide and the full set of garden edits.

23:49 UTC · All four costs are below 1.6 times main. Make took 42.08 s against 30.38 s. Peak memory was 1.19×, file size 1.39× and picture time 0.89×. Next is the report and the single full run.

23:46 UTC · Main now includes the Windows fix. All 189 CI helper tests passed, as did eight editing checks and the 14 joined-place checks. These views show the editable homes. I’m repeating the cost check before handoff.
![The full square](whole.jpg) ![Neighbourhoods](district.jpg)

23:38 UTC · The first canal fix replaced editable walls. I reproduced the missing wall, then kept the workshop walls and cut the openings into them. The wall edit passes, as do all 96 workshop checks. Next I’ll repeat the aerial view and timings.
![From the bank](canal.jpg) ![Looking down the street](houses.jpg)

23:33 UTC · Make grew branches six times for two bushes. It now grows them twice and keeps the same shapes at every distance. All 164 selected plant and joined-place checks passed. Next I’ll repeat the cost comparison.

23:32 UTC · The same older file opened on both versions. All 650 meshes match and both gaps measure 0 m. The first Make took 1.74 times main, so I’m cutting repeated plant work and measuring again.
![Saved place opened on main](old-main.jpg) ![Same file on this branch](old-joined.jpg)

23:24 UTC · I found a 36 cm drop in an older tunnel when Blender rebuilt the empty meshes. Seven checks now pass, including the original bridge, quay and tunnel dimensions. Next I’ll compare the two renders of one saved file.

23:22 UTC · Stop now has a turn before the new place replaces the old one. The late cancellation test failed twice before and now passes, including rebuilding afterwards. Next I’ll compare cost and a saved project.

23:21 UTC · Synced main at 7731cb609. Four checks passed for the map, the ground and reopening. The Windows change is still on the train. Next I’ll repeat the late Stop check.

23:20 UTC · The square now shows streets and homes in all four quarters. The map test passed and the cost check keeps its original inputs. Next I’ll check cancellation during Make.
![The full square](whole.jpg) ![Looking across the bridge](district.jpg)

23:14 UTC · Rebuilding saved ground now uses the last Make. The test for an older place failed before this change and passes now. Next I’ll fill the missing blocks in the invented map.

23:12 UTC · All nine homes on the canal have windows and doors facing the road. They use the existing light building model. Next I’ll check a saved place.
![The original canal camera](canal.jpg)

23:11 UTC · The road edges now stay visible up to the tunnel. All 30 tunnel checks passed. Next are the houses.
![The original tunnel camera](bore.jpg)

23:09 UTC · Rivers and falls, footpaths and cycleways, and the moor brook now start off. The test map gives an ordinary brook until peat water is selected. Next are the tunnel and canal views.

23:08 UTC · A copied terrain could lose the original’s far land. Removing it now leaves other users alone. Five checks passed, including Undo and Redo. Next are the three optional details.

23:03 UTC · Joined the world with main. All ten first checks passed, including Undo. I am varying the order of edits and updates to catch the intermittent failure.
