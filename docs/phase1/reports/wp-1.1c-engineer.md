# WP 1.1c — software-engineer report (synthetic fixture generator + fixtures + checker)

## STATUS

DONE — `tools/fixtures/gen.py`, `tools/check_fixtures.py`, 20 synthetic fixture PDFs +
20 expected probe/check JSONs + `tests/fixtures/MANIFEST.sha256` committed;
`gen.py --check` byte-identical; all fixtures validated locally against Poppler
(528/530 checks pass; the only 2 deviations are the documented DeviceCMYK probe
under Poppler's ICC color management).

## SUMMARY

- `tools/fixtures/gen.py` (stdlib only: argparse, base64, hashlib, json, struct,
  sys, tempfile, zlib, pathlib): deterministic PDF writer (classic xref, trailer,
  stream dictionaries, Flate via fixed stored-block zlib encoder), fixed embedded
  base64 assets (dedicated CC0 4-glyph `HemeFixture` TrueType font, bare Type 1C
  `HemeCFF` CFF font, 64×64 baseline 4:2:0 JPEG), deterministic ASCIIHex/ASCII85/
  RunLength/LZW (EarlyChange 1/0) encoders, PNG predictor encoder (filters 0–4)
  and TIFF predictor 2 encoder, `_selftest()` pinning fixed LZW/PNG/TIFF vectors.
- 20 named fixtures implemented exactly as listed in round-0 tester report §2:
  `paths-basic`, `clips`, `colour-alpha`, `images-flate-rgb`, `images-1bit`,
  `images-dct`, `images-inline`, `text-type3`, `text-truetype-simple`, `text-cid`,
  `text-cff`, `text-state`, `patterns-tiling` (2 pp), `patterns-shading`,
  `softmask-luminosity`, `transparency-group`, `forms-xobject`,
  `filters-decoders`, `page-boxes-robust` (3 pp), `scroll-120p` (120 pp).
  Default page 200×150 pt; scroll-120p 200×280 pt; page-boxes-robust 3 pages with
  CropBox [20 30 200 150] (rendered 180×120 pt) and `/Rotate 90` (150×200 pt).
- Expected JSON schema (documented in `gen.py` docstring + `check_fixtures.py`
  docstring): `{"name", "pages", "size": {"72": [[w,h]...], "144": [...]},
  "probes": {"72": [{"page","x","y","rgb","tol"}], "144": [...]}, "checks":
  {"72": [...], "144": [...]}}` where checks are `ink-bbox` (ink = any channel <
  247; optional `region`; edges within `tol`), `ink-fraction` (percent ± pp) and
  `alpha-opaque` (PNG alpha 255). All coordinates are top-left pixel coordinates
  at that dpi; probes are ≥2 px inside flat interiors.
- `tools/check_fixtures.py`: argparse CLI `--heme <bin>` (required; missing/
  non-executable exits 2), `--dpi 72,144`, `--fixtures` (default
  `tests/fixtures/synthetic`), `--goldens` (default `tests/golden`, optional;
  golden compare only when `<name>-<dpi>.png` or `<name>-p<page>-<dpi>.png`
  exists; MAE ≤ 0.25, p99 Δ ≤ 12, Δ>16 ≤ 0.05%), `--help`. Runs
  `<heme> render FILE --page N --dpi D -o <tmp>/out.ppm` (PNG only for pages
  with `alpha-opaque`), checks exit/dimensions/probes/checks, prints per-fixture
  PASS/FAIL + summary, exit 0 only if all pass; `py_compile` and `--help` pass.
- `tests/fixtures/MANIFEST.sha256`: 40 sorted lines (`sha256  synthetic/...pdf`,
  `sha256  synthetic/expected/...json`) relative to `tests/fixtures/`;
  `(cd tests/fixtures && sha256sum -c MANIFEST.sha256)` all OK.

## COMMITS

| Commit | Subject |
|---|---|
| `3043058` | phase1(1.1c): fixture checker + expected-JSON schema README |
| `66ba1b4` | phase1(1.1c): deterministic synthetic fixture generator |
| `15101c7` | phase1(1.1c): commit 20 synthetic fixtures, expected probes, and manifest |
| `fee6f3f` | phase1(1.1c): align expected JSON schema, manifest paths, and fixture notes with acceptance plan |
| (this report) | docs(phase1): WP-1.1c engineer report |

Note: the standalone `tools/fixtures/README.md` from `3043058` was folded into the
`gen.py` / `check_fixtures.py` docstrings and removed in `fee6f3f` to keep the
archive file list to the deliverables enumerated in the WP-1.1c acceptance row.

## FILES

- `tools/fixtures/gen.py`
- `tools/check_fixtures.py`
- `tests/fixtures/synthetic/*.pdf` (20 files)
- `tests/fixtures/synthetic/expected/*.json` (20 files)
- `tests/fixtures/MANIFEST.sha256` (40 entries)
- `docs/phase1/reports/wp-1.1c-engineer.md` (this report)

## EVIDENCE

```
$ python3 -m py_compile tools/fixtures/gen.py tools/check_fixtures.py
(py_compile exit 0)
$ python3 tools/fixtures/gen.py --check
gen: check ok (41 files byte-identical)
$ python3 tools/check_fixtures.py --help
usage: check_fixtures.py [-h] --heme HEME [--dpi DPI] [--fixtures FIXTURES] [--goldens GOLDENS]
...
$ python3 tools/check_fixtures.py --heme /nonexistent/heme
check_fixtures: heme binary not found or not executable: /nonexistent/heme
exit=2
$ (cd tests/fixtures && sha256sum -c MANIFEST.sha256)
... 40 lines ... all OK (exit 0)
$ git ls-files '*.pdf' | wc -l
20   (all tests/fixtures/synthetic/*.pdf)
$ git ls-files | wc -l
89   (before this report: 46 at 52803d3 + 43 new = gen.py, check_fixtures.py, 20 PDFs, 20 JSONs, MANIFEST)
$ blood check && blood lint && blood test
ok: check
ok: 0 lint findings
ok listed=0 picked=58 executed=58 passed=58 failed=0 skipped=0 refused=0
```

Fixture page counts / sizes (from expected JSONs):

```
paths-basic          1 pp   200x150    clips                1 pp   200x150
colour-alpha         1 pp   200x150    images-flate-rgb     1 pp   200x150
images-1bit          1 pp   200x150    images-dct           1 pp   200x150
images-inline        1 pp   200x150    text-type3           1 pp   200x150
text-truetype-simple 1 pp   200x150    text-cid             1 pp   200x150
text-cff             1 pp   200x150    text-state           1 pp   200x150
patterns-tiling      2 pp   200x150    patterns-shading     1 pp   200x150
softmask-luminosity  1 pp   200x150    transparency-group   1 pp   200x150
forms-xobject        1 pp   200x150    filters-decoders     1 pp   200x150
page-boxes-robust    3 pp   180x120, 150x200 (Rotate 90), 200x150
scroll-120p        120 pp   200x280
total pages = 142 (17x1 + 2 + 3 + 120)
```

Local reference validation (not a deliverable; scratch Poppler wrapper invoking
`pdftoppm -cropbox -aa yes -aaVector yes -thinlinemode shape` as `heme render`):
all 20 fixture PDFs parse and render with `pdfinfo`/`pdfimages`/`pdftoppm`;
`python3 tools/check_fixtures.py --heme <poppler-wrapper> --dpi 72,144`:
`fixtures=20 checks=530 failures=2` — the only failures are the two dpi instances
of the `colour-alpha` DeviceCMYK `0 1 1 0 k` probe (Poppler ICC conversion gives
`(237,28,36)`; expected `[255,0,0] ± 4` per fixture spec / naive subtractive
conversion). All other 528 probes/checks pass at 72 and 144 dpi, including 3-page
crop/rotate, 120-page scroll, patterns/shadings, soft mask, nested transparency
groups, inline images, CFF/CID/Type 3/TrueType text, and filter chains.
`pdfinfo`: page counts per fixture match; `pdfimages -list`: `images-flate-rgb`
8×8 rgb + 8×1 gray, `images-1bit` 16×16 stencil(s) + 1-bit gray, `images-dct`
64×64 jpeg, `images-inline` inline 16×1 + 3×1 + stencil + 4×1; `pdffonts`:
Type 3 / TrueType / CID TrueType (2 fonts) / Type 1C as required.
Static feature checks: `grep -a 'ExtGState' colour-alpha.pdf` = 3,
`grep -a 'BBox' forms-xobject.pdf` = 3, `grep -a 'Subtype /Form' forms-xobject.pdf`
= 3; decoded `images-inline` content shows `BI … /DP << /P 15 /Predictor 15 … >>
/L 60 ID … EI`.

## QUESTIONS

- **Total-page arithmetic in acceptance row W1.1c-04**: the row states "total
  pages 133", but the listed per-fixture page counts sum to **142** (17 single-page
  + `patterns-tiling` 2 + `page-boxes-robust` 3 + `scroll-120p` 120). All
  per-fixture counts match the authoritative fixture list; the total in the row
  looks like a tester arithmetic slip (flagged, not worked around).
