# 1041d · Where the suspension touched

[Compare the three trucks](../../1041_page/d/suspension.mp4) · [Original drive](../../1019/a/drive.mp4) · [Report](REPORT.md)

## The 108 original frames

I replayed 1019a at `4e0f2aed9` and the joined truck with [the same drive and rear wheel strokes](film_scan.py). The scan covers the rear assembly in the shot and the moving service lines. The largest displacement was **115.79 mm** between a radius rod and the air spring seat. The seat and rod met in all 108 frames. None of the eleven pairs intersected on the second pass.

The dimensions below are the shortest **tested movement along a truck axis** needed to separate the two triangle meshes at a contact. I tried both signs of all three axes and refined the distance to within 0.25 mm. The numbers describe a way to clear the surfaces. They do not measure material compression. A hit frame counts once per pair even when both sides touched. Frame numbers start at zero. Positive travel is up.

| Parts | Frames hit | Worst frame | Left mm | Right mm | Move mm | Joined hits |
|---|---:|---:|---:|---:|---:|---:|
| air spring foot/radius rod | 82 | 37 | -91.8 | -97.7 | 87.07 | 0 |
| air spring seat/radius rod | 108 | 36 | -86.6 | -99.5 | 115.79 | 0 |
| air spring/air spring seat | 18 | 9 | 69.3 | 79.6 | 5.76 | 0 |
| axle housing/stabiliser | 108 | 43 | -95.8 | -61.3 | 15.95 | 0 |
| cross tube/v-stay | 82 | 11 | 76.6 | 75.7 | 57.90 | 0 |
| damper cover/line union | 108 | 13 | 79.9 | 67.7 | 11.58 | 0 |
| damper cover/lock hose | 108 | 37 | -91.8 | -97.7 | 30.60 | 0 |
| damper cover/pipe | 108 | 13 | 79.9 | 67.7 | 44.58 | 0 |
| damper/line union | 14 | 6 | 51.4 | 77.5 | 6.06 | 0 |
| damper/lock hose | 36 | 8 | 64.2 | 80.0 | 25.03 | 0 |
| damper/pipe | 58 | 19 | 64.2 | 24.5 | 42.99 | 0 |

## Both steering stops

The [mesh sweep](matrix.py) pairs each of 15 axle layouts with each of six rear suspensions. Six one-drive-axle layouts cannot have a rubber walking beam. All 84 supported combinations completed on the joined truck, 672 poses in all. Both wheels were up, both down, then one up and the other down in either order. Each position ran at both steering limits. A lifted axle stays up when fitted.

The setup reads **axles, rear spring, front spring, reduction, lift**. Front choices rotate through automatic, parabolic, leaf pack, air, independent and hydraulic. Steel replaces independent on driven or double front axles. Single and hub reduction alternate. The signs denote the two limits of the steering command. Positions list left then right.

The following table gives the worst original result per pair across completed sweeps. On 20 original setups a tight hose or bend stopped the sweep. Those rows have no reliable original maximum. All of them ran to both stops after the changes.

| Parts | Move mm | Original setup | Wheel positions · lock | Joined |
|---|---:|---|---|---|
| air spring foot/air spring plate | 2.71 | 8x4_three steel steel hub up | bump / bump · + | Clear |
| air spring foot/radius rod | 89.15 | 10x8 steel auto single up | droop / droop · + | Clear |
| air spring seat/radius rod | 113.65 | 8x8 air leaves single | droop / droop · + | Clear |
| air spring/air spring seat | 19.20 | 8x4_three steel steel hub up | bump / bump · + | Clear |
| air spring/stabiliser | 27.16 | 8x4_three air_two air hub up | bump / bump · + | Clear |
| axle housing/stabiliser | 29.51 | 8x8 steel air hub | droop / bump · + | Clear |
| brake hose/tyre | 47.71 | 10x8 hydraulic steel single up | droop / droop · − | Clear |
| cross member/propshaft | 23.45 | 8x8 steel air hub | droop / bump · + | Clear |
| cross member/v-stay | 14.85 | 6x6 air_two steel hub | droop / droop · + | Clear |
| cross tube/v-stay | 71.89 | 8x2 hydraulic leaves single up | bump / bump · + | Clear |
| damper cover/line union | 11.58 | 8x8 air leaves single | droop / bump · + | Clear |
| damper cover/lock hose | 66.51 | 8x6 air steel hub | bump / droop · + | Clear |
| damper cover/pipe | 44.58 | 8x8 air leaves single | droop / bump · + | Clear |
| damper/line union | 14.84 | 8x4_three steel steel hub up | bump / bump · + | Clear |
| damper/lock hose | 36.05 | 8x4_three air auto single up | bump / bump · + | Clear |
| damper/pipe | 38.86 | 8x4_three air_two air hub up | bump / bump · + | Clear |
| mudguard stay/tread | 69.26 | 8x4_three leaves leaves single up | droop / droop · − | Clear |
| mudguard stay/tyre | 162.95 | 8x4_three steel steel hub up | droop / bump · − | Clear |
| propshaft/stabiliser | 63.07 | 8x8 air leaves single | droop / droop · + | Clear |
| sensor cable/tyre | 9.39 | 10x8 hydraulic steel single up | droop / droop · − | Clear |
| spring arm/track rod | 18.50 | 10x8 air_two leaves single up | droop / bump · − | Clear |
| spring beam/track rod | 48.87 | 6x2_steered steel independent single up | droop / bump · + | Clear |

