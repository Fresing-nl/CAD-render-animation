# 0976b – Special trucks · second AI, GPT-6, 29 Dec 2026 · faults, checks continuing
- **0894c** dc0c423bb · In test_car_decks, take sp from layout(""), then F.FRAME.layout(V.change(sp, load=0)). Five cars still weigh 5.85 t but load is 0 and clashes is empty. truck_space.py:467–482 checks the minimum only on Auto. The steering sum loses the cargo.
- **0894c** car_decks.py:476,819 · arrange(Carrier(8.4,.825,((6.,.394),),weight=1500), (CARS["small"].sized(weight=4000),)) gives ok, no words. places raises the 2,600 kg slot to 4,000. The separate site limit remains 1,500.
- **Together** git merge-tree --write-tree on 0894d/e/f in pairs conflicts in test_truck_bodies_special.py and truck_special_sheet.py. Keep all three sets of cases.
- **Fix** Enforce actual cargo and fixed payload limits · truck_space.py, car_decks.py and tests · M.
