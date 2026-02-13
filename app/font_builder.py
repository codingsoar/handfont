from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from .models import GeneratedGlyph


def _glyph_name_for_cp(cp: int) -> str:
    if cp == 0:
        return ".notdef"
    return f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:06X}"


def _build_ttglyph(contours: List[List[tuple[int, int]]]):
    pen = TTGlyphPen(None)
    for contour in contours:
        if not contour:
            continue
        pen.moveTo(contour[0])
        for pt in contour[1:]:
            pen.lineTo(pt)
        pen.closePath()
    return pen.glyph()


def build_ttf(glyphs: List[GeneratedGlyph], out_path: Path, family_name: str) -> Path:
    units_per_em = 1000
    fb = FontBuilder(units_per_em, isTTF=True)

    glyph_order = [".notdef"] + [_glyph_name_for_cp(g.codepoint) for g in glyphs]
    fb.setupGlyphOrder(glyph_order)

    cmap: Dict[int, str] = {g.codepoint: _glyph_name_for_cp(g.codepoint) for g in glyphs}
    fb.setupCharacterMap(cmap)

    glyf = {".notdef": _build_ttglyph([])}
    metrics = {".notdef": (500, 0)}

    for g in glyphs:
        name = _glyph_name_for_cp(g.codepoint)
        glyf[name] = _build_ttglyph(g.contours)
        metrics[name] = (g.width, 0)

    fb.setupGlyf(glyf)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=850, descent=-150)
    fb.setupOS2(
        sTypoAscender=850,
        sTypoDescender=-150,
        usWinAscent=850,
        usWinDescent=150,
    )
    fb.setupNameTable(
        {
            "familyName": family_name,
            "styleName": "Regular",
            "fullName": f"{family_name} Regular",
            "psName": f"{family_name}-Regular",
        }
    )
    fb.setupPost()
    fb.setupMaxp()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fb.save(str(out_path))
    return out_path
