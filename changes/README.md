# changes/ – What's new of tasks not yet landed

One file per task with a version: `changes/<task>.md` (for example `changes/0700.md`), written any time while the
branch is built. The first line is the title, then the lines exactly as they will stand in CHANGELOG.md:

    # Paint faces in groups

    - **2 Structure**: pick faces and paint them one colour; Ctrl+Z takes a face back.

No `#` or `##` heading under the title (CHANGELOG.md uses them for versions). After the version claim,
`python3 tools/stamps.py --land` turns the file into the section `## <version> – <date> – <title> (task <task>)` at the
top of CHANGELOG.md and deletes it (task 0584c). `main` never holds a file here but this one.
