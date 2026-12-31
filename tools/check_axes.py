# Copyright (C) 2026 FundamentalOS
"""python check_axes.py ours.ttf before.ttf : what Roundness and Width may not break. before.ttf is the same font with ROND=0 and wdth=100 fixed
(fonttools varLib.instancer).
Exits with 1 when something is wrong."""
import io, multiprocessing, os, shutil, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np, uharfbuzz as hb
from fontTools import subset
from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.freetypePen import FreeTypePen
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.varLib.instancer import instantiateVariableFont
from scipy.ndimage import distance_transform_edt, label
S, PAD = .125, 20; PIECES = 4  # of the glyphs, for one core each
def cut(path, **loc):
    f = TTFont(path); have = {a.axisTag for a in f["fvar"].axes}; f = instantiateVariableFont(f, {k: v for k, v in loc.items() if k in have}); scale_upem(f, 2048); b = io.BytesIO(); f.save(b); return f, hb.Font(hb.Face(b.getvalue()))
def keep(job):
    """cut once, for all cores"""
    path, loc, out = job; cut(path, **loc)[0].save(out); return out
def ready(path): return TTFont(path), hb.Font(hb.Face(hb.Blob.from_file_path(path)))
def width(h, t, **features):
    b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(h, b, features); return sum(p.x_advance for p in b.glyph_positions), [h.glyph_to_string(i.codepoint) for i in b.glyph_infos]
def ink(gs, n, top=2600, box=None):
    x0, x1 = box or (0, gs[n].width); pen = FreeTypePen(gs); gs[n].draw(pen); return pen.array(width=int((x1-x0)*S)+2*PAD+160, height=int((top+900)*S), transform=Transform(S, 0, 0, S, PAD+60-x0*S, 900*S)) > .5
def far(a, b):
    """how far ink of a is from b, in units"""
    if a.any() and b.any() and not (a & ~b).any(): return -1/S
    return (distance_transform_edt(~b)[a].max()-1)/S if a.any() and b.any() else 0 if a.any() == b.any() else 9999
def parts(a):
    """pieces and holes, without specks"""
    return tuple(int((np.bincount(label(m, k)[0].ravel())[1:] > 15).sum()) for m, k in ((a, np.ones((3, 3))), (~a, None)))
WORDS = "Hamburgefonstiv AVATAR Typography 0123456789 10:41 kxyz rvwf То Ελλάδα (fi) £ę".split()
MOVES = dict(eogonek=150)  # its tail hangs on the end of the e, which moves in when it gets round
def rounded(job):
    (A, ha), (B, hb0), (C, _), (D, _) = map(ready, job[0]); o, w, piece = job[1:]; bad = []
    ga, gb, gc, gd = (f.getGlyphSet() for f in (A, B, C, D))
    for t in WORDS if piece == 0 else ():
        if abs(width(ha, t, pnum=True)[0]-width(hb0, t, pnum=True)[0]) > len(t): bad.append(f"{o}/{w} {t} is not as wide as before")
    for n in A.getGlyphOrder()[piece::PIECES]:
        if n not in gb: continue
        was = n+".pnum" if n+".pnum" in ga and n+".pnum" not in gb else n  # builds from before the proportional figures were the default ones
        q = BoundsPen(ga); ga[was].draw(q); wide = (q.bounds or (0, 0, 0, 0))[::2]; a, b = ink(ga, was, box=wide), ink(gb, n, box=wide)
        if abs(ga[was].width-gb[n].width) > 1 or max(far(a, b), far(b, a)) > 12: bad.append(f"{o}/{w} {n} changed at ROND 0")
        c = ink(gc, n, box=wide)
        for r, x in ((100, c), (50, ink(gd, n, box=wide))):
            if parts(x) != parts(b): bad.append(f"{o}/{w} {n} ROND {r}: pieces and holes {parts(b)} -> {parts(x)}")
        sh = min(range(-20, 21), key=lambda s: (np.roll(c, s, 1) & ~b).sum()); f = far(np.roll(c, sh, 1), b)
        if f > MOVES.get(n, 80): bad.append(f"{o}/{w} {n} ROND 100 grows by {f:.0f}")
    return bad
