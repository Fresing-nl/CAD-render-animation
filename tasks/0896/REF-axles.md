# What 0896b's axles, axle sets and springs were measured on

Links only: no picture or drawing of a maker is in this repository. Opened on 28 Dec 2026. "Search summary" = the page itself was not opened (this machine may not reach it).

## Axle sets

| Set | Wheelbase, rear overhang (m) | Empty on front / rear axles (t) | Allowed | Where |
| --- | --- | --- | --- | --- |
| 4x4 rigid | 3.7 - 4.9 (tractor 3.7 - 3.8) | 5.21 - 5.25 / 2.18 - 2.31 | 21 t | Volvo FMX <https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fmx44r3l_gbr_eng.pdf> |
| 6x6 rigid | 3.6 - 4.6 | 5.37 - 5.43 / 3.92 - 4.0 | 29 t | Volvo FMX <https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fmx66r3l_gbr_eng.pdf> |
| 8x6 rigid | 4.6 - 5.6, 0.825 - 3.225 | 7.68 / 3.29 - 3.43 | 37 t | Volvo FMX <https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fmx86rf3l_gbr_eng.pdf>; it does not say which front axle is driven: ours drives the second |
| 10x6 rigid | 4.6 - 5.6, 0.845 - 2.545 | 7.74 / 4.96 - 5.03 | 43 t | Volvo FMX <https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fmx106rft3a_gbr_eng.pdf> (the base of our 10x8) |
| 6x4 tractor | 3.0 - 3.9 | 5.13 - 5.22 / 3.53 - 3.56 | 28.5 t | Volvo FH <https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fh64t3a_gbr_eng.pdf> |
| 8x4 tractor, lifting axle in front of the two driven ones | 3.6 / 3.9, whole length 7.14 / 7.44 | 5.325 / 4.545 | 36 t | Volvo FH <https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fh84tp3a_gbr_eng.pdf> |
| 8x4 tractor, two steered axles | 4.3, whole length 7.84 | 7.18 / 3.20 | 34 t; train 70 t (200 t design) | Volvo FH, Australian sheet `fh84tf6ha_aus_engau.pdf`, same folder |
| 8x8 | first two axles 1.8 - 2.15 m apart; 4.03 - 4.85 | 11.5 - 13.6 whole (Arocs 4148: 2 x 4.124 / 2 x 2.18; TGS 41.440: 7.765 / 4.25) | 41 t (8 t a front, 13 t a rear axle) | **search summary only**: Tatra Phoenix and 158, Mercedes Arocs 4148 AK, MAN TGS 41.440 |
| 10x8 | – | – | – | **no sheet**: Tatra lists it to order. Ours = the 10x6 with the 8x8's front axles |

## Axles

| For | What | Where |
| --- | --- | --- |
| Hub reduction, one axle | 13 t, 735 kg with discs, crown wheel 295 mm, half shafts 45 mm, cast housing, dog clutch as lock, moved by an air cylinder | <https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RSH1370F_Eng_03_333186914.pdf> |
| Single reduction | 665 kg with discs, crown wheel 458 - 461 mm, train 44 t | <https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RSS1344C_Eng_01_331202088.pdf> |
| Hub reduction, two axles | 26 t; 803 + 719 kg with discs, 295 mm, hub ratio 3.33 with four planets, three locks | <https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RTH2610F_Eng_02_1875362.pdf>, 32 t: <https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RTH3210F_Eng_03_338499197.pdf> |
| Oil motors in the front hubs | 350 kg lighter than a front axle that can be switched on, 500 kg lighter than all-wheel drive; up to 450 bar, about 40 kW a wheel; frame as low as without | Mercedes (roadstars.mercedes-benz.com), MAN HydroDrive (man.eu): about 400 kg, pump on the gearbox |

## Springs

| For | What | Where |
| --- | --- | --- |
| Parabolic, front | three leaves, 1800 mm long, 90 mm wide, 100 mm travel, 7.5 - 20 t | <https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/FST-PAR3_Eng_04_338152563.pdf> |
| Leaves in a pack, two axles | 32 t, 9 or 11 leaves, 1400 mm between the axles, rubber between leaf and axle, V-stay and reaction rods | <https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RADD-TR2_Eng_02_1685312.pdf> |
| Which there are | front: 2, 3, 4 leaves or air; rear: leaves, 1 - 5 parabolic, air with 2, 4, 6 bellows an axle or pair | the model range sheets above |
| Independent front wheels | double arms, an air spring a side, steering rack | Volvo (volvogroup.com, volvotrucks.com) |

**By eye or an estimate, not from a sheet:** what springs, locks and oil motors weigh (`chassis/springs.py`, `chassis/driven.py`), how far a loaded leaf sinks (40 - 50 mm), the travel of air, rubber and hydraulic springs,
the transfer box, the electric axle's motors, the oil motors' shape, how much a driven front axle lifts the frame (120 mm; 0896a read 80 - 100 mm more).
