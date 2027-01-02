# 1050z – Libraries

2 January 2027 · Started at `origin/lead/join-c` (a77a7f9c6) while main was 0.2.758. [Progress and pictures](PROGRESS.md).

## The moderate alert

GitHub's push response reports [one moderate alert](https://github.com/Fresing-nl/CAD-render-animation/security/dependabot/1). I could not read the private alert. The only advisory returned for any of the pinned Python releases was [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) (CVE-2026-137940) on [Pillow 13.0.0](https://pypi.org/pypi/pillow/13.0.0/json). ImageMath could crash on signed integer image arithmetic. No Python file calls ImageMath. Tools, tests and task scripts import PIL. The extension does not import it, and neither the manifest nor the Windows wheel list ships it.

Updated to [Pillow 13.1.0](https://pypi.org/project/pillow/13.1.0/). The source distribution's `src/_imagingmath.c` now guards both operations. The icon generator's byte check failed after the upgrade. Rebuilt both files with `tools/make_app_icon.py` and compared decoded pixels. Zero channels changed at all eight icon sizes and on the 1000 × 500 splash. No visible change. The notice check also caught missing entries for pytest-xdist and execnet.

## Package inventory

Compared the exact pins in tools/requirements-dev.txt, the Windows build and the viewer builder with PyPI's version and project JSON and npm's version and latest records on 2 January. “Current” is the registry release, not a recommendation to switch. Licences are package declarations. This comparison does not certify every transitive component.

| Package | Starting pin | Current | Withdrawn pin | Declared licence and change |
| --- | --- | --- | --- | --- |
| bpy | 5.2.3 | 5.3.1 | No | GPL-3.0 unchanged. Keep matched to Blender LTS |
| cadquery-ocp (development) | 8.0.1.1.0 | 8.0.1.2.0 | Yes | Apache-2.0 now also names LGPL-2.1-only WITH OCCT-exception-1.0 |
| cadquery-ocp-novtk (app) | 8.0.1.1.0 | 8.0.1.2.0 | Yes | Same correction |
| cadquery-ocp-proxy | 8.0.1.1.0 | 8.0.1.2.0 | Yes | Apache-2.0 unchanged |
| manifold3d | 3.5.4 | 4.0.0 | No | Apache classifier unchanged |
| pypdfium2 | 5.15.2 | 5.16.1 | No | BSD-3-Clause, Apache-2.0 and dependency licences unchanged |
| numpy | 2.5.4 | 2.6.0 | No | Zlib drops from the expression. BSD-3-Clause, 0BSD, MIT and CC0-1.0 remain |
| pillow | 13.0.0 | 13.1.0 | No | MIT-CMU unchanged. Updated |
| pytest | 9.2.0 | 9.2.0 | No | MIT unchanged |
| pytest-xdist | 3.8.0 | 3.9.0 | No | MIT unchanged |
| execnet | 2.1.2 | 2.1.2 | No | MIT unchanged |
| markdown | 3.11.2 | 3.11.5 | No | BSD-3-Clause unchanged |
| jsonschema | 4.26.0 | 4.26.0 | No | MIT unchanged |
| three (viewer) | 0.180.0 | 0.188.0 | Available, no deprecation | MIT unchanged |
| esbuild (builder) | 0.25.10 | 0.28.2 | Available, no deprecation | MIT unchanged |

## STEP licence

PyPI gives “License fixes in newer release” on [OCP](https://pypi.org/pypi/cadquery-ocp/8.0.1.1.0/json), [no-VTK](https://pypi.org/pypi/cadquery-ocp-novtk/8.0.1.1.0/json) and [proxy](https://pypi.org/pypi/cadquery-ocp-proxy/8.0.1.1.0/json). The [maker's replacement](https://pypi.org/project/cadquery-ocp-novtk/8.0.1.2.0/#licensing) separates the Apache bindings from the OCCT terms. Its Windows build manifest names OCCT 8.0.1, the FreeType ordering patch and [build revision 787f710](https://github.com/CadQuery/ocp-build-system/tree/787f710d0b701fecf2676abc0bd71386e5db8796). The new wheel carries licence texts, notices, build provenance and corresponding source pointers. Keep these with the wheel when distributing it. The small proxy tracks versions and contains no OCCT libraries.

Both Windows no-VTK wheels contain 47 TK DLLs and 24 other DLLs. The old wheel lacks those notice files. Our two notices already distinguish the licences, and the installer and extension already supply the Apache, LGPL, exception and codec texts separately. The new wheel's THIRD-PARTY-NOTICES.txt identifies two compiled components missing from our list. The old OCP module also contains pybind11 names and TKDEGLTF contains RapidJSON names. Added the OCP NOTICE, pybind11 and RapidJSON texts from the maker's Windows wheel to both distributions via licenses/third-party, with their sources. The JSON licence paragraph in RapidJSON's full text concerns its separate jsonchecker tests. The wheel contains no such directory. The replacement's patched-source manifest describes that build only.
