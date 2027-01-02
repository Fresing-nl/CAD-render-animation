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

## Reader comparison and decision

**Keep the current reader and proxy together for now.** I treated the Windows download as part of the size requirement. The replacement increases it by 1,737,964 bytes (3.64%). Its installed files are smaller. The cache format and results are unchanged, so CACHE_VERSION stays 13. No workflow changed. A later switch needs both OCP_VERSION workflow pins changed together with tools/web_setup.sh, tools/requirements-dev.txt, tools/build_release.py, blender_manifest.toml and both notices. The lead also owns the setup examples in CLAUDE.md.

Linux cloud, Xeon Platinum 8573C, four CPU quota, Python 3.13.5. Measured the CPython 3.13 no-VTK wheels and matching proxies from PyPI, verified against the registry SHA-256 values. Unpacked sizes sum archive entries before filesystem overhead.

| Reader plus proxy | 8.0.1.1.0 | 8.0.1.2.0 |
| --- | ---: | ---: |
| Windows x64 download, bytes | 47,754,221 | 49,492,185 |
| Windows unpacked, bytes | 175,197,140 | 172,667,356 |
| Linux x64 download, bytes | 66,812,323 | 78,371,403 |
| Linux unpacked, bytes | 394,725,072 | 422,941,139 |

Ran `read_step` at normal quality, no helpers, no cache reuse, against each distinct input from all 210 tracked STEP paths (including 15 gzip files). Of 129 distinct inputs, **128 models matched**. Compared SHA-256 of meshes.npz and sorted tree data excluding seconds_* stats. Each reader produced 167,558,246 mesh bytes. Both rejected the empty DATA section in the Toolbox sample-part.step with “STEP transfer failed”.

The first sweep took 555.04 s versus 643.36 s with other work overlapping. The median per-model new/old ratio was 0.996. To check load effects, warmed both with test_car and ran six paired batches on separate cores, swapping cores each round. Each batch read truck, atc, ground_cut, mill_cabinet, 5axis, 4axis, toolpath, mill, jets and waycover_c from tests/data. Median elapsed 52.56 versus 52.31 s, median CPU 37.56 versus 36.95 s. Median of the six paired elapsed ratios 1.018. Similar in that sample, too variable to promise equal performance across the collection or on Windows. [Timings](reader.jpg).

## Checks and handoff

94 distinct pytest checks passed across test_appicon, test_web_setup, test_about, test_importer, test_step_meta, test_facets and test_import_composite. Reran the 13 About checks after the final text changes. Checked installed copies of all three additions byte for byte. Main brought into this branch through 921bd858f. The task status was changed on the work branch only.

The packaged Linux install and self-test on Blender 5.2.3 passed, including STEP, CPU render and the two queued render checks. Three GPU checks skipped. Windows-only checks require GitHub. The package check preceded final wording edits in the notices and sources list. The staging tests passed again after those edits.

One full run requested for this branch including the Windows install. This cloud allows selected Git repositories over HTTPS only and blocks the GitHub API. The lead needs to check the [Tests result](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1050z-libraries). No queue or merge into main.

Codex (GPT-6). The brief requests GPT-6.3 Astra · Medium. The exact picker label and effort are unavailable here. Medium seems appropriate for this audit. No subagents.