ALT = dict(zero=True, cv01=True, cv02=True, cv03=True, cv04=True, cv09=True)
def features(job):
    """whatever a feature does to figures at the normal width it does to the narrow and wide ones, which come last"""
    new, o, w, r, at = job; bad = []; h0 = cut(new, opsz=o, wght=w, ROND=r, wdth=100)[1]; h1 = cut(new, opsz=o, wght=w, ROND=r, wdth=at)[1]
    for t, f in [("0123456789:", dict.fromkeys(x.split("+"), True)) for x in "zero ss01 ss02 ss03 ss04 ss05 ss06 ss07 cv01 cv02 cv03 cv04 cv09 tnum pnum numr dnom sups subs sinf tnum+zero+ss01 tnum+pnum+ss01 tnum+ss07 tnum+sups zero+frac".split()]+[("1/2 13/469 10:41", dict(frac=True)), ("1st 2a 3o", dict(ordn=True)), ("(10:41) 12-34", {}), ("(10:41) 12-34", dict(case=True))]:
        a, b = width(h0, t, **f)[1], width(h1, t, **f)[1]; low = lambda n: sorted(n.replace(".wdth", "").split("."))  # .tf.ss01 is .ss01.tf
        if [low(n) for n in a] != [low(n) for n in b]: bad.append(f"{o}/{w} ROND {r} {t} {' '.join(f)}: {a} -> {b} at wdth {at}")
        plain = [n for n in b if n.split(".")[0] in "zero one two three four five six seven eight nine".split() and ".wdth" not in n and not any(x in n for x in ("numr", "dnom", "sups", "subs", "circled", "squared"))]
        if plain: bad.append(f"{t} {' '.join(f)}: not swapped at wdth {at}: {plain}")
    return bad
def widths(job):
    new, o, w, r, more = job; bad = []; one = lambda h, t, **f: width(h, t, **{**more, **f}); high = lambda x: np.ptp(np.flatnonzero(x.any(1)))/S
    base, h0 = cut(new, opsz=o, wght=w, ROND=r, wdth=100); W = {d: one(h0, d)[0] for d in "0123456789:"}; low = {d: ink(base.getGlyphSet(), one(h0, d)[1][0]) for d in W}
    for h in (99, 85, 66, 50, 33, 101, 115, 132, 150):
        if h in (99, 101): last = dict(W)
        f, hh = cut(new, opsz=o, wght=w, ROND=r, wdth=h); gs = f.getGlyphSet(); at = f"{o}/{w} ROND {r} wdth {h}"+(" alternate" if more else "")
        tab = {one(hh, d, tnum=True)[0] for d in "0123456789"}
        if max(tab)-min(tab) > 1: bad.append(at+f" tabular figures are not of one width: {sorted(tab)}")
        for d in W:
            a, (g,) = one(hh, d); x = ink(gs, g)
            if d != ":" and ".wdth" not in g: bad.append(f"{at} {d} is not the one that moves"); continue
            if (a-last[d])*(h-100) < -abs(h-100): bad.append(f"{at} {d} gets {'narrower' if h > 100 else 'wider'}")
            last[d] = a
            if parts(x) != parts(low[d]): bad.append(f"{at} {d}: pieces and holes {parts(low[d])} -> {parts(x)}")
            if abs(high(x)-high(low[d])) > 24: bad.append(f"{at} {d} is {high(x):.0f} high, not {high(low[d]):.0f}")
            if h in (99, 101):
                x = ink(gs, g, box=(0, W[d]))
                if max(far(x, low[d]), far(low[d], x)) > 34: bad.append(f"{at} {d} jumps")
    return bad
def figures_only(path, out):
    """what the checks of the figures need, so that not the whole font is cut at every width"""
    o = subset.Options(layout_features=["*"], glyph_names=True, notdef_outline=True, name_IDs=["*"]); f = subset.load_font(path, o); s = subset.Subsetter(o); s.populate(text="0123456789:/x "); s.subset(f); f.save(out)
if __name__ == "__main__":
    new, old = sys.argv[1:3]; wide = "wdth" in {a.axisTag for a in TTFont(new)["fvar"].axes}
    folder = tempfile.mkdtemp(); few = os.path.join(folder, "figures.ttf"); places = ((14, 400), (32, 900), (14, 100), (23, 650))
    if wide: figures_only(new, few)
    with ProcessPoolExecutor(os.cpu_count(), multiprocessing.get_context("spawn")) as pool:
        cuts = [(p, dict(opsz=o, wght=w, **more), os.path.join(folder, f"{o}-{w}-{i}.ttf")) for o, w in places for i, (p, more) in enumerate(((old, {}), (new, dict(ROND=0, wdth=100)), (new, dict(ROND=100, wdth=100)), (new, dict(ROND=50, wdth=100))))]
        cuts = list(pool.map(keep, cuts)); one = pool.map(rounded, [(cuts[4*j:4*j+4], o, w, i) for j, (o, w) in enumerate(places) for i in range(PIECES)])
        two = pool.map(widths, [(few, o, w, r, more) for more in ({}, ALT) for o, w in ((14, 400), (32, 100), (32, 500), (32, 900), (23, 650)) for r in (0, 60, 100)] if wide else [])
        three = pool.map(features, [(few, o, w, r, at) for o, w, r in ((14, 400, 0), (32, 700, 100)) for at in (33, 150)] if wide else [])
        bad = [b for r in (*one, *two, *three) for b in r]
    shutil.rmtree(folder); print(new, *(bad or ["all right"]), f"({len(bad)} problems)", sep="\n  "); sys.exit(bool(bad))
