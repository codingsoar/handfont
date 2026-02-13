from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .font_builder import build_ttf
from .generator import GlyphSynthesizer, StyleAnalyzer, style_debug_dict
from .models import (
    BuildRequest,
    UploadItem,
    normalize_submitted_chars,
    target_codepoints,
    validate_minimum_samples,
)

BASE_DIR = Path(__file__).resolve().parent
RUN_DIR = BASE_DIR / "_run"
UPLOAD_DIR = RUN_DIR / "uploads"
FONT_DIR = RUN_DIR / "fonts"

app = FastAPI(title="Handfont MVP")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

analyzer = StyleAnalyzer()
synthesizer = GlyphSynthesizer()


@app.on_event("startup")
def on_startup() -> None:
    RUN_DIR.mkdir(exist_ok=True)
    UPLOAD_DIR.mkdir(exist_ok=True)
    FONT_DIR.mkdir(exist_ok=True)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


def _decode_codepoint_text(text: str) -> Optional[str]:
    value = text.strip().lower().replace("_", "")
    if value.startswith("u+"):
        value = value[2:]
    elif value.startswith("uni"):
        value = value[3:]
    elif value.startswith("u") and len(value) > 1:
        value = value[1:]

    if not value or not all(ch in "0123456789abcdef" for ch in value):
        return None

    try:
        cp = int(value, 16)
    except ValueError:
        return None

    if cp < 0 or cp > 0x10FFFF:
        return None
    return chr(cp)


def _infer_char_from_filename(filename: str) -> Optional[str]:
    stem = Path(filename).stem
    if len(stem) == 1:
        return stem

    by_codepoint = _decode_codepoint_text(stem)
    if by_codepoint is not None:
        return by_codepoint

    return None


@app.post("/api/generate")
async def generate_font(
    language: str = Form(...),
    family_name: str = Form("MyHandfont"),
    charset_level: str = Form("mvp"),
    chars: str = Form(""),
    files: List[UploadFile] = File(...),
):
    language = language.strip().lower()
    charset_level = charset_level.strip().lower()

    if language not in {"en", "ko", "both"}:
        raise HTTPException(status_code=400, detail="language must be one of: en, ko, both")
    if charset_level not in {"mvp", "full"}:
        raise HTTPException(status_code=400, detail="charset_level must be one of: mvp, full")

    submitted_chars = normalize_submitted_chars(chars)
    if not submitted_chars:
        inferred: List[str] = []
        for f in files:
            ch = _infer_char_from_filename(f.filename or "")
            if ch is None:
                raise HTTPException(
                    status_code=400,
                    detail="chars omitted: each filename must be a character or a hex code (u+AC00, uniAC00, AC00)",
                )
            inferred.append(ch)
        submitted_chars = inferred

    if len(submitted_chars) != len(files):
        raise HTTPException(status_code=400, detail="chars length and files count must match")

    check = validate_minimum_samples(language, submitted_chars)
    if check["missing"]:
        return JSONResponse(
            status_code=400,
            content={
                "error": "minimum_samples_not_met",
                "missing": check["missing"],
            },
        )

    job_id = uuid.uuid4().hex[:12]
    job_upload_dir = UPLOAD_DIR / job_id
    if job_upload_dir.exists():
        shutil.rmtree(job_upload_dir)
    job_upload_dir.mkdir(parents=True, exist_ok=True)

    upload_items: List[UploadItem] = []
    for ch, f in zip(submitted_chars, files):
        path = job_upload_dir / f"{ord(ch):04X}.png"
        data = await f.read()
        path.write_bytes(data)
        upload_items.append(UploadItem(char=ch, image_path=path))

    build_req = BuildRequest(language=language, uploads=upload_items)
    style = analyzer.analyze([u.image_path for u in build_req.uploads])
    cps = target_codepoints(build_req.language, charset_level=charset_level)
    glyphs = synthesizer.synthesize(cps, style)

    safe_family = "".join(ch for ch in family_name if ch.isalnum() or ch in {"_", "-"}) or "MyHandfont"
    out_path = FONT_DIR / f"{safe_family}-{job_id}.ttf"
    build_ttf(glyphs, out_path, family_name=safe_family)

    return {
        "job_id": job_id,
        "family_name": safe_family,
        "charset_level": charset_level,
        "style": style_debug_dict(style),
        "glyph_count": len(glyphs),
        "download_url": f"/api/download/{out_path.name}",
    }


@app.get("/api/download/{filename}")
def download_font(filename: str):
    path = FONT_DIR / filename
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="font not found")
    return FileResponse(str(path), filename=filename, media_type="font/ttf")
