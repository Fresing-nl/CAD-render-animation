# 1007c – Customer files and disclosure (second AI)

Review in progress on main `b6e93c8eb` (0.2.730), 30 Dec 2026. Paths below start in `fresing_render/` unless stated. Only made-up data.

## Network findings

**The PC check can contact two more sites than the summary promises.** Compare `docs/COMPANY-USE.md:166` (“apart from the one update check”) with rows 10–11. Follow the Poly Haven and ambientCG PC checks with online access and online assets allowed. `pccheck/lines/app.py:3201,3258` calls `blender/lib_polyhaven.py:406–417` and `blender/lib_ambientcg.py:451–463`. They request `/types` and `/assets?type=hdri&limit=1` respectively. Both skip when offline. An IT department working from the summary would miss two destinations. Neither query needs customer data. Code trace.

## Fix rows

| Title | Files | Size |
|---|---|---|
| Include both asset probes in the PC check summary | docs/COMPANY-USE.md and the shipped copy | S |
