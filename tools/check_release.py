# Copyright (C) 2026 FundamentalOS
"""python check_release.py Inter.ttf ours.ttf : what a build must not lose against Inter. Exits with 1 when something is wrong."""
import sys, io, itertools
import numpy as np, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.freetypePen import FreeTypePen
from fontTools.misc.transform import Transform
bad = []; S = .25
class Cut:
    def __init__(self, path, **loc):
        f = instantiateVariableFont(TTFont(path), loc); scale_upem(f, 2048); b = io.BytesIO(); f.save(b); self.gs, self.order, self.ink = f.getGlyphSet(), f.getGlyphOrder(), {}
        self.hb = hb.Font(hb.Face(b.getvalue()))
    def shape(self, t, **features):
        b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(self.hb, b, features); x = 0; out = []
        for i, p in zip(b.glyph_infos, b.glyph_positions): out.append((self.order[i.codepoint], x+p.x_offset, p.y_offset)); x += p.x_advance
        return out, x
    def edge(self, g):
        if g not in self.ink:
            pen = FreeTypePen(self.gs); self.gs[g].draw(pen); a = pen.array(width=1300, height=900, transform=Transform(S, 0, 0, S, 200, 200)) > .5; i = a.any(1)
            self.ink[g] = np.where(i, a.argmax(1)-200, 1e5)/S, np.where(i, 1300-a[:, ::-1].argmax(1)-200, -1e5)/S
        return self.ink[g]
    def gap(self, t):
        o, _ = self.shape(t)
        return (o[1][1]+self.edge(o[1][0])[0]-o[0][1]-self.edge(o[0][0])[1]).min() if len(o) == 2 else 1e4
A, B = TTFont(sys.argv[1]), TTFont(sys.argv[2])
if set(A.getBestCmap()) != set(B.getBestCmap()): bad.append("characters differ")
for t in ("GSUB", "GPOS"):
    f = lambda x: {r.FeatureTag for r in x[t].table.FeatureList.FeatureRecord}-{"rvrn", "rclt"}
    if f(A) != f(B): bad.append(f"{t} features differ")
n = B["name"]; styles = [n.getDebugName(i.subfamilyNameID) for i in B["fvar"].instances]
if len(set(styles)) != len(styles): bad.append("style names repeat")
if not B["STAT"].table.AxisValueArray: bad.append("STAT is empty")
if B["OS/2"].achVendID == "RSMS" or any("rsms.me" in str(r) for r in n.names if r.nameID != 0): bad.append("Inter's vendor data is still there")
if "Inter Project Authors" not in n.getDebugName(0): bad.append("Inter's copyright is missing")
for o, w in ((14, 400), (14, 700), (32, 100), (32, 900)):
    a, b = (Cut(p, opsz=o, wght=w) for p in sys.argv[1:3])
    for c in "d\u0301 f\u0300 Q\u0302 e\u0301\u0304 \u0105\u0301 \u0430\u0301 \u043e\u0301".split():
        s, adv = b.shape(c)
        if len(s) > 1 and s[-1][1] > .8*adv: bad.append(f"{o}/{w} mark beside its letter: {c}")
    for x, y in [*itertools.product("AEKLRTVXYZcfkrvxyz", "acofxyzvw"), *itertools.product("кжхлтгрсуяд", "лдяжхчуаоет"), *itertools.product("κτλχγυ", "χλνατο"), *itertools.product("’‘", "0123456789")]:
        g, h = b.gap(x+y), a.gap(x+y)
        if g < min(.4*h, h) and g < h-20: bad.append(f"{o}/{w} too close: {x+y} {g:.0f}, Inter {h:.0f}")
    for t in ("——", "__"):
        if b.gap(t) > 4: bad.append(f"{o}/{w} does not join: {t}")
    if len({b.gs[f"{d}.tf"].width for d in "zero one two three four five six seven eight nine".split()}) != 1: bad.append(f"{o}/{w} tabular figures differ in width")
    for f in {}, {"zero": True}, {"ss02": True}, {"ss01": True}:
        for t in "{}{}", "1{}:0{}", "{}{}.5", "-{},{}", "{}{}%", "{}/{}", "+{} {}":
            if len({b.shape(t.format(x, y), tnum=True, **f)[1] for x in range(10) for y in range(10)}) != 1: bad.append(f"{o}/{w} figures of tnum differ in width: {t} {f}")
    if any(".tf" in g for g, *_ in b.shape("0123456789", pnum=True, tnum=True)[0]) or any(".tf" in g for g, *_ in b.shape("013469", pnum=True, tnum=True, ss01=True, zero=True)[0]): bad.append("pnum does not reach every figure")
    if not all(".tf" in g for g, *_ in b.shape("0123456789", tnum=True)[0]) or any(".tf" in g for g, *_ in b.shape("0123456789")[0]): bad.append("tnum does not reach every figure, or is there without being asked for")
print(sys.argv[2], *(bad or ["all right"]), sep="\n  "); sys.exit(bool(bad))