The wheel checks include the tyre and tread against the guard, stays, rail, springs and service lines. The shaft and fork checks include the crossmembers, tubes and axle housing. The scan also compares steering rods with the suspension, stabiliser with the housing and links, and the spring seat with its bellows and rod. Clear means no triangle crossing among the pairs listed in the script at those positions. The 504 random trucks exercise additional wheel travel, steering, line ends and rod geometry separately.

## Worst original contact or interruption per setup

| Setup | Original | Joined |
|---|---|---|
| 4x2 air auto single | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 4x2 steel steel hub | damper cover/pipe · 44.58 mm · droop / bump · + | Clear |
| 4x2 leaves leaves single | damper cover/pipe · 44.58 mm · droop / bump · + | Clear |
| 4x2 air_two air hub | damper cover/pipe · 44.58 mm · droop / bump · + | Clear |
| 4x2 hydraulic hydraulic hub | axle1.right brake bends too sharply. | Clear |
| 6x2 air steel hub up | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 6x2 steel leaves single up | air spring seat/radius rod · 73.78 mm · droop / droop · + | Clear |
| 6x2 leaves air hub up | air spring seat/radius rod · 73.78 mm · droop / droop · + | Clear |
| 6x2 air_two independent single up | cross tube/v-stay · 59.52 mm · bump / bump · + | Clear |
| 6x2 hydraulic auto single up | axle1.right brake bends too sharply. | Clear |
| 6x4 air leaves single | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 6x4 steel air hub | mudguard stay/tread · 26.77 mm · droop / bump · − | Clear |
| 6x4 leaves independent single | mudguard stay/tread · 22.75 mm · droop / bump · + | Clear |
| 6x4 air_two hydraulic hub | axle1.right brake bends too sharply. | Clear |
| 6x4 rubber auto single | mudguard stay/tread · 18.30 mm · droop / bump · + | Clear |
| 6x4 hydraulic steel hub | cross tube/v-stay · 44.62 mm · bump / bump · + | Clear |
| 6x2_steered air air hub up | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 6x2_steered steel independent single up | mudguard stay/tyre · 102.86 mm · droop / bump · − | Clear |
| 6x2_steered leaves hydraulic hub up | axle1.right brake bends too sharply. | Clear |
| 6x2_steered air_two auto single up | mudguard stay/tyre · 104.17 mm · droop / bump · − | Clear |
| 6x2_steered hydraulic leaves single up | mudguard stay/tyre · 116.24 mm · droop / bump · − | Clear |
| 8x4 air steel single | mudguard stay/tyre · 139.29 mm · droop / bump · − | Clear |
| 8x4 steel hydraulic hub | axle1.right brake bends too sharply. | Clear |
| 8x4 leaves auto single | mudguard stay/tyre · 139.29 mm · droop / bump · − | Clear |
| 8x4 air_two steel hub | mudguard stay/tyre · 138.86 mm · droop / bump · − | Clear |
| 8x4 rubber leaves single | mudguard stay/tyre · 137.49 mm · droop / bump · − | Clear |
| 8x4 hydraulic air hub | mudguard stay/tyre · 139.11 mm · droop / bump · − | Clear |
| 6x2_pusher air hydraulic hub up | axle1.right brake bends too sharply. | Clear |
| 6x2_pusher steel auto single up | mudguard stay/tyre · 85.00 mm · droop / bump · − | Clear |
| 6x2_pusher leaves steel hub up | mudguard stay/tyre · 85.03 mm · droop / bump · − | Clear |
| 6x2_pusher air_two leaves single up | mudguard stay/tyre · 86.78 mm · droop / bump · − | Clear |
| 6x2_pusher hydraulic independent single up | mudguard stay/tyre · 99.33 mm · droop / bump · − | Clear |
| 8x4_three air auto single up | mudguard stay/tyre · 162.55 mm · droop / bump · − | Clear |
| 8x4_three steel steel hub up | mudguard stay/tyre · 162.95 mm · droop / bump · − | Clear |
| 8x4_three leaves leaves single up | mudguard stay/tyre · 162.55 mm · droop / bump · − | Clear |
| 8x4_three air_two air hub up | mudguard stay/tyre · 162.95 mm · droop / bump · − | Clear |
| 8x4_three rubber independent single up | mudguard stay/tyre · 162.72 mm · droop / bump · − | Clear |
| 8x4_three hydraulic hydraulic hub up | axle1.right brake bends too sharply. | Clear |
| 10x4 air steel hub up | mudguard stay/tyre · 141.80 mm · droop / bump · − | Clear |
| 10x4 steel leaves single up | mudguard stay/tyre · 149.00 mm · droop / bump · − | Clear |
| 10x4 leaves air hub up | mudguard stay/tyre · 141.80 mm · droop / bump · − | Clear |
| 10x4 air_two steel single up | mudguard stay/tyre · 150.98 mm · droop / bump · − | Clear |
| 10x4 rubber hydraulic hub up | axle1.right brake bends too sharply. | Clear |
| 10x4 hydraulic auto single up | axle1.right brake bends too sharply. | Clear |
| 4x4 air leaves single | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 4x4 steel air hub | damper cover/pipe · 44.58 mm · droop / bump · + | Clear |
| 4x4 leaves steel single | damper cover/pipe · 44.58 mm · droop / bump · + | Clear |
| 4x4 air_two hydraulic hub | The hose from axle1.right speed feed to axle1.right speed socket pulls tight. | Clear |
| 4x4 hydraulic steel hub | The hose from axle2.axle lock feed to axle2.axle lock socket pulls tight. | Clear |
| 8x2 air air hub up | mudguard stay/tyre · 139.11 mm · droop / bump · − | Clear |
| 8x2 steel steel single up | mudguard stay/tyre · 139.29 mm · droop / bump · − | Clear |
| 8x2 leaves hydraulic hub up | axle1.right brake bends too sharply. | Clear |
| 8x2 air_two auto single up | mudguard stay/tyre · 139.54 mm · droop / bump · − | Clear |
| 8x2 hydraulic leaves single up | mudguard stay/tyre · 137.49 mm · droop / bump · − | Clear |
| 6x6 air steel single | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 6x6 steel hydraulic hub | The hose from axle1.right speed feed to axle1.right speed socket pulls tight. | Clear |
| 6x6 leaves auto single | brake hose/tyre · 30.32 mm · droop / droop · − | Clear |
| 6x6 air_two steel hub | damper cover/lock hose · 64.76 mm · bump / droop · + | Clear |
| 6x6 rubber leaves single | axle housing/stabiliser · 29.25 mm · droop / droop · + | Clear |
| 6x6 hydraulic air hub | The hose from axle2.axle lock feed to axle2.axle lock socket pulls tight. | Clear |
| 10x8 air hydraulic hub up | The hose from axle1.right speed feed to axle1.right speed socket pulls tight. | Clear |
| 10x8 steel auto single up | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 10x8 leaves steel hub up | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 10x8 air_two leaves single up | mudguard stay/tyre · 91.74 mm · droop / bump · − | Clear |
| 10x8 rubber air hub up | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 10x8 hydraulic steel single up | mudguard stay/tyre · 95.11 mm · droop / bump · − | Clear |
| 8x4_pusher air auto single up | mudguard stay/tyre · 160.69 mm · droop / bump · − | Clear |
| 8x4_pusher steel steel hub up | mudguard stay/tyre · 159.49 mm · droop / bump · − | Clear |
| 8x4_pusher leaves leaves single up | mudguard stay/tyre · 160.69 mm · droop / bump · − | Clear |
| 8x4_pusher air_two air hub up | mudguard stay/tyre · 159.49 mm · droop / bump · − | Clear |
| 8x4_pusher rubber independent single up | mudguard stay/tyre · 160.85 mm · droop / bump · − | Clear |
| 8x4_pusher hydraulic hydraulic hub up | axle1.right brake bends too sharply. | Clear |
| 8x6 air steel hub | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 8x6 steel leaves single | mudguard stay/tread · 49.03 mm · bump / droop · + | Clear |
| 8x6 leaves air hub | mudguard stay/tread · 52.82 mm · bump / bump · + | Clear |
| 8x6 air_two steel single | damper cover/lock hose · 64.64 mm · bump / droop · + | Clear |
| 8x6 rubber hydraulic hub | The hose from axle1.right speed feed to axle1.right speed socket pulls tight. | Clear |
| 8x6 hydraulic auto single | The hose from axle1.right speed feed to axle1.right speed socket pulls tight. | Clear |
| 8x8 air leaves single | air spring seat/radius rod · 113.65 mm · droop / droop · + | Clear |
| 8x8 steel air hub | mudguard stay/tread · 57.77 mm · bump / bump · + | Clear |
| 8x8 leaves steel single | mudguard stay/tread · 52.37 mm · bump / droop · + | Clear |
| 8x8 air_two hydraulic hub | The hose from axle1.right speed feed to axle1.right speed socket pulls tight. | Clear |
| 8x8 rubber auto single | mudguard stay/tread · 52.37 mm · bump / droop · + | Clear |
| 8x8 hydraulic steel hub | The hose from axle3.axle lock feed to axle3.axle lock socket pulls tight. | Clear |
