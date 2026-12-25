# Hide, show, the first click, undo: before and after (task 0875b, 25 Dec 2026)

Milliseconds, median (best – worst of the after runs), before → after. **Machine:** the web machine – Intel Xeon 2.10 GHz, 4 cores, 15 GB, **no graphics card**, real Blender 5.2.3 in a window on a virtual screen, nothing else running. ship = 24,934 objects, stress = 11,558 objects, stress-outdoor = the same with a terrain, a road and a drive. The view rows of before and after were measured in the same hour. The time is the action with the update of the scene it causes; "draw" = the 3D view drawn after it, "own" = the processor's share of that (on a PC the graphics card does it). "–" = not measured.

| what | ship | stress | stress-outdoor |
| --- | --- | --- | --- |
| the first click 3 s after a project was opened | 270 → 148 (128–168) | 113 → 64 (62–66) | – |
| a project opened (file read, the app's own work) | 3178 → 3181 (3084–3278) | 1520 → 1476 (1460–1492) | – |
| a project opened until the first click selects | 5697 → 5800 (5538–6061) | 2899 → 2882 (2881–2883) | – |
| mouse moves over the model (one move) | 0 → 0 (0–630) · own 0 | 0 → 0 (0–652) · own 0 | 0 → 0 (0–666) · own 0 |
| a click on a part (selected and drawn) | 766 → 784 (228–802) · own 509 | 706 → 765 (106–786) · own 561 | 747 → 740 (103–748) · own 558 |
| Hide selected | 1912 → 282 (277–286) · draw 840 · own 662 | 906 → 167 (138–179) · draw 822 · own 633 | 881 → 134 (132–176) · draw 810 · own 622 |
| Show all (after one Hide) | 2051 → 498 (491–500) · draw 824 · own 634 | 979 → 280 (279–301) · draw 837 · own 650 | 956 → 252 (240–257) · draw 811 · own 629 |
| Show all (the mouse had rested since the Hide) | 2266 → 1483 (1467–1491) · draw 806 · own 630 | 952 → 762 (735–808) · draw 812 · own 630 | 953 → 762 (725–773) · draw 848 · own 622 |
| Show only selected | 2091 → 1327 (1319–1438) · draw 330 · own 191 | 882 → 631 (629–644) · draw 266 · own 102 | 863 → 621 (617–624) · draw 299 · own 134 |
| Back to everything | 2645 → 1367 (1351–1393) · draw 828 · own 648 | 1018 → 667 (648–730) · draw 774 · own 605 | 968 → 631 (601–713) · draw 786 · own 608 |
| Undo (Ctrl+Z) | 1764 → 1647 (1611–1803) · draw 851 · own 663 | 786 → 768 (742–818) · draw 692 · own 547 | 914 → 802 (789–861) · draw 765 · own 587 |
| Redo | 1754 → 1683 (1629–1693) · draw 854 · own 680 | 814 → 770 (747–837) · draw 780 · own 606 | 940 → 779 (775–796) · draw 730 · own 570 |

**What waits for a resting mouse** after a Hide (once, the app holds for it): about 0.9 s on the stress model, 1.9 – 2.2 s on the ship (`hide_later.finish` with its update, 343 parts, Blender as a module). It was part of every Hide before.

The spread between two moments of this machine is 20 – 30 %: the same "before" measured in the morning gave 2475 instead of 1912 ms for Hide on the ship.
