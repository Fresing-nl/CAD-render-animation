"""PYTHONPATH=.:tasks/1018/x python tasks/1036/g/walks.py"""
from collections import Counter

from measure import R, STYLES, T, G, walk


def street(i, varied):
    if i < 4:
        return R.street([(0, 0), (3000, 0)], 1018, "semi" if i == 1 else "row", STYLES[i],
                        sides=(1,), varied=varied).buildings[:200]
    bs = walk(i, False)
    if varied:
        bs = [G.varied(b) for b in bs]
    T.plan(bs, runs=[bs])
    return bs


if __name__ == "__main__":
    for i, name in enumerate([*STYLES, "mixed"]):
        for varied in (False, True):
            houses = street(i, varied)
            for n in (40, 200):
                bs = houses[:n]
                issues = T.plan(bs, runs=[bs], audit=True)
                counts = Counter(r.family.split()[0] for r in issues if not r.intentional)
                print(name, varied, n, sum(r.intentional for r in issues), dict(counts), flush=True)
                if varied and n == 200:
                    print("Reasons", dict(Counter(r.reason for r in issues if not r.intentional)))
                    for r in issues:
                        if not r.intentional:
                            a, b = r.other, r.here
                            print(r.family, a[3:5], b[3:5], round(r.metres, 2), r.reason)
