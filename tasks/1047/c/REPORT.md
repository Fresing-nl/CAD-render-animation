# 1047c · Under water

**Meant to reach** &nbsp; Give the sea life and movement while keeping the work in view.

**Reached** &nbsp; Both requested North Sea films are ready. Three shoals turn behind a monopile and one of two plaice darts away above a cable.

**Not part of it** &nbsp; The five floors in 0805 have no tropical reef, so the optional third film is out. The two films have a fixed camera and simplified light and water.

**Next** &nbsp; Owner's look and lead review. Check the strength of the silver flashes and the plaice as it rises.

[Review both films](../../1047_page/c/README.md) · [Progress and pictures](PROGRESS.md) · [Reference photos, drawings and films](REFERENCES.md) · [MP4 copies](https://github.com/Fresing-nl/fresing-render-clips/tree/1047c/1047c)

## How to try it

Choose **Open sea**, put the camera under the surface, then **5 Scene & Render > Life > Add life**. Start with a clear view of a leg or cable. Keep the camera at least 1.5 m from the fish. Change **Start number** to try another group. Use moving water for sway. **Leave life off for surveys.** Both the button and the sea life ticks warn that a viewer could take the animals for real sightings.

* The six fish, harbour seal, moon jellyfish, brown crab, common starfish and weed use the 1047b list, seed, near and far shapes and whole-path checks. The core needs only Python and NumPy. Blender samples the motion table by frame in Geometry Nodes. There is no new playback handler.
* Horse mackerel, pouting and sprat follow a group turn. Speed drives tail phase through distance travelled. Approaching moving bounds open lanes, then the fish return. This works from geometry for a moving cable, diver or robot. Whole tracks can be discarded where there is no clear route. Cod and wrasse favour nearby rocks. Plaice rise on approach or at a seeded time. Only an accepted fish can leave a puff of sand.
* The reader samples the evaluated bed and sea, including bed translation. The normal 0841 water volume supplies colour and attenuation. Silver flanks use a reflective finish. New tufts use the sea's orbital velocity at their roots, including sampled points on old rope. Existing 0805 plant shapes share one swell sample near the subject. Their tips bend more than their roots. This approximation keeps the instances cheap. Simultaneous scenes sharing the same plant sources need a separate check.
* Integration for the lead to review against [the b contract](../b/CORE.md). The new kinds use discovery. I also edited the shared Blender player and operator. The original interface had no way to apply the sea finish, attach sand only to accepted tracks, bend and restore existing floor plants or show the survey warning. I excluded 0841's water helpers from solid obstacles. The fog enclosure could otherwise rule out the whole sea. No change to the shared core, user fields or file format.

## Independent comparison

I studied the [references](REFERENCES.md) before drawing. The independent reviewer drew none of the shapes. They compared both ten-second drafts and the revisions with real wreck and North Sea footage, then checked the final film files again.

| Film | First look and repair | Second look and remaining limits |
|---|---|---|
| Monopile | At 6.2–7.8 s too many pouting turned edge-on together. Staggered turns, left some holding position and strengthened the flank flash. | Clear of the pile. Flashes at 2.5–3.5 s remain softer than in close-up wreck footage. |
| Cable | At 3.25–5.46 s the dark double shadow, rim and last tail snap gave it away. Faded the shadow with lift, softened the fin edges and damped the last beat. | Clear of the cable. Sand appears near frame 78. The body still looks a little flat at peak lift. |

The last film check found no regression. For the [fish](fish.jpg) and [other animals](animals.jpg) I adjusted eyes and fins, jointed the crab legs, separated the hind flippers and curved the starfish arms. I overlapped the arm roots after the final close-up check exposed a seam. The plates use different scales. The other animals and weed have no separate ten-second film. The 1.5 m limit is enforced by clearance, with three radii for larger animals. Close-up realism for all kinds still needs the owner's eye.

The two H.264 studies are 768 × 432, 240 frames at 24 fps. The pile has 30 horse mackerel, 26 pouting and 39 sprat. For the cable I selected two clear paths by seed. The subjects and bounds are staged. Each picture samples live Blender instances over a static Cycles set using a small preview renderer for light, depth and shadow. Neither shot demonstrates the moving obstacle test or a full 0841 render. Use the project's Blender Python with Pillow, g++ and ffmpeg. In a fresh work folder run [film.py](film.py) with arguments `WORK pile base`, then `WORK pile all`. Repeat for `cable`. Use `WORK fish` and `WORK animals` for the plates.

## Cost beside the public 11,228-part topside

Linux, Intel Xeon Platinum 8573C, Blender Python 5.2.3, Cycles CPU with four threads. Simple sea at 8 m, camera submerged, birds omitted, amount 45, one keyed part over 240 frames. Build took 59.42 s for 81 tracks across ten kinds. No seal fit. These saved files precede the last shape refinements. They contain no detailed 0805 plants.

| Measurement | Off | On |
|---|---:|---:|
| Compressed project | 7.998 MB | 8.919 MB |
| Reopened project, median of three 24-frame passes | 136.26 ms (7.3 fps) | 122.09 ms (8.2 fps) |
| Reopened project, frame 36 after warming up, 320 × 180, one sample | 11.75 s | 13.80 s |
| Initial run, best of five 48-frame passes | 93.23 ms | 143.43 ms |
| Initial run, median of three stills after warming up, 640 × 360, two samples | 28.69 s | 35.32 s |

Frame changes include evaluation and exclude viewport drawing. Other work shared the CPU during the initial run. I repeated with both saved projects after that work stopped. Frame times overlap (112–147 ms off, 114–124 ms on), so the apparent speed gain is inconclusive. The smaller still took about 17% longer with life. Only one warmed frame per file at that size. No GPU or Windows timing. To repeat, run `tasks/0806/cost.py make WORK`, [cost.py](cost.py) with `WORK`, then again with `WORK replay`.

## Local checks and handoff

* The four Life modules passed 18 tests together. One additional test with an instanced 0805 mooring rope passed separately. The first discovery test failed before the fish existed. A later test reproduced a cod picking cover 102 m away. Restricted the search to nearby rocks and checked paths against boulders.
* Checks include all poses at both distances, single frames, a moving cable between two lanes, tail rate, seed replay, the real Open sea operator, frame restoration, save and reopen, Client view, parts, clash flags, removal and the inherited web and lifting-picture guards. In a separate Blender undo and redo check all 25 instance names and positions at frame 21 matched exactly. The crossing test uses moving bounds. A separate diver and robot shot remains untested.
* A separate detailed 0805 floor trial with the invented vessel, 6 m depth and rough sea found 3,538 rocks and 17 plant sources. The swell modifiers installed and came off cleanly. The seed had no rope. The dedicated test instanced the actual rope rotated and translated, then checked the first tuft against a strand vertex. The controlled swell test checks root and tip positions at two times and after removal.
* Four guide checks passed including search. The [guide](../../../docs/guide/100-scene/115-life.md), panel picture, survey warnings and [What's new](../../../changes/1047c.md) are included. Captured the actual Life panel in isolation in desktop Blender 4.3.2. The add-on tests ran with bpy 5.2.3. Blender warned about deprecated node switches and the read-only preferences cache. Project files saved and reopened.
* Checked local links, JPEG sizes, MP4 streams and matching hashes in both repositories. The separate clips branch is `1047c`, folder `1047c`, commit `95f5f16`. The read-only agent `review` performed the visual comparisons. I made the changes. No merge or post-merge rework.
* Branch `task/1047c-fish` starts at `origin/task/1047b-birds` (`6e03f2464`, CORE STANDS). Brief read on main at `989dc17f1`. Every commit carries `[skip ci]`. Zero GitHub runs requested. No queue, merge, main or task-list change. The lead handles integration after the owner's answer.
* The brief names **GPT-6.3 Astra · High**. The session identifies itself as Codex on GPT-6. The precise picker label and effort are unavailable here. High is appropriate for the geometry, clearance, lighting and playback work.
