from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List


EN_MIN_CHARS: List[str] = list("aehnorstAHOT")
KO_MIN_CHARS: List[str] = list(
    "\uac00\ub098\ub2e4\ub77c\ub9c8\ubc14\uc0ac\uc544\uc790\uce74\ud0c0\ud30c\ud558\ud55c"
)

HANGUL_START = 0xAC00
HANGUL_COUNT_MVP = 2350
HANGUL_COUNT_FULL = 11172


@dataclass
class StyleProfile:
    stroke_weight: int
    slant_degrees: float
    roundness: float
    baseline_jitter: float


@dataclass
class UploadItem:
    char: str
    image_path: Path


@dataclass
class BuildRequest:
    language: str
    uploads: List[UploadItem]


@dataclass
class GeneratedGlyph:
    codepoint: int
    width: int
    contours: List[List[tuple[int, int]]]


def target_codepoints(language: str, charset_level: str = "mvp") -> List[int]:
    cps: List[int] = []
    if language in {"en", "both"}:
        cps.extend(range(0x20, 0x7F))
    if language in {"ko", "both"}:
        hangul_count = HANGUL_COUNT_FULL if charset_level == "full" else HANGUL_COUNT_MVP
        cps.extend(range(HANGUL_START, HANGUL_START + hangul_count))
    return cps


def required_min_chars(language: str) -> List[str]:
    out: List[str] = []
    if language in {"en", "both"}:
        out.extend(EN_MIN_CHARS)
    if language in {"ko", "both"}:
        out.extend(KO_MIN_CHARS)
    return out


def validate_minimum_samples(language: str, submitted_chars: List[str]) -> Dict[str, List[str]]:
    required = set(required_min_chars(language))
    submitted = set(submitted_chars)
    missing = sorted(required - submitted)
    return {"missing": missing}


def normalize_submitted_chars(chars: str) -> List[str]:
    return [ch for ch in chars if not ch.isspace()]
