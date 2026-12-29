# 0959c – Trucks, Shuffle and large ships (second AI, GPT-6 Codex, 29 Dec 2026)

## In short

**Verdict — faults. Follow-up needed.** The mixer kept its cargo through Shuffle. Its picture logo did not travel with the saved truck.
Checked on `main` at `49b8977d9` with Blender 5.2.3 as a Python module on Linux. Paths start in `fresing_render/`.

## Findings

1. **A colleague gets lettering in place of the logo (0883m, 0894b).** Choose the 8×4 site mixer, Random on Wheels (seed 3), blue and white halves, and a 101 × 33 PNG called Sample on the drum. Save as mine. Bring just the `.frvehicle` into a fresh project with an empty brand library and place it. Both logos now use a 573 × 281 picture of the word “Sample”. No warning. `core/vehicles/own.py:67–71` saves the kit name alone. `blender/vehicles.py:874–882,893–910` looks it up locally. The guide offers a one-file transfer (`docs/guide/100-scene/140-props.md:169–173`).

## Checks so far

I changed the first member of the two-trailer queue (seed 2) into that mixer, attached Cargo, shuffled, then saved the placed mixer for the transfer above. Cargo kept its parent and world position. The new project kept the paint colours and wheel choices.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Keep the logo with a saved vehicle or warn on transfer | core/vehicles/own.py, blender/ops_truck_page.py, blender/vehicles.py | M |
