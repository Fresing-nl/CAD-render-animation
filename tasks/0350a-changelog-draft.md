- **Old test-version projects: five load-time upgrades taken out** (there are no real user projects yet; full
  compatibility starts with the baseline version). A project made with an early test version still opens without an
  error; what it gets now:
  - **CNC machine acceleration** (before 0.2.83): the project now uses acceleration like a new one, so its moves take
    a little longer. Untick **Speed up and slow down (acceleration)** in 4 Motion > CNC machine for the old timing.
  - **Tool changer** (before 0.2.45): a "Tool changer" animation no longer turns the machine into a carousel changer
    by itself. Pick **Carousel / umbrella** in 4 Motion > CNC machine > Tool changes.
  - **Milling's interface lock** (before 0.2.43) is no longer put on at open; it comes on with the next Build.
  - **Joint drivers** (before 0.2.30): a joint within 0.1 mm of its CAD place may sit on it. Re-import the model.
  - **Props for scale** (before 0.2.124) keep their old plain look. Delete them and add them again for the detailed
    look.
  - **Weather steps** (before 0.2.228): a Weather & time step of such a project uses its own drop size, lightning, mist, hail
    and heat (none, normal drops) instead of the weather before it. Set them in the step.
  - **Workspace** (before 0.2.152; test tour and demo before 0.2.164): such a project opens in your default workspace
    like any other. Make the test tour or demo project again for the unlocked one.
  - **Way covers** (before 0.2.61): a project with the old single way cover opens without it. Set the cover up again in
    4 Motion > Way covers.
- Opening a project is a little quicker (measured below in the task report).
