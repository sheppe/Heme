# Phase 1 — Round 3 — software-engineer: WP 1.1c (synthetic fixture generator + fixtures + checker)

Resume of your Phase 1 engineer session. WP 1.1a is signed off; WP 1.1b is being verified in parallel on its archive pin — **do not touch `content/`, `doc/`, `filters/` this round** (if you find a real bug, note it in the report; don't fix unless it blocks `gen.py --check`). Your WP: **1.1c only**.

## Read first

1. `docs/phase1/PLAN.md` — WP table row 3, rulings **P1-R9, P1-R21** (fixture list = **20** named groups; goldens out of scope; `check_fixtures.py` supports but does not require `tests/golden/`), P1-R8/P1-R11/P1-R12.
2. `docs/plan/reports/round0-application-tester.md` **§2** — the fixture table (every fixture's required content and what it catches). This table is the spec.
3. `PLAN.md` §6.2 (fixtures paragraph) + `docs/phase0/TOLERANCES.md` (golden thresholds).
4. `docs/phase1/ACCEPTANCE.md` §`WP-1.1b acceptance plan` for the contract style; your WP-1.1c acceptance section is being appended by the tester in parallel.

## Task — WP 1.1c

Deliverables (all committed):

**A. `tools/fixtures/gen.py`** — stdlib Python only (no third-party imports; `zlib`, `struct`, `base64`, `hashlib`, `json`, `argparse`, `pathlib`, `os`, `sys`). Deterministic: fixed byte blobs, no timestamps/dates (`CreationDate`/`ModDate` omitted or fixed), no random, stable ordering, fixed zlib level → same bytes on every machine.
- Writes `tests/fixtures/synthetic/<name>.pdf` (the 20 fixtures below), `tests/fixtures/synthetic/expected/<name>.json` (probe specs), `tests/fixtures/MANIFEST.sha256` (sorted: sha256 + relative path of every fixture and expected file).
- CLI: default = write the tree; `--check` = regenerate into a temp dir and byte-compare against the committed tree (exit 0 identical, 1 with a diff list; never writes the repo); `--force` optional.
- A small PDF builder inside gen.py: objects, xref table, trailer, stream compression (Flate), content streams; all offsets correct; each PDF valid.
- Embedded assets (fixed bytes, no external fonts/files/network): a dedicated minimal CC0 **4-glyph TrueType** font you build yourself (valid tables: head/hhea/hmtx/maxp/cmap/glyf/loca/name/post/OS2; 4 simple glyph outlines; no hinting needed) — embed as base64; a 64×64 baseline 4:2:0 **JPEG** (generate once with Pillow locally and embed the bytes as base64 in gen.py, or handcraft — either way the bytes are fixed and committed in the script); the 1-bit stencil, strip images, predictor-encoded payloads generated deterministically in code.

**The 20 fixtures** (names exact; default page **200×150 pt** → 200×150 px at 72 dpi, 400×300 px at 144 dpi; probes top-left pixel coords, ≥2 px inside flat interiors, `tol` where noted):

1. `paths-basic` — `re` fill, `S` width-4 stroke, cubic `c` fill, `v`/`y` curves, `B`/`B*`/`b`/`b*`, `s`, even-odd donut `f*` (interior probes tol 0; donut hole white; stroke-centre black; ink bbox ±2 px).
2. `clips` — `re W n` + full-page fill, nested clips with `q/Q` restore, `W*` hole clip, clip under `cm`, clip on image/text, paint-free `n` (inside/outside/hole probes tol 0).
3. `colour-alpha` — `g`/`rg`/`k` fills, `cs`/`scn` DeviceRGB, `ca`/`CA` 0.5 overlapping fills, ExtGState restore (grey 0.5 → 127/128 ±1; black 50% on white → 127/128 ±1; CMYK 0/1/1/0 red ±4; overlap exact ±1).
4. `images-flate-rgb` — 8×8 Flate raw RGB scaled 4× with asymmetric quadrant colours; 8-bit Gray Flate gradient (quadrant centre probes tol 0, gradient endpoints ±1).
5. `images-1bit` — 16×16 1-bit ImageMask stencil drawn twice in red/blue; 1-bit Flate grayscale `/Decode [1 0]` (on/off probes tol 0; row padding + MSB order).
6. `images-dct` — 64×64 baseline 4:2:0 JPEG, asymmetric quadrants + diagonal, `/DCTDecode /DeviceRGB`, 1:1 (quadrant centre probes ±8).
7. `images-inline` — inline `BI/ID/EI`: Flate RGB strip with `/P 15` predictor, raw 3×1 strip, 1-bit stencil, payload containing literal `EI` bytes (probes tol 0).
8. `text-type3` — Type 3 with `/FontMatrix [0.01 0 0 0.01 0 0]`, CharProcs with `d0` paint and `d1` bbox (fill+stroke), Encoding Differences, Widths (glyph ink/background probes, second-glyph advance).
9. `text-truetype-simple` — embedded minimal TrueType `/FontFile2`, WinAnsi + `/Differences` remap, Widths (glyph box + advance probes for remapped codes).
10. `text-cid` — Type 0 `/Identity-H`, descendant CIDFontType2, 2-byte big-endian codes, `/W` runs + `/DW`, two fonts: `/CIDToGIDMap /Identity` and explicit stream map (glyph shape/position probes ±1 px).
11. `text-cff` — bare Type 1C CFF `/FontFile3 /Type1C`, Type 2 charstrings using `rmoveto/rlineto/rrcurveto/vhcurveto/hhcurveto/endchar`, hstem hints, Encoding Differences (glyph probes + advance).
12. `text-state` — embedded TrueType text through `TL`, `T*`, `'`, `\"`, `Td`, `TD`, `Tm` (rotate 90°, scale 2), `TJ` ±kerning, `Tc`, `Tw`, `Tz 50%`, `Ts`, `Tr 3` (ink-bbox per line, glyph position probes, invisible text leaves white).
13. `patterns-tiling` — **2 pages**: PaintType 1 cell (rect+diagonal, XStep≠BBox) and PaintType 2 uncoloured filled red then blue; Matrix scale 2 and rotate 90 (probes on repeated tiles at several offsets, gap white, diagonal phase, inherited colour).
14. `patterns-shading` — axial type 2 red→blue with `/Extend`, exponential type 1 function, shading pattern `/PatternType 2` under pattern matrix (endpoint probes ±1, midpoint ±3, monotonicity).
15. `softmask-luminosity` — ExtGState `/SMask` `/S /Luminosity` with grayscale gradient form over red source; `/SMask /None` reset (probes at 25/50/75% mask: red→white mixing expected ±2; reset object solid red).
16. `transparency-group` — Form XObject `/Group /Transparency /I true` with 50% red then 50% blue overlap; nested group alpha 0.5 (overlap probe (128,64,191)±2 — isolated-group value — distinguishes from direct (128,128,191)).
17. `forms-xobject` — Form XObject with `/BBox` clipping overflow content, `/Matrix` translation, nested form with own resources, `Do` under `cm`, colour change inside (inside probes, outside-BBox white, parent colour unchanged after `Do`).
18. `filters-decoders` — content streams in ASCIIHex, ASCII85, RunLength, LZW (EarlyChange 1 **and** 0); Flate images with PNG Predictor 15 exercising all 5 filters, TIFF Predictor 2, 1-bit Flate (colour probes + decoded-byte sanity).
19. `page-boxes-robust` — **3 pages**: MediaBox 300×200 + CropBox `[20 30 200 150]`; `/Rotate 90` asymmetric mark; marked content `BDC/EMC`, `ProcSet`, `OPM`, comments, unknown operators (dimensions + crop-origin/orientation probes; unknown ops skip without abort).
20. `scroll-120p` — **120 pages** sharing one content object (200×280 pt, 50 rects + Type 3 text).

**B. `tests/fixtures/synthetic/expected/<name>.json`** — probe/spec format (document it in `tools/fixtures/README.md` or the gen.py docstring): page count, `size` per dpi (or page pt + dpi→px rule), `probes` with explicit dpi scoping for 72 and 144 so `check_fixtures.py` is unambiguous (e.g. `"probes": {"72": [...], "144": [...]}` or each probe carries `"dpi"` — pick one, keep it uniform), `checks` list (`ink-bbox`, `alpha-opaque`, `ink-fraction` where useful), `tol` for DCT (±8) and other non-exact cases. Expected RGB values must be the true raster values of the fixture's content (compute them from the geometry/colour, not guessed) — the tester will spot-check expected values against the PDF content.

**C. `tools/check_fixtures.py`** — Pillow + numpy allowed (listed in `tools/requirements.txt` already: `numpy>=2.0`, `Pillow>=10.0`). CLI: `--heme <bin>` (required for a run), `--dpi 72,144` (default), `--fixtures <dir>` (default `tests/fixtures/synthetic`), `--goldens <dir>` optional (default `tests/golden`), `--help`. For each fixture page × dpi: run `<heme> render FILE --page N --dpi D -o <tmp>/out.ppm` (and PNG for alpha-opaque where specified), check exit 0, dimensions (page pt × dpi/72), probes at the dpi's coordinates (|Δchannel| ≤ tol), `ink-bbox` (ink = pixel within 8 of white, bbox edges ±4 px @72 / ±8 px @144 or the JSON's stated tolerance), `ink-fraction ±1.0 pp`, `alpha-opaque` (PNG alpha == 255 everywhere); golden comparison **only if** the golden PNG exists (`<name>-<dpi>.png`): MAE ≤ 0.25, p99 Δ ≤ 12, pixels Δ>16 ≤ 0.05%. Print per-fixture PASS/FAIL lines + a summary; exit 0 only if all pass. `heme render` does not exist yet (WP 1.8) — ensure `--help`, imports and `py_compile` work now; a dry-run with a missing binary must fail cleanly.

**D. `docs/phase1/reports/wp-1.1c-engineer.md`** — STATUS/SUMMARY/COMMITS/FILES/EVIDENCE (commands + quoted output: `gen.py --check`, `py_compile`, fixture list with sizes/page counts, `git ls-files '*.pdf'`) /QUESTIONS/VERIFIER NOTES/NEXT.

## Out of scope

`tests/golden/` (needs `heme render`, WP 1.8), `interp`/`dl`/`raster`/`fonts`/`images`/`patterns`/`page`/`view`, CLI, any change to `content/`/`doc/`/`filters/`.

## Rules

- Standing orders: well-written, robust, SECURE code; deterministic generator; hostile-input mindset is not needed for the generator itself but validate paths/CLI args; no absolute paths in tracked sources; no network; **iterate** (hostile review of your diff, fix, re-run, repeat).
- Commit incrementally with explicit paths (`git add tools/fixtures/gen.py tools/check_fixtures.py tests/fixtures/...` then commit with pathspec, retry on index.lock); never `git add -A`; never commit `out/`, scratch, `__pycache__`, `.corpus-cache`. `git ls-files '*.pdf'` will now list only `tests/fixtures/synthetic/*.pdf` (allowed by PLAN §1.2 — the release allowlist is `tests/fixtures/**`).
- Write the report early, update as fixtures land; if you approach the turn budget: commit WIP + report, stop. Fixtures are a big WP — build the PDF builder + first fixtures first and commit in batches (e.g. paths/clips/colour, images, text, patterns/masks/forms, robustness, scroll-120p).
- Private corpus off-limits; don't edit `PLAN.md`, `docs/phase1/PLAN.md`, `TEAM_LOG.md`, `ACCEPTANCE.md`, `VERIFICATION.md`, `docs/phase0/*`.
- An intervening coordinator/tester docs commit on top of `0a5c5f4` is expected, not a conflict.
- QUESTIONS: conservative choice in code + flag in report; don't block.
