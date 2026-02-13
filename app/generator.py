from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import List

import numpy as np
from PIL import Image

from .models import GeneratedGlyph, StyleProfile


class StyleAnalyzer:
    def analyze(self, sample_paths: List[Path]) -> StyleProfile:
        darkness = []
        x_moments = []

        for path in sample_paths:
            img = Image.open(path).convert("L")
            arr = np.asarray(img, dtype=np.float32) / 255.0
            ink = 1.0 - arr
            darkness.append(float(np.mean(ink)))

            h, w = ink.shape
            xs = np.linspace(-1.0, 1.0, w)
            mass = np.sum(ink, axis=0)
            if np.sum(mass) > 0:
                x_moments.append(float(np.dot(xs, mass) / np.sum(mass)))

        avg_darkness = float(np.mean(darkness)) if darkness else 0.25
        avg_x = float(np.mean(x_moments)) if x_moments else 0.0

        stroke_weight = int(30 + avg_darkness * 90)
        slant_degrees = float(np.clip(avg_x * 20.0, -14.0, 14.0))
        roundness = float(np.clip(0.35 + avg_darkness * 0.4, 0.2, 0.85))
        baseline_jitter = float(np.clip(1.5 + avg_darkness * 3.0, 1.0, 5.0))

        return StyleProfile(
            stroke_weight=stroke_weight,
            slant_degrees=slant_degrees,
            roundness=roundness,
            baseline_jitter=baseline_jitter,
        )


class GlyphSynthesizer:
    def synthesize(self, codepoints: List[int], style: StyleProfile) -> List[GeneratedGlyph]:
        glyphs: List[GeneratedGlyph] = []

        slant = np.tan(np.deg2rad(style.slant_degrees))
        weight = style.stroke_weight

        for cp in codepoints:
            width = 600 if cp < 0x80 else 1000
            h = 700 if cp < 0x80 else 900
            base = int(80 + (cp % 13) * 2 + style.baseline_jitter)

            left = int(70 + (cp % 7) * 4)
            right = width - int(70 + (cp % 11) * 3)
            top = h - int(90 + (cp % 5) * 5)

            skew = int((top - base) * slant)
            rect = [
                (left + skew, base),
                (right + skew, base),
                (right, top),
                (left, top),
            ]

            thickness = int(max(8, weight // 8))
            inner = [
                (rect[0][0] + thickness, rect[0][1] + thickness),
                (rect[1][0] - thickness, rect[1][1] + thickness),
                (rect[2][0] - thickness, rect[2][1] - thickness),
                (rect[3][0] + thickness, rect[3][1] - thickness),
            ]

            glyphs.append(
                GeneratedGlyph(
                    codepoint=cp,
                    width=width,
                    contours=[rect, list(reversed(inner))],
                )
            )

        return glyphs


def style_debug_dict(style: StyleProfile) -> dict:
    return asdict(style)
