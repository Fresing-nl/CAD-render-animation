# toolbox-format, pinned at tag v0.2

Copied read-only from the public repository `smholte/toolbox-format`, **tag `v0.2`, commit
`7aa705cd209b210e1e93bbb5467a758374f033f1`** (30 Nov 2026, MIT licence – `LICENSE`; its files are exactly the reviewed
`2d75031`), for task 0437 (before: tag `v0.1.1`, task 0245; tag `v0.1`, task 0217): the text (`FORMAT.md`), the type
list, the schemas, the reference code and checker (`tbf/`, `check.py`) and the made-up samples.
Never edit these files: a newer tag is a new task, which copies the new files and this list again.
`tests/test_toolbox_pinned.py` checks every file against the SHA-256 below.

Run the checker: `~/venv/bin/python tests/data/toolbox/tbf-v0.2/check.py <Toolbox folder>` (needs `jsonschema`,
`tools/requirements-dev.txt`).

## SHA-256

```
9a47fb333fe5b15145f36c1191ef49e0bb559a5b457102f61d8603630d468ed6  FORMAT.md
09e77793b04a7c6f758cc226c1b69be3a3cfce12dd3ddd03c0f8f78ed05dcbbe  LICENSE
29959a9872f94b4eabf8aec462594b3d70482e8282acb2c8a1e46a2a7e46bae5  check.py
e612903e58db33b504dbc659a9914c68df2d9af206348147fd72330bcd363ec6  samples/Toolbox/toolbox-folder.json
6724fbcbd4830b218484f3d573171d350a355861e6224b9b5ef83d10d5df5c86  samples/Toolbox/tools/nl.fresing.house-planner/inbox/20261118-201500-4b7d10/job.json
ee43b88c07028e6284bdba20c43493766c9434ba0b916befb6951744f52d8ac5  samples/Toolbox/tools/nl.fresing.house-planner/inbox/20261118-201500-4b7d10/sample-house.hpbake
8b8fb428419e1f007f5f23690b297dca2624733d248da7917f6611e752bb4871  samples/Toolbox/tools/nl.fresing.house-planner/toolbox.json
09311b52fc235af443610e519c7a2fb546d8b4a838305834c476f65416d9cfcc  samples/Toolbox/tools/nl.fresing.render/alive.json
9e7b52af4a27dffd28b3d38636a5b8a55c3d9da9780d745f40bee37c0f372064  samples/Toolbox/tools/nl.fresing.render/inbox/20261118-195100-9f3c2a/job.json
66244d40d0e2f4bc1cff805148e4f5b643e0e2aacbda09c5e83199d2243a44d1  samples/Toolbox/tools/nl.fresing.render/inbox/20261118-195100-9f3c2a/sample-house.hpscene
514dd8292941a36a3abfc9ccc5a200a00dc46346222cde48ceff8b14701dfcc1  samples/Toolbox/tools/nl.fresing.render/inbox/20261118-195100-9f3c2a/status.json
cedf01c97b372ac34b9ba8b3505f164e5ebb08829ed08ac8f35acb1e97bd39fe  samples/Toolbox/tools/nl.fresing.render/inbox/20261118-203000-c81e55/cancel.json
75d2de94f84f9a4f01a0330794ce1e0d15c43c826e5ddcd3c631152130dcba1e  samples/Toolbox/tools/nl.fresing.render/inbox/20261118-203000-c81e55/job.json
c84163086fd47f3ee19a5b34f8fc52649b4938981a2885d069a5310decfcb11d  samples/Toolbox/tools/nl.fresing.render/inbox/20261118-203000-c81e55/sample-house.hpscene
9af68c87ac5a2281d7adc4b17d1fcd745a5869e7a36da1cfded2def930b543ae  samples/Toolbox/tools/nl.fresing.render/inbox/20261118-203000-c81e55/status.json
f42312ec71c0440bf3f71ab4f10ae550b417dd578e251ce63e874d25fa752b04  samples/Toolbox/tools/nl.fresing.render/toolbox.json
0540032625827622bdccfd04b17c74acc9add1eea6ff8612d9eb1151b1391453  samples/files/sample-archive.zip
321c2152c240cdcb0ce9018e4d2a82239e79e1e4039b9565ccb5c4225ca98017  samples/files/sample-building.ifc
ee43b88c07028e6284bdba20c43493766c9434ba0b916befb6951744f52d8ac5  samples/files/sample-house.hpbake
66244d40d0e2f4bc1cff805148e4f5b643e0e2aacbda09c5e83199d2243a44d1  samples/files/sample-house.hpscene
d52ea15ab28b6a8dbc5a7623dd23c044eaa0f6460322c22030cc6b976e365637  samples/files/sample-model.glb
17fc8cf88bed2c140eaadc0fc5dd85accccddae86e4765bb0b58afdce7ef340a  samples/files/sample-notes.csv
96abb956d3050d7e64d11ddabdb6d76fc0aad26e9b9d2ee86ad9d2a657837876  samples/files/sample-part.step
2bbde5b3dc6ade86c077a399eca739d0f32efc04dc00fc3568a04678153e6adb  samples/files/sample.unknownkind
892560e74ac6a6375f04bc839713accfd3222da2e9507bab0d0ed0cb13cfe907  schemas/alive-0.schema.json
1907a7ea310f7688f99bca20ed615d20cd335ac293666bbf7994a78a2eba4880  schemas/cancel-0.schema.json
c0127bf69f44a14943c5d0387dc90ed1109e451565bb58888661d875cf0e8497  schemas/folder-0.schema.json
624c34b5041f40d6b19d076439c3cafeca289ca805b6ebe1490075ea2a7e3fa7  schemas/job-0.schema.json
a11b06f960604da1b881789d6f69553d88e3b97ec002a43cf73125c1e1697ce2  schemas/status-0.schema.json
d187709ee5744b64b2fa936149fcc869da6869fb70ed3319eb97118a81bd2fee  schemas/tool-0.schema.json
d5b862ba36b6775dde036a692fc9a3d790196d92cf1785a75b6209cfccf606e5  schemas/types-0.schema.json
371588c48fbdd77997a3911e0777cc1e765fc728906344ce8488c4d8cd0db0f0  tbf/__init__.py
c2f723aa702cc86cd98fa1df1aaaf06fca38be0cd699904cbc11b3afeccc9bd7  tbf/check.py
68d368d5d03d228c75d5ac0ab204c73bb30a4468d26909e7ce324e8e7661cc38  tbf/detect.py
008aa289a3ad1e9d8222ebef3829e25f33a9f3730765fa3fe2927e2e7f7cedaa  tbf/folder.py
7ebb19af37dd9012340ab3c8ebf843c50e1b1dfde87adea97e4b1ddbe2b6643d  tbf/names.py
e8b40cc12a2fbaf845b7c89c1a09fd74948d85369cffe2984ab0340c922c4529  types.json
```
