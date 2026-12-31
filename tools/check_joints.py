# Copyright (C) 2026 FundamentalOS
"""python check_joints.py font [degrees] : nicks. Joints of the outline that should be smooth but bend between the masters, at
weights, sizes, roundnesses and widths in between. What is a corner at ROND 0 too, or lies inside other ink, does not count."""
import collections, itertools, math, sys
import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

def contours(gs, n):
    pen = DecomposingRecordingPen(gs); gs[n].draw(pen); out = []; cur = start = None
    for op, a in pen.value:
        if op == "moveTo": out.append([]); cur = start = a[0]
        elif op == "lineTo": out[-1].append((cur, a[0])); cur = a[0]
        elif op == "curveTo": out[-1].append((cur, *a)); cur = a[-1]
        elif op == "qCurveTo":
            for i, c in enumerate(a[:-1]):
                e = a[-1] if i == len(a)-2 else ((c[0]+a[i+1][0])/2, (c[1]+a[i+1][1])/2); out[-1].append((cur, c, e)); cur = e
        elif op == "closePath": out[-1].append((cur, start)); cur = start
    return out
def bends(c, small):
    """{joint: (angle, place)}; what is shorter than [small] is passed over, joints keep the number of the segment after them"""
    k = [i for i, s in enumerate(c) if max(math.dist(s[0], q) for q in s) > small]; r = {}
    for a, b in zip([k[-1]]+k[:-1], k) if len(k) > 1 else ():
        s, t = c[a], c[b]; p = next((q for q in s[-2::-1] if math.dist(q, s[-1]) > small/4), s[0]); q = next((q for q in t[1:] if math.dist(q, t[0]) > small/4), t[-1])
        u, v = (s[-1][0]-p[0], s[-1][1]-p[1]), (q[0]-t[0][0], q[1]-t[0][1]); r[a, b] = math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0], u[0]*v[0]+u[1]*v[1])), t[0]
    return r
def inside(cs, p, e):
    """whether there is ink all around p"""
    for k in range(8):
        x, y = p[0]+e*math.cos(k*math.pi/4+.2), p[1]+e*math.sin(k*math.pi/4+.2); w = 0
        for c in cs:
            for s in c:
                pts = s if len(s) == 2 else [tuple((1-t)**2*s[0][i]+2*t*(1-t)*s[1][i]+t*t*s[2][i] for i in (0, 1)) if len(s) == 3 else tuple((1-t)**3*s[0][i]+3*t*(1-t)**2*s[1][i]+3*t*t*(1-t)*s[2][i]+t**3*s[3][i] for i in (0, 1)) for t in (0, .25, .5, .75, 1)]
                for a, b in zip(pts, pts[1:]):
                    if (a[1] <= y) != (b[1] <= y): w += (1 if b[1] > a[1] else -1)*((b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0] > x)
        if not w: return False
    return True

def scan(path, limit=4., rounds=(50, 100), only=None):
    f = TTFont(path); u = f["head"].unitsPerEm; ax = {a.axisTag: a for a in f["fvar"].axes}; found = collections.defaultdict(list); order = f.getGlyphOrder()
    wide = lambda t, v: [x for x in v if ax[t].minValue <= x <= ax[t].maxValue] if t in ax else [None]
    weights = wide("wght", (100, 200, 300, 400, 500, 600, 700, 800, 900)); sizes = wide("opsz", (14, 20, 32)); widths = wide("wdth", (33, 50, 75, 93, 100, 107, 125, 150))
    for w, o, h in itertools.product(weights, sizes, widths):
        at = lambda r: f.getGlyphSet(location={k: v for k, v in dict(wght=w, opsz=o, wdth=h, ROND=r).items() if v is not None and k in ax})
        names = [n for n in order if (h in (None, 100) or ".wdth" in n or "Numerals" in path) and (h != 100 or ".wdth" not in n) and (not only or n in only)]
        flat, sets = at(0), {r: at(r) for r in rounds}
        for n in names:
            if f["glyf"][n].isComposite() if "glyf" in f else False: continue
            base = [bends(c, u/4000) for c in contours(flat, n)]; sharp = [[p for a, p in b.values() if abs(a) > 9] for b in base]
            for r, gs in sets.items():
                cs = contours(gs, n)
                for c, corner in zip(cs, sharp):
                    for a, p in bends(c, u/1000).values():
                        if limit < abs(a) < 60 and not inside(cs, p, u/250):
                            near = min((math.dist(p, q) for q in corner), default=1e9)
                            if near > u*.006: found[n].append((round(abs(a), 1), w, o, h, r, round(p[0]/u*2048), round(p[1]/u*2048), round(near/u*2048)))
    return found
if __name__ == "__main__":
    r = scan(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 4.); print(sys.argv[1], len(r), "glyphs")
    for n, v in sorted(r.items(), key=lambda t: -max(t[1])[0])[:60]: print(f"  {n}: {len(v)} places, worst", *max(v))
