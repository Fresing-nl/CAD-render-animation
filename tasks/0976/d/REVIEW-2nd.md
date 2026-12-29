# 0976d Ships and boats · faults · GPT-6 Codex, 29 Dec 2026
- 0890c ac8f0b4f3 · In test_ship_platforms.py:133 turn the lifted port crane 90°. The 900 t module moves from y=31.11 to 98.53 m but offshore_crane.py:538–545 adds it at the base. ship_space.py:781 misses 60,674 tonne-metres of heeling moment.
- 0890d 2fb775c95 · 200 m bulk_carrier, open hatches, empty → grain → ore. cargo_hatches.py:228 weighs only the hatches. All three give 14,157.2 t before ballast, centre 8.335 m above keel and roll 9.80 s.
- 0890e1 3fb97871a · Repeat test_ship_work.py:80 with an empty hook too. Tower, nacelle, foundation and nothing all give 22,038.84 t before ballast and GM 14.084 m. work_mast_crane.py:439 ignores the load.
- 0890e2 5a2f29b17 · 192 m hopper, mix, 15% full. dredge_hopper.py:272,311 puts the 8,822 t load centre at +0.193 m, above its surface at −0.257 m. The fixed height distorts stability.
- 0892f 2c334fcb0 · Default paddle_board, hull_people yes → none. Both displace 88.08 kg at 50 mm with the centre 41.55 mm above keel. boat_sports.py:210 changes the rider but ship_space.py:748 treats the 76 kg above board weight as ballast.
- 0890 pairwise `git merge-tree --write-tree --name-only` conflicts in boats/ and tests (all .py). c+d share ship_frame, ship_space and test_ship_frame. c+e1 and d+e1 share looks, ship_frame, ship_parts/hulls and ship_space, d+e1 also heavy_hull. c+e2 share test_ship_cranes, d+e2 looks, e1+e2 looks, ship_frame and hulls.
- Geometry checks in progress. 1,177 individual option changes round-tripped, three incompatible bows refused.
