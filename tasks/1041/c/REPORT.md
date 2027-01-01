0885a stays out under rule 5. Porting and validating the new level across the current fleet exceeds an hour.

# 1041c – Older ones with your OK

- 0885a had ten conflicts. The old bake and assembly paths assume one set of levels. Main now caches individual levels, handles Full separately and scales whole trucks. Bus, machine, transporter, trailer and train budgets still have three entries. The old collapse routine also lacks main’s normal and crease protections. Kept main intact. The outline, wheel contact and colour comparisons at 25, 50, 100, 200 and 400 m remain open for all vehicles.
- 0887b2 included unapproved 0903c. Replayed only the city van from 21e4a8b2b on its original base to keep 0903c separate for 1042b. Kept main’s large van slots, bow and part checks, plus the sliding rail fix.
- Combined van_kit thinning controls and retained main’s wheel pairing. Combined both sets of measurements, cameras and VAN-WAY notes.
- All 15 city tests and four city slot checks passed. The single file took 506 s here. Split it for CI.
- Settle regenerated unrelated crane and workshop crane key counts in the steps dump. Retained main’s reference curves.