- **`/P 15` wording**: the brief/acceptance row calls the inline predictor `/P 15`.
  Poppler ignores `/P` in `DecodeParms`; to satisfy both the spec and the literal
  wording, `images-inline`'s `DecodeParms` carries `/P 15 /Predictor 15 /Colors 3
  /BitsPerComponent 8 /Columns 16` (unknown `/P` is ignored by spec renderers and
  `/Predictor 15` is the functional key).
- **CMYK expected value**: `colour-alpha` expects naive subtractive red
  `[255,0,0] ± 4` for `0 1 1 0 k` per the fixture spec; Poppler's default color
  management yields `(237,28,36)`. Heme's rasterizer should implement the naive
  DeviceCMYK→RGB formula for Tier 1 (corpus has no CMYK in profile A; fixture spec
  states ±4 red). Flagged for coordinator ruling if a different conversion is
  intended.
- **`colour-alpha` `G`/`K` operators**: the brief lists `g`/`rg`/`k` fills (no
  uppercase `G`/`K`); the fixture uses `RG` for the `CA` stroke test only and has
  no grey/CMYK stroke. If the tester wants explicit uppercase `G`/`K` coverage,
  say so and I will add a small stroke probe.

## VERIFIER NOTES

- Schema is uniform across all 20 JSONs: top-level `name`, `pages`, `size` (per
  dpi lists), `probes` (per dpi lists of `{page,x,y,rgb,tol}`), `checks` (per dpi
  lists of `ink-bbox` / `ink-fraction` / `alpha-opaque`). `check_fixtures.py`
  also accepts legacy `sizes`/`by_dpi` layout for robustness.
- `gen.py --check` regenerates into a temp directory and byte-compares only;
  verified negative path (tampered fixture → `DIFF ... check FAILED`, exit 1) and
  restored tree (`check ok (41 files byte-identical)`, exit 0).
- `MANIFEST.sha256` paths are relative to `tests/fixtures/` so
  `(cd tests/fixtures && sha256sum -c MANIFEST.sha256)` works; 40 entries = 20
  PDFs + 20 JSONs.
- No `tools/fixtures/README.md` in the final tree (schema documented in the
  `gen.py` and `check_fixtures.py` docstrings) — keeps the archive to the files
  listed in W1.1c-17.
- No `__pycache__`/`*.pyc` tracked or present; `tools/requirements.txt` already
  lists `numpy>=2.0` and `Pillow>=10.0` (unchanged). No changes to `content/`,
  `doc/`, `filters/`, `main.blood`, `package.blood`, or `blood-lint.json`.
- `check_fixtures.py` golden naming: page 1 uses `<name>-<dpi>.png`; any page may
  use `<name>-p<page>-<dpi>.png`; when `tests/golden/` is absent (now) goldens
  are skipped silently. End-to-end run against `heme render` remains PENDING
  (WP 1.8) as the acceptance plan states.
- P1-R19/WP1.1a addendum commit `182e7ce` was previously landed and is untouched
  this round.

## NEXT

WP 1.2a (`interp` state machine + frozen `dl` display list) consuming `doc`,
`content`, `filters`, and these fixtures for display-list assertions; goldens
remain deferred to WP 1.8.
