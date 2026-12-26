# Warehouse trucks: real sizes beside ours (task 0891c, group W)

Links only, no pictures of a make. mm. The real numbers come from `REF-machines.md` c (data sheets, read there); **[E]** = our own estimate. "Ours" = what `tools/truck_check.py` measures.

| Kind | Real | Ours | Source |
| --- | --- | --- | --- |
| Reach truck, 1.4 – 2.5 t | 2,366 – 2,673 long, 1,270 wide, guard 2,110; the mast slides out 572 – 644 | 1.6 t: 2,490 × 1,270 | [R14–R25](https://www.linde-mh.com/media/Datasheets/EN_ds_r14_r25_hd_w_n_1120_en_d_1224_view_1.pdf) |
| Stacker, walked, 1.4 – 2 t | 1,950 long (800 without the forks), 800 wide, mast 1,915 lowered, lifts 1,844 – 5,316 | 1.4 t: 1,950 (+ the tiller) × 800 × 1,872, lifts 2,800 | [L14](https://www.linde-mh.com/media/Datasheets/EN_ds_l14_20_br1173_en_b_0315_view.pdf) |
| Pallet truck, ridden standing, 2 – 2.5 t | 2,276 long, 3,526 with forks of 2,400; 790 wide; lifts 125 | 2,276 and 3,526 × 790 | [T20/T25](https://www.linde-mh.com/media/Datasheets/EN_ds_t20_25_ap_sp_1156_en_c_0225_view.pdf) |
| Pallet truck, walked, 1.6 – 2 t | 2,102 long, 720 wide with the tiller up, lifts 125 | 1.6 t: 1,870 (+ the tiller) × 700 | [T16P/T20P](https://www.linde-mh.com/media/Datasheets/EN_ds_t16_t20_p_1155_en_b_0725_view.pdf) |
| Pallet truck by hand, 2.5 t | 1,550 long (400), 525 over the forks, wheels Ø 200, rollers Ø 82, lifts 115 | 1,563 × 550 × 1,251, lifts 120 | [M25](https://www.linde-mh.com/media/Datasheets/EN_ds_m25_br033_01_en_a_0318.pdf) |
| Order picker, low, 1.6 t | 2,655 long, 800 wide, 1,422 high | 2,650 × 800 × about 1,360 | [N16](https://www.linde-mh.com/media/Datasheets/EN_ds_n16_li_1115_en_a_0819_view.pdf) |
| Tow tractor, pulls 6 / 8 t | 1,830 long, wheelbase 1,190, 996 wide, 1,915 high, coupling 285 / 340 / 395, deck 645 high | 1,830 (+ coupling) × 996 × 1,915 | [P60/P80](https://www.linde-mh.com/media/Datasheets/EN_ds_p60_p80_1191_01_en_c_0523_view.pdf) |
| Trolley behind it | 1,300 long, 850 wide, bed 200 – 300, bar 500 – 900 [E] | 1,300 × 850, bed 275, bar 620 | – |
| Stacker without a driver, 1.2 t | 1,785 long (535), 887 wide, mast 1,415 lowered, lifts 1,844, laser about 2,200 [E] | 1,910 × 887, mast 1,397, laser 2,146 | [L-Matic core](https://www.linde-mh.com/media/Datasheets/EN_ds_l_matic_core_1195_01_en_b_0425_view.pdf) |

**Left out, and why:** the very narrow aisle truck where the driver goes up, and the reach truck with four-way load wheels: both are in `REF-machines.md` but not in the task's list of kinds. Say so and they can follow.
