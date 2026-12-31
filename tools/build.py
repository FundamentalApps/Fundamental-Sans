# Copyright (C) 2026 FundamentalOS
"""Fundamental Sans from its masters.

    python tools/build.py sources/roman build/FundamentalSans.ttf"""
import os, subprocess, sys
from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import setMacOverlapFlags

CURVES = .0003  # how far curves may be off, in em

def main():
    masters, out = sys.argv[1:3]
    subprocess.run([os.path.join(os.path.dirname(sys.executable), "fontmake"), "-m", os.path.join(masters, "FundamentalSans.designspace"), "-o", "variable", "--output-path", out, "--keep-overlaps", "--flatten-components", "--conversion-error", str(CURVES), "--filter", "...", "--filter", "DecomposeTransformedComponentsFilter(pre=True)", "--fea-include-dir", masters, "--verbose", "WARNING"], check=True)
    finish(out)

def finish(path):
    """names of the styles, for menus, and the mark that contours overlap: without it edges that lie on each other are drawn too dark"""
    f = TTFont(path); italic = bool(f["head"].macStyle & 2); W = "Thin ExtraLight Light Regular Medium SemiBold Bold ExtraBold Black".split()
    weights = [dict(value=100*(i+1), name=n, **(dict(flags=2, linkedValue=700) if n == "Regular" else {})) for i, n in enumerate(W)]
    buildStatTable(f, [dict(tag="opsz", name="Optical Size", values=[dict(value=14, name="Text", flags=2), dict(value=32, name="Display")]), dict(tag="wght", name="Weight", values=weights),
        *[a for a in (dict(tag="ROND", name="Roundness", values=[dict(value=0, name="Sharp", flags=2), dict(value=100, name="Round")]), dict(tag="wdth", name="Width", values=[dict(value=50, name="UltraCondensed"), dict(value=100, name="Normal", flags=2), dict(value=150, name="ExtraExpanded")])) if a["tag"] in [x.axisTag for x in f["fvar"].axes]],
        dict(tag="ital", name="Italic", values=[dict(value=1, name="Italic")] if italic else [dict(value=0, name="Roman", flags=2, linkedValue=1)])], elidedFallbackName=2)
    f["name"].setName("FundamentalSans"+("Italic" if italic else ""), 25, 3, 1, 0x409); setMacOverlapFlags(f["glyf"])
    for i in f["fvar"].instances:
        style = f["name"].getDebugName(i.subfamilyNameID).replace(" ", ""); own = f["name"].getDebugName(6); full = own.split("-")[0]+"-"+style
        i.postscriptNameID = 6 if full == own else f["name"].addMultilingualName(dict(en=full), mac=False)
    f.save(path)

if __name__ == "__main__": main()
