# Heme synthetic fixtures (WP 1.1c)

Dev-only tooling + committed fixtures used by the headless renderer tests (WP 1.2+)
and the Phase 1 gate. Nothing here is shipped with Heme.

## Files

- `tools/fixtures/gen.py` — deterministic generator (stdlib Python only). Writes:
  - `tests/fixtures/synthetic/<name>.pdf` — the 20 fixture PDFs
  - `tests/fixtures/synthetic/expected/<name>.json` — probes/checks per fixture
  - `tests/fixtures/MANIFEST.sha256` — sorted `sha256  relative/path` for every
    fixture PDF and expected JSON (path relative to the repo root)
- `tools/check_fixtures.py` — Pillow + numpy checker (see `tools/requirements.txt`).
- `tests/fixtures/synthetic/*.pdf`, `tests/fixtures/synthetic/expected/*.json`,
  `tests/fixtures/MANIFEST.sha256` — committed outputs.

## Generator CLI

```
python3 tools/fixtures/gen.py            # write the tree (idempotent)
python3 tools/fixtures/gen.py --check    # regenerate in a temp dir, byte-compare; exit 0/1
python3 tools/fixtures/gen.py --force    # accepted for compatibility (default already replaces)
```

Determinism: no dates/timestamps (`CreationDate`/`ModDate` omitted), fixed object
order, fixed xref offsets, fixed embedded blobs (base64) and a stored-block zlib
encoder (no dependence on the zlib version's compressor choices). Every Flate
stream is a valid zlib stream of uncompressed deflate blocks.

Embedded assets (fixed bytes in `gen.py`, CC0/dedicated, no external files/network):

- `HemeFixture` — minimal 4-glyph TrueType font (`.notdef` empty, glyphs `A`/`B`/`C`
  rectangle outlines, advances 600/500/400, cmap 0x41–0x43, post format 2 names,
  tables `OS/2 cmap glyf head hhea hmtx loca maxp name post`).
- `HemeCFF` — bare Type 1C CFF font (`.notdef`/`A`/`B`/`C`, Type 2 charstrings using
  `hstem`, `rmoveto`, `rlineto`, `rrcurveto`, `vhcurveto`, `hhcurveto`, `endchar`,
  charset names A/B/C, encoding codes 65/66/67).
- 64×64 baseline 4:2:0 JPEG — quadrants (220,40,40)/(40,200,40)/(40,40,220)/
  (230,210,50) plus a black diagonal mark in the bottom-right corner.

## Fixture list (20 groups)

| Fixture | Pages | Page size (pt) | Purpose |
|---|---|---|---|
| `paths-basic` | 1 | 200×150 | `re`/`S`/`c`/`v`/`y`/`B`/`B*`/`b`/`b*`/`s`/`f*` fills, strokes, even-odd donut, ink-bbox |
| `clips` | 1 | 200×150 | `re W n`, nested `q/Q` clips, `W*` hole clip, clip under `cm`, clip on image/text, paint-free `n` |
| `colour-alpha` | 1 | 200×150 | `g`/`rg`/`k`, `cs`/`scn` DeviceRGB, `ca`/`CA` 0.5 overlap, ExtGState restore |
| `images-flate-rgb` | 1 | 200×150 | 8×8 Flate RGB quadrants scaled 4×, 8-bit Gray Flate ramp |
| `images-1bit` | 1 | 200×150 | 16×16 1-bit ImageMask stencil red/blue, 13×4 1-bit Flate gray `/Decode [1 0]` |
| `images-dct` | 1 | 200×150 | 64×64 baseline 4:2:0 JPEG DCTDecode, 1:1 |
| `images-inline` | 1 | 200×150 | inline BI/ID/EI: Flate RGB strip + Predictor 15, raw 3×1 strip, 1-bit stencil, payload with literal `EI` bytes + `/L` |
| `text-type3` | 1 | 200×150 | Type 3 `FontMatrix` 0.01, CharProcs with `d0` fill and `d1` fill+stroke, Differences, Widths |
| `text-truetype-simple` | 1 | 200×150 | embedded TTF `/FontFile2`, WinAnsi + Differences remap, Widths |
| `text-cid` | 1 | 200×150 | Type 0 Identity-H, CIDFontType2, 2-byte codes, `/W` runs + `/DW`, Identity and stream CIDToGIDMap |
| `text-cff` | 1 | 200×150 | bare Type 1C CFF `/FontFile3 /Type1C`, Type 2 charstrings, hstem hints, Differences |
| `text-state` | 1 | 200×150 | TL, T*, `'`, `"`, Td, TD, Tm rotate 90°/scale 2, TJ kerning, Tc, Tw, Tz 50%, Ts, Tr 3 |
| `patterns-tiling` | 2 | 200×150 | PaintType 1 cell (rect + diagonal, XStep≠BBox, scale 2); PaintType 2 uncoloured red/blue under 90° matrix |
| `patterns-shading` | 1 | 200×150 | axial type 2 red→blue with Extend, exponential N=2, function-based type 1 (FunctionType 4), shading pattern under matrix |
| `softmask-luminosity` | 1 | 200×150 | ExtGState SMask `/S /Luminosity` grayscale ramp form over red source, `/SMask /None` reset |
| `transparency-group` | 1 | 200×150 | isolated Form group 50% red then 50% blue overlap; nested group at alpha 0.5 |
| `forms-xobject` | 1 | 200×150 | Form BBox clipping, Matrix translation, nested form with own resources, `Do` under `cm`, parent colour preserved |
| `filters-decoders` | 1 | 200×150 | content streams behind ASCIIHex/ASCII85/RunLength/LZW (EarlyChange 1, 0); Flate images with PNG Predictor 15 (all 5 filters), TIFF Predictor 2, 1-bit Flate |
| `page-boxes-robust` | 3 | 180×120, 150×200 (Rotate 90), 200×150 | MediaBox/CropBox, Rotate 90, marked content `BDC/EMC`, ProcSet, OPM, comments, unknown operators |
| `scroll-120p` | 120 | 200×280 | 120 pages sharing one content object (50 rects + Type 3 text) |

Default page is 200×150 pt → 200×150 px at 72 dpi, 400×300 px at 144 dpi
(`page-boxes-robust` pages differ as listed).

## Expected JSON schema

```json
{
  "name": "paths-basic",
  "pages": 1,
  "sizes": {"72": [[200, 150]], "144": [[400, 300]]},
  "by_dpi": {
    "72": {
      "probes": [
        {"page": 1, "x": 24, "y": 124, "rgb": [0, 0, 0], "tol": 0}
      ],
      "checks": [
        {"type": "ink-bbox", "page": 1, "bbox": [10, 10, 195, 140], "tol": 2},
        {"type": "ink-fraction", "page": 1, "percent": 12.5, "tol": 1.0},
        {"type": "alpha-opaque", "page": 1}
      ]
    },
    "144": {"probes": [], "checks": []}
  }
}
```

- `pages`: page count; `sizes[dpi]` lists `[width, height]` in pixels for each
  1-based page in order (computed from MediaBox/CropBox and `/Rotate`).
- `by_dpi["72"]` / `by_dpi["144"]`: explicit per-dpi probe and check lists.
- **Probes**: `x`,`y` are top-left pixel coordinates of the rendered page at that
  dpi; `rgb` is the expected 8-bit RGB; pass when every channel is within `tol`
  (default 0). Coordinates stay ≥ 2 px inside flat interiors.
- **Checks**:
  - `ink-bbox`: ink = pixel with any channel < 247 (not within 8 of white). With
    optional `region: [x0,y0,x1,y1]` the ink bbox is computed inside that clip;
    `bbox = [min_x, min_y, max_x_excl, max_y_excl]`; each edge must be within
    `tol` pixels (default 4 at 72 dpi / 8 at 144 dpi; JSON states it explicitly).
  - `ink-fraction`: ink percentage of the page (or `region`) within
    `percent ± tol` percentage points (default 1.0 pp).
  - `alpha-opaque`: render the page as PNG and require alpha == 255 everywhere
    (size must match `sizes[dpi]`).
- Probe/check `page` is 1-based. `check_fixtures.py` runs every page × dpi even
  when no probe targets a page (dimensions are always checked).

## Checker CLI

```
python3 tools/check_fixtures.py --heme <bin> [--dpi 72,144] \
    [--fixtures tests/fixtures/synthetic] [--goldens tests/golden]
```

`--heme` must exist and be executable (missing binary → clean exit 2). For every
fixture page × dpi it runs:

```
<heme> render FILE --page N --dpi D -o <tmp>/out.ppm
```

and, when the page has an `alpha-opaque` check, also `-o <tmp>/out.png`. It
checks exit status, dimensions, probes, checks, and prints one `PASS`/`FAIL` line
per fixture plus a summary; exit 0 only if all pass.

Goldens are optional (P1-R21): if `--goldens` directory exists and contains
`<name>-<dpi>.png` (page 1) or `<name>-p<page>-<dpi>.png`, the rendered PPM page
is compared with the golden PNG using the frozen thresholds: MAE ≤ 0.25,
p99 channel-max Δ ≤ 12, pixels Δ > 16 ≤ 0.05%. `tests/golden/` is created only
after `heme render` exists (WP 1.8).

## Notes

- `colour-alpha` DeviceCMYK `0 1 1 0 k` expects naive subtractive red
  `[255, 0, 0] ± 4` per the fixture spec; Poppler's default ICC color management
  renders it as `(237, 28, 36)` — local Poppler validation ignores that one probe.
- `images-inline` uses `/L <payload length>` (known-length inline scan, P1-R18)
  on the Flate strip and on the payload containing literal `EI` bytes; the raw
  3×1 strip and 1-bit stencil use the heuristic scanner.
- `filters-decoders` generator self-check pins LZW/PNG/TIFF encoder vectors
  (`gen.py` `_selftest`) and Poppler validates the decoded streams end-to-end.
- Do not edit committed fixtures by hand: change `gen.py`, run it, run
  `gen.py --check`, and re-validate with a renderer.
