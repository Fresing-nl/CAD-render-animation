# 0976f Machines · faults · GPT-6 Codex, 29 Dec 2026
- 0889b f677220f0 · 62 ft roll_trailer, bend 40°. Normal vertices span 15.62 m across y, size().width stays 2.50 m as at 0°. _carrier.py:74 turns the pieces, roll_trailer.py:133 reports the straight footprint. Unsafe as a clearance measure.
- 0889b · Default air_platform with 10 t added. per_pair gives 3.9 t per cushion (4), per_wheel puts 7.7 t on each of two drive wheels. _carrier.py:176 bypasses air_platform.py:181. API only, no screen caller found.
- 0891b 160aa280c · machine_hits.hits on the default machine_forklift layout, to_lift and to_side zero. Both lift lugs cut the mast rails by 16 mm and the ties by 20 mm with no warning. Still hits at 30 mm lift, clears at 100 mm (forklift_diesel.py:340).
- 0908b bf32c92f5 + 0908e 0811e7b9e · spec.random_spec(1, {"design":"machine_walker"}), sum len(p.T) in design.make. b gives 384,519 Close-up and 67,949 Normal, e gives 62,316 Normal and 7,084 Traffic. Limits 350,000 / 60,000 / 6,000. test_walker_look.py:83 checks the default only.
- 0908e · Default machine_walker, to_lift_fl −28, to_side_fl 50. No layout warning, machine_hits.hits measures 18 mm overlap between upper frame and left front leg (walker_legs.py:116).
- Pairwise git merge-tree conflicts under vehicles/ include 0889b+e (__init__, assembly, far), 0891e+f (looks, machine_frame, bodies, machine_space), f+g (machine_frame, earth_cabs), 0908b+e (walkers, digger_arms_more, couplers).
- Random builds and movement checks in progress.
