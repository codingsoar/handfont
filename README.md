# Handfont MVP

This app builds a personal handwriting font from a small set of user-written samples.
It supports Korean and English.

## Flow
1. User uploads minimum required sample images.
2. Server analyzes stroke style from samples.
3. Server synthesizes target glyph set.
4. Server exports a `.ttf` and returns a download URL.

## Run
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`.

## Minimum Samples
- English: `aehnorstAHOT`
- Korean: `가나다라마바사아자카타파하한`

## Charset Options
- `mvp`: Hangul 2,350 + ASCII
- `full`: Hangul 11,172 + ASCII

## Notes
- Current generator is a style-parameter estimator + rule-based vector synthesizer.
- `StyleAnalyzer` and `GlyphSynthesizer` are split for easy model replacement.
