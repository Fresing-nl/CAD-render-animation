# Controls and handling – hand-over (task 0859g)

`core/parts/controls.py`, found by the library like every kind; nothing to register. For the panel (0859b): nothing
special. The settings that are texts (`buttons`, `colours`) are typed in the one box ("3 stop green red", "70 400 red
amber") and shown there by `text(s)`; each also has a text field in the box (`ops_parts._field`), and no arrow.

| id | Typed | Turns |
| --- | --- | --- |
| `cabinet` | 800 x 2000 x 500 (x plinth) | door(s) |
| `button_box` | 3 stop green red | – |
| `signal_lamp` | 60 250 red amber green | – |
| `handwheel` | 200 x bore x spokes | wheel, its handle |
| `u_handle` | 128 x 26 | – |
| `knob` | M8, ball 32 | – |
| `lever` | M10, 108 x angle | lever |
| `castor` | 125, 160 fixed | swivel and wheel |
| `gauge` | 100 back | needle |
| `sensor` | M12, M30 out | – |
| `light_fitting` | 1200 | – |

Every plastic colour is a group of its own ("Plastic, red"): a group has one material.

**To do when `blender/parts.py` is free:** its line 642 writes a turning joint's limits to `angle_min` / `angle_max`;
the fields are `rot_min` / `rot_max`, so any kind with limits on a turning joint stops with an error. After that fix:
in `controls.py` give the cabinet's doors `low=0, high=120` and the gauge's needle `low=0, high=270`.
