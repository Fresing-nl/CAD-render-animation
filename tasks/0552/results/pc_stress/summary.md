### PC check Stress (Linux, no graphics card)

19 lines in 5.9 min: PROBLEMS

```
Fresing Render PC check 0.2.389 - Stress - 2026-12-07 00:50
PC: Intel(R) Xeon(R) Processor @ 2.10GHz, 4 cores, 16 GB; renders on CPU; driver -; Linux 6.18.44-fc-v1252 (#1 SMP PREEMPT_DYNAMIC @0); Blender 5.2.3 LTS
Result: 19 OK, 0 FAILED, 0 skipped in 351 s; first run of this kind on this PC
[ OK ] stress.model 67.0 s | make 67.0 s, file 206 MB, parts placed 11228, unique parts 1995, fasteners 44 %, faces (unique) 42626, peak memory 410 MB, peak memory with helper programs 2506 MB,   at that moment: the app 410 MB,   at that moment: helper programs 2096 MB, helper programs, most at once 1
[ OK ] stress.import_normal 74.9 s | import 67.7 s, parts 11228, triangles 4.14 M, triangles (unique) 1.15 M, from cache (build + sort) 7.15 s, peak memory 1396 MB, peak memory with helper programs 2872 MB,   at that moment: the app 413 MB,   at that moment: helper programs 2459 MB, helper programs, most at once 4
[ OK ] stress.lists 2.0 s | sort parts 0.35 s, structure list 0.21 s, one redraw of the list 0.92 ms, one redraw, searching 1.76 ms, find 0.02 s, select a group 0.16 s, peak memory 1191 MB
[ OK ] stress.select 0.3 s | select all 0.07 s, deselect all 0.06 s, hover, mean 2.99 ms, hover, slowest 143 ms, peak memory 1199 MB
[ OK ] stress.hover 0.4 s | boxes made 0.05 s, before: Blender's ray, mean 6.77 ms, hover a mouse move, mean 0.75 ms, hover a mouse move, slowest 1.65 ms, peak memory 1273 MB
[ OK ] stress.panel 0.4 s | before: a redraw's whole-model work, mean 50.5 ms, after: a redraw's whole-model work, mean 1.58 ms, the first redraw of a file state 19.4 ms, peak memory 1274 MB
[ OK ] stress.solid 92.8 s | first picture 8.02 s, F12 pictures/s (Workbench render) 0.14 pictures/s, peak memory 2600 MB | FLAG: over limit
[ OK ] stress.orbit 28.6 s | turning 1.17 pictures/s, per picture 853 ms, slowest 10 % 959 ms, overlays off 1.51 pictures/s, still redraw 869 ms, first picture 1.05 s, start to answer 25.3 s, pictures 10, view 1374x925, objects 11229, triangles 4.14 M, renderer llvmpipe (LLVM 20.1.2  256 bits), backend OPENGL, peak memory 2492 MB, peak memory with helper programs 4309 MB,   at that moment: the app 2467 MB,   at that moment: helper programs 1842 MB, helper programs, most at once 1
[ OK ] stress.joint_chain 2.8 s | create 0.02 s, create the old way 0.96 s, move the axis 0.27 ms, slide 0.17 ms, rotate 0.11 ms, add a part 0.22 ms, remove a part 0.15 ms, second joint 7.03 ms, swap 0.24 ms, objects on the biggest chain 7, peak memory 2469 MB
[ OK ] stress.build 5.1 s | make joints 1.04 s, joints 8, build 0.82 s, playback 12.7 ms/frame, frames 251, coolant frame handlers, no liquid 0.00 ms/frame, peak memory 2443 MB
[ OK ] stress.build_again 5.8 s | Build again 1.25 s, Stop animation 0.61 s, objects looked at 8, before: Build again 1.60 s, before: Stop animation 0.87 s, before: objects looked at 11559, peak memory 2444 MB
[ OK ] stress.sea 17.7 s | playback, no sea 12.4 ms/frame, playback with a moving sea, Simple 12.8 ms/frame, the sea's own share, Simple 0.39 ms/frame, playback with a moving sea, Detailed 22.4 ms/frame, the sea's own share, Detailed 10.0 ms/frame, peak memory 2454 MB
[ OK ] stress.drag 1.3 s | per step 14.4 ms, slowest step 20.6 ms, peak memory 2453 MB
[ OK ] stress.drag_hidden 21.0 s | hidden parts 4876, parts 11228, per step, hidden with the eye 13.8 ms, per step, disabled 7.99 ms, per step, all shown 13.3 ms, peak memory 2460 MB
[ OK ] stress.joint_show 0.0 s | parts it moves 216, click to overlay 6.33 ms, per redraw 2.27 ms, merged picture, once 2.85 ms, peak memory 2461 MB
[ OK ] stress.clash 27.8 s | clash check 27.1 s, moments 845, clashes 42, parts left out 10860, helpers 3, reading the motion 6.55 s, motion kept 5.79 MB, peak memory 2647 MB, peak memory with helper programs 4014 MB,   at that moment: the app 2632 MB,   at that moment: helper programs 1381 MB, helper programs, most at once 3
[ OK ] stress.save 1.8 s | save 0.35 s, project file 17.1 MB, open 1.45 s, peak memory 2614 MB
[ OK ] stress.backup 0.3 s | backup 0.27 s, backup file 17.1 MB, peak memory 2570 MB
[ OK ] stress.undo 1.3 s | sort parts 0.43 s, undo step 0.04 s, undo 0.75 s, peak memory 2554 MB

Stress table:
line                     mark           s  limit      MB +helpers   before  change
stress.model             pass        67.0    120     410     2506                 
stress.import_normal     pass        74.9    150    1396     2872                 
stress.lists             pass         2.0     10    1191                          
stress.select            pass         0.3     10    1199                          
stress.hover             pass         0.4     15    1273                          
stress.panel             pass         0.4     10    1274                          
stress.solid             slow        92.8     60    2600                          
stress.orbit             pass        28.6    120    2492     4309                 
stress.joint_chain       pass         2.8     10    2469                          
stress.build             pass         5.1     30    2443                          
stress.build_again       pass         5.8     30    2444                          
stress.sea               pass        17.7     45    2454                          
stress.drag              pass         1.3     15    2453                          
stress.drag_hidden       pass        21.0     90    2460                          
stress.joint_show        pass         0.0     20    2461                          
stress.clash             pass        27.8     80    2647     4014                 
stress.save              pass         1.8     15    2614                          
stress.backup            pass         0.3     10    2570                          
stress.undo              pass         1.3     30    2554
```

Problems:
- only 19 lines, at least 24 expected
