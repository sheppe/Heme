# Round 0 — application-tester: Heme verification and acceptance strategy

**Scope.** Verification and acceptance for the plan in `PLAN.md` v0.1. Thresholds and gate numbers below are proposals for owner confirmation; once confirmed they are frozen in `docs/phase0/TOLERANCES.md` and change only with owner sign-off recorded there.

## 1. Test levels and CI boundary

| Level | What it checks | Where / command | CI? |
|---|---|---|---|
| L0 static | Blood source checks, lint, release-safety | `blood check`; `blood lint`; `tools/check_release.sh` (`git ls-files '*.pdf'` = `tests/fixtures/synthetic/*.pdf` only; no `.corpus-cache/` tracked; no private path/hash in tracked files) | yes |
| L1 Blood unit | Tokenizer, filters, interp state, raster primitives, fonts, patterns, page/doc; tests run on in-memory buffers, no display | `blood test` (`tests/unit/<module>_test.blood`; layout aligned with software-engineer report) | yes |
| L2 synthetic fixtures | Tier 1 behaviour end-to-end through `heme render` and `heme info` | `python3 tools/fixtures/gen.py --check`; `python3 tools/check_fixtures.py --heme <bin> --dpi 72,144` | yes |
| L3 pixel probes | Exact/±tol colour checks at known coordinates, dims, alpha, ink bbox/fraction, determinism (two runs byte-equal) | probes in `tests/fixtures/synthetic/expected/*.json`, run by `check_fixtures.py`; raster-unit probes in `blood test` | yes |
| L4 golden images | Drift guard on approved renders | `tests/golden/<name>-72.png` (+`-144` subset); `check_fixtures.py` | yes |
| L5 headless UI | Viewer model/layout/scheduler/texture-cache invariants through a stub window seam (no surface, deterministic input events); asserts command trace, cancellation, upload/release balance | `blood test` (`tests/unit/view_*_test.blood`) | yes |
| L6 real window / agent screen | `ui.Window` open, draw, input, fullscreen, resize, perf log, screenshots on the agent desktop | `tools/ui_smoke.py` + `python3 tools/perf_report.py`; artifacts in `out/phase2/` | no (display + GPU) |
| L7 private corpus | Visual tolerance, structural probes, timing on the 3 profile PDFs | `tools/corpus/run.py` with `HEME_CORPUS_DIR`; all outputs in `.corpus-cache/` | never |

CI pipeline: `blood check` → `blood lint` → `blood test` → build → `gen.py --check` → `check_fixtures.py` → `tools/check_release.sh`. CI installs wgpu-native v29 per the repo build notes but has no private corpus, no real display and never sets `HEME_CORPUS_DIR`; `tools/corpus/` refuses to run when `CI=true` without an explicit local override. L6 and L7 are mandatory local gate steps recorded in `docs/phaseN/ACCEPTANCE.md`, not CI.

## 2. Synthetic fixtures

Generator `tools/fixtures/gen.py` (dev-only, stdlib Python) deterministically writes committed PDFs to `tests/fixtures/synthetic/` plus `expected/<name>.json` and `tests/fixtures/MANIFEST.sha256`. Compressed streams, the tiny JPEG and the minimal 4-glyph TTF (built once, dedicated CC0, embedded as base64) are fixed byte blobs in the generator so `--check` is cross-machine byte-identical; no private data, no external fonts. Default page `200×150 pt` → exactly `200×150 px` at 72 dpi. Probe format: `{"dpi":72,"size":[200,150],"probes":[{"x":..,"y":..,"rgb":[r,g,b],"tol":0}],"checks":["ink-bbox","alpha-opaque"]}` with top-left pixel coords; probes stay ≥2 px inside flat interiors, away from AA edges. `heme render` must render to `-o out.ppm` (binary P6) as well as PNG so corpus/timing can use PPM on both sides (WP 1.8 requirement). Checker `tools/check_fixtures.py` uses Pillow + numpy listed in `tools/requirements.txt`.

| Fixture | Must contain | Asserts / regression caught |
|---|---|---|
| `paths-basic` | `re` fill, `S` width-4 stroke, cubic `c` fill, `v`/`y` curves, `B`/`B*`/`b`/`b*`, `s`, even-odd donut `f*` | interior probes tol 0; donut hole white; stroke-centre black; ink-bbox ±2 px; catches fill rules, curve control conventions, close/stroke semantics |
| `clips` | `re W n` + full-page fill, nested clips with `q/Q` restore, `W*` hole clip, clip under `cm`, clip on image/text, paint-free `n` | inside/outside/hole probes tol 0; catches clip stack, even-odd clip, CTM-at-clip, clip persistence/restore |
| `colour-alpha` | `g`/`rg`/`k` fills, `cs`/`scn` DeviceRGB, `ca`/`CA` 0.5 overlapping fills, ExtGState restore | probes: grey 0.5 → 127/128 ±1; black 50% on white → 127/128 ±1; CMYK 0/1/1/0 red ±4; overlap values exact ±1; catches alpha formula, state restore, CMYK conversion |
| `images-flate-rgb` | 8×8 Flate raw RGB scaled 4× with asymmetric quadrant colours; 8-bit Gray Flate gradient | quadrant centre probes tol 0, gradient endpoints ±1; catches Flate, `/Decode`, flipped rows, pixel scaling |
| `images-1bit` | 16×16 1-bit ImageMask stencil drawn twice in red/blue; 1-bit Flate grayscale `/Decode [1 0]` | on/off pixel probes tol 0 (covers row padding and MSB bit order); catches stencil polarity, bit unpacking, paint colour |
| `images-dct` | embedded 64×64 baseline 4:2:0 JPEG, asymmetric quadrants + diagonal, `/DCTDecode /DeviceRGB`, 1:1 | quadrant centre probes ±8; catches DCT bridge, orientation, colour channels |
| `images-inline` | inline `BI/ID/EI`: Flate RGB strip with `/P 15` predictor, raw 3×1 strip, 1-bit stencil, payload containing literal `EI` bytes | probes tol 0; catches inline tokenizer terminator, DecodeParms, fast path |
| `text-type3` | Type 3 with `/FontMatrix [0.01 0 0 0.01 0 0]`, CharProcs with `d0` paint and `d1` bbox (fill+stroke), Encoding Differences, Widths | glyph ink/background probes, second-glyph advance; catches CharProc execution, FontMatrix, d0/d1, glyph cache |
| `text-truetype-simple` | embedded minimal TrueType `/FontFile2`, WinAnsi + `/Differences` remap, Widths | glyph box + advance probes for remapped codes, golden; catches Differences→GID, `/FontFile2`, widths |
| `text-cid` | Type 0 `/Identity-H`, descendant CIDFontType2, 2-byte big-endian codes, `/W` runs + `/DW`, two fonts: `/CIDToGIDMap /Identity` and explicit stream map | glyph shape/position probes ±1 px, golden; catches code byte order, W/DW parsing, CIDToGIDMap stream, 1000-unit scaling |
| `text-cff` | bare Type 1C CFF `/FontFile3 /Type1C`, Type 2 charstrings using `rmoveto/rlineto/rrcurveto/vhcurveto/hhcurveto/endchar`, hstem hints, Encoding Differences | glyph probes + advance, golden; catches CFF INDEX/charset, Type 2 stack/width, hint skipping |
| `text-state` | embedded TrueType text through `TL`, `T*`, `'`, `"`, `Td`, `TD`, `Tm` (rotate 90°, scale 2), `TJ` ±kerning, `Tc`, `Tw`, `Tz 50%`, `Ts`, `Tr 3` | ink-bbox per line, glyph position probes, invisible text leaves white, golden; catches each text-state operator |
| `patterns-tiling` | 2 pages: PaintType 1 cell (rect+diagonal, XStep≠BBox) and PaintType 2 uncoloured filled red then blue; Matrix scale 2 and rotate 90 | probes on repeated tiles at several offsets, gap white, diagonal phase, inherited colour; catches cell cache keys, XStep/phase, matrix |
| `patterns-shading` | axial type 2 red→blue with `/Extend`, exponential type 1 function, shading pattern `/PatternType 2` under pattern matrix | endpoint probes ±1, midpoint ±3, monotonicity; catches function eval, extend, shading/pattern transform |
| `softmask-luminosity` | ExtGState `/SMask` `/S /Luminosity` with grayscale gradient form over red source; `/SMask /None` reset | probes at 25/50/75% mask: red→white mixing expected ±2; reset object solid red; catches luma formula, mask CTM/backdrop, state reset |
| `transparency-group` | Form XObject `/Group /Transparency /I true` with 50% red then 50% blue overlap; nested group alpha 0.5 | overlap probe (128,64,191)±2 (isolated-group value; distinguishes from direct (128,128,191)); catches group compositing/backdrop |
| `forms-xobject` | Form XObject with `/BBox` clipping overflow content, `/Matrix` translation, nested form with own resources, `Do` under `cm`, colour change inside | inside probes, outside-BBox white, parent colour unchanged after `Do`, golden; catches BBox clip, form state isolation |
| `filters-decoders` | content streams in ASCIIHex, ASCII85, RunLength, LZW (EarlyChange 1 and 0); Flate images with PNG Predictor 15 exercising all 5 filters, TIFF Predictor 2, 1-bit Flate | colour probes + decoded-byte unit asserts; catches filter and predictor bugs used by Profile B |
| `page-boxes-robust` | 3 pages: MediaBox 300×200 + CropBox [20 30 200 150]; `/Rotate 90` asymmetric mark; marked content `BDC/EMC`, `ProcSet`, `OPM`, comments, unknown operators | dimensions + crop-origin/orientation probes; unknown ops skip without abort; catches boxes, rotation direction, graceful degradation |
| `scroll-120p` | 120 pages sharing one content object (200×280 pt, 50 rects + Type3 text) | page count from `heme info`, size; used by L5/Phase 2 list and scroll tests |

Goldens: `tests/golden/<name>-72.png` for all, `-144.png` for text/pattern/shading/softmask/transparency/image-DCT fixtures. Golden compare: MAE ≤ 0.25, p99 Δ ≤ 12, pixels Δ>16 ≤ 0.05%, plus probes exact. First golden is committed only after its probes pass; updates require an application-tester-approved commit (`golden:` prefix) and rerun at both dpis. Unit tests additionally cover filter/charstring/parser edge cases without fixtures.

## 3. Private-corpus run protocol

**Discovery.** `export HEME_CORPUS_DIR=<dir>`; `python3 tools/corpus/run.py init` scans `*.pdf`, records sha256/page counts into `.corpus-cache/manifest.json` (gitignored) and assigns opaque labels `A1` (21 pp), `A2` (24 pp), `B1` (4 pp); mismatch with PLAN §2 profiles aborts. No repo file hard-codes a name; committed output uses labels only. All runs read the env var at runtime; `tools/corpus` never invoked from CI.

**Reference and Heme renders.** References: `pdftoppm -r <dpi> -f <n> -l <n> -aa yes -aaVector yes -thinlinemode shape <file> .corpus-cache/ref/<id>/p<NNN>-<dpi>` (default binary P6 PPM; Poppler version, flags, input sha256, dpi key the cache). Heme: `heme render <file> --page <n> --dpi <dpi> -o .corpus-cache/heme/<sha12>/<id>/p<NNN>-<dpi>.ppm` (P6), same dpi, 30 s/page timeout (kill = hang defect). Both sides must produce identical pixel dimensions; PNG runs additionally assert alpha = 255 on every pixel. 1-based page numbers on both sides.

**Cache vs commits.** `.corpus-cache/` holds manifest, refs, Heme renders, diff masks/clusters, `metrics/<runid>.json`, `timings/<runid>.json`, logs. Committed: `docs/phase1/PHASE1_CORPUS_REPORT.md` and `docs/phase1/KNOWN_DIFFS.md`, numbers/labels only — no images, filenames, paths, input hashes, text, or screenshots. `run.py report` refuses fields containing `/`, `.pdf` or the manifest names.

**Metrics.** Parse RGB8 PPM/PPM pairs; per-pixel `Δ = max(|ΔR|,|ΔG|,|ΔB|)`; `mae` = mean absolute channel error (0–255); `p99` = 99th percentile of Δ; `gt32`, `gt128` = share of pixels with Δ > 32 / > 128. Metrics computed on the full page; every page must pass individually (never averaged). Proposed thresholds, frozen at plan confirmation in `docs/phase0/TOLERANCES.md`:

| Profile | dpi | mae ≤ | p99 ≤ | Δ>32 ≤ | Δ>128 ≤ | flat-block pass ≥ |
|---|---|---|---|---|---|---|
| A (Chrome/Skia) | 72 | 2.5 | 64 | 2.5% | 0.10% | 99.0% |
| A | 144 | 2.0 | 64 | 2.0% | 0.08% | 99.0% |
| B (Word/Ghostscript) | 72 | 1.5 | 48 | 1.0% | 0.05% | 99.0% |
| B | 144 | 1.2 | 40 | 0.75% | 0.03% | 99.0% |

**Structural probes (every page).** Flat blocks: 16×16 grid blocks with zero variance in the reference and ≥8 px from page edge; Heme block mean error ≤ 2.0 per channel; ≥99.0% of all flat blocks pass and ≥98.0% of non-white flat blocks pass (skip non-white class only if none exist). Ink bbox: reference ink = pixel within 8 of white; bbox edges within 4 px at 72 dpi, 8 px at 144 dpi; ink pixel fraction within ±1.0 percentage point. Dimension mismatch, non-opaque alpha, crash, timeout or blank page (ref ink >1% but Heme ink <0.1%) is an automatic failure independent of metrics.

**Triage.** For a failed page compute 8-connected clusters of Δ>32 (local diff mask in `.corpus-cache/diff/`; cluster table: bbox, area, max Δ, mean Δ, share within 2 px (72) / 3 px (144) of a reference edge mask). Rules: (1) dimension/blank/timeout/alpha/flat-block/bbox failure → bug. (2) Edge-only candidate: all clusters lie within edge dilation, non-edge re-metric mae ≤ 0.8, gt32 ≤ 0.1%, gt128 ≤ 0.01%, probes pass → may be logged in `KNOWN_DIFFS.md` with owner sign-off (id, page label, dpi, numeric signature, cause); without sign-off it is a P1 tolerance failure. (3) Any cluster outside the edge mask, or non-edge metrics over limits → bug, attributed by region/feature (text/fonts, images, patterns/shadings, masks/groups/raster, page-box/doc) with numeric evidence only. (4) Never classify flat-region colour/geometry differences as intentional. Defects carry label `Profile A-1 p07`, dpi, metric row and cluster numbers; agents re-run locally against the corpus rather than receiving crops.

## 4. Performance protocol and gate numbers

**Environment note** (one line at the top of every perf report, produced by `tools/env_note.sh`): CPU model, `nproc`, RAM GB, `uname -r`, CPU governor, Blood version, Poppler `pdftoppm -v`, tested commit sha, date, display server/refresh. Baselines and Heme measured on the same machine in the same quiet session; if same-machine Poppler re-measurement differs >10% from `PLAN.md` §2, record both and recompute absolute caps from the re-measured Poppler with the same ratios (ratios never loosen).

**Method (Phase 1).** Commands timed around process spawn→exit: `heme render <file> --page N --dpi D -o out/<...>.ppm` and `pdftoppm -r D -f N -l N <file> out/<...>` both to PPM in `out/perf/`. Order alternated Poppler/Heme per repeat to cancel thermal drift; 1 warm-up discarded + 3 measured reps per page (median; min/max recorded); headline dense page of A additionally 1+7 reps. Measure all pages of all three PDFs at 72 and 144 dpi. Cold = fresh process per page (includes parse + start-up); warm = viewer page-turn/revisit measured in Phase 2 via perf log. PNG arm recorded separately at 144 dpi against the §2 PNG baseline (~3.5 s/page, ~71 s for 21 pp) for the book total only.

**Phase 1 timing gates (PPM both sides unless noted).** G1-PERF-1: every page, both profiles, 72 and 144 dpi: `median_heme ≤ 0.85 × median_poppler`. G1-PERF-2: sum of page medians per book/profile ≤ `0.80 ×` Poppler same total. G1-PERF-3: no page `> 1.0 ×` Poppler; zero timeouts/crashes. G1-PERF-4 (absolute check vs §2): A dense page 72 dpi ≤ 0.85×490 ms ≈ 417 ms and 144 dpi ≤ 0.85×1.8 s = 1.53 s; Profile B 4-page total 72 dpi ≤ 0.80×305 ms = 244 ms; A 21-page 144 dpi PNG ≤ 0.80×71 s = 56.8 s. Each report gives page label, dpi, Poppler median, Heme median, ratio, and the §2 baseline for context.

**Phase 2 viewer protocol.** Instrumentation requirement for `view`: with `HEME_PERF_LOG=<path>` write JSONL events (monotonic ms): `spawn`, `doc_open`, `first_frame` (placeholder), `page_settled`, `frame` (present interval), `tile_raster_ms`, `upload_bytes`, `release_bytes`, `cache_bytes`; `HEME_BENCH_SCROLL` feeds scripted wheel/keys through the same handler as real input. Perf logging must not allocate or block in the render path; `tools/perf_report.py` validates logs and emits the gate table. Real window on the agent screen, 1440×900 (content ≈1224 px → fit-width ≈144 dpi for 612 pt pages), Profile A 24-page book.

- **Scroll (G2-SCROLL):** continuous 2 pages/s for 12 s, repeated to ≥120 page traversals (and `scroll-120p` synthetic fixture); after 500 ms warm-up: p95 frame interval ≤ 16.7 ms at 60 Hz, ≥98% frames on time, zero main-thread stalls >50 ms; placeholders allowed while tiles complete; measured from actual present timestamps, not CPU loop counters.
- **First page (G2-FIRST):** cold process (OS page cache warm), median of 5 runs: first frame/placeholder ≤ 250 ms; first full-quality page settled ≤ `min(2.0 s, 1.25 × T144 + 150 ms)` where `T144` is the Phase 1 median Heme render for that page at 144 dpi; worst run ≤ 2.5 s. Warm reopen ≤ 1.0 s.
- **Page turn (G2-TURN):** adjacent page settled at same zoom ≤ `min(1.5 s, 1.0 × T144 + 100 ms)` median of 10 turns (uncached next page); cached revisit ≤ 150 ms.
- **Memory (G2-MEM):** default budgets texture LRU 192 MB, decoded images 96 MB, glyphs 64 MB; after 60 s scroll and 3 cycles of page 1→24→1: peak RSS ≤ 600 MB, RSS delta between end of cycle 2 and cycle 3 ≤ 32 MB, logged live texture bytes ≤ 192 MB, uploads/releases balanced except cache-held entries, clean exit 0 with all textures released. Report peak and plateau separately.

## 5. Acceptance artifacts

**Checklist template** `docs/phaseN/ACCEPTANCE.md` (application-tester-owned; commit sha and archive path in title):
```
# Phase N acceptance — <sha>
Tester: application-tester · Date: <UTC> · Archive: out/archive/<sha>/
Environment: <tools/env_note.sh one-line output>
Gate criteria: <PLAN §5 gate ids + any phase-specific additions>
| WP | check id | command | expected | observed | result |
Defects: | id | severity | WP | summary | status |
Known diffs: <KNOWN_DIFFS ids>   Corpus/perf reports: <links to committed docs>
Attestation: all checks executed on the archive copy above; open P0/P1 = 0; signed <tester>, <date>
```
**Named checks.** Phase 0: `P0-UI`, `P0-UPLOAD`, `P0-RASTER`, `P0-HARNESS`. Phase 1: `P1-UNIT` (`blood check/lint/test`), `P1-FIXTURES` (`gen.py --check` + `check_fixtures.py` 72/144), `P1-GOLDEN`, `P1-CORPUS-VIS` (all pages, 72/144, thresholds above), `P1-CORPUS-PERF` (G1-PERF-1..4), `P1-DETERMINISM` (two renders byte-identical), `P1-RELEASE-SAFETY` (no private files tracked). Phase 2: `P2-HEADLESS` (`blood test`), `P2-UIREAL` (smoke script on agent screen: open, keys, jump, zoom, rotate, fullscreen, resize, error state, clean exit), `P2-UX` (ux-designer checklist signed), `P2-PERF-SCROLL`, `P2-PERF-FIRST`, `P2-MEM`, `P2-FILES` (CLI arg, in-app picker, recents). Phase 3: `P3-FRESH` (fresh archive build reproduces binary), `P3-DOCS` (every README/CLI command and label run against tree), `P3-SAFETY`, `P3-TAG` (`v0.1.0` on tested sha, MIT LICENSE).

**Severities.** P0 — privacy leak (private file/name/path/image/text in tracked tree, commit, report or CI), crash/hang on any synthetic or corpus page, wrong page count/dimensions, blank page, broken build/unit/fixture suite on main, release-safety failure. Blocks gate; fix immediately; phase cannot close. P1 — user-visible correctness failure (tolerance failure not signed off as known diff, missing/wrong glyph/image/pattern/mask/clip/colour, wrong viewer behaviour vs UX spec), gate/performance/memory target miss, harness false pass (bad reference/metric). Blocks gate; zero open P1 at close. P2 — documented cosmetic/minor deviation within signed-off known-diff or non-Tier-1 edge case, minor label/ordering issue, performance inside gate but noted; does not block close, listed in `ACCEPTANCE.md` with rationale and must be zero unlisted at release.

**Independent re-derivation at gates.** Tester never accepts implementer numbers. For each gate: (1) export the tested commit with `git archive <sha> | tar -x -C out/archive/<sha>` (gitignored path inside repo; working tree not used) and confirm `git status` clean and archive has no untracked private files; record `sha`. (2) Re-run L0–L2 from the archive: `blood check`, `blood lint`, `blood test`, build, `gen.py --check`, `check_fixtures.py` at 72 and 144; verify golden/probe failures by reading output. (3) Phase 0: rerun all four probes; check wgpu-native v29 path and version, window open/exit 0, upload/replace/release trace, rasterizer PNG probes, harness dry run with `HEME_CORPUS_DIR` unset and with the local corpus; verify zero private files tracked and `.gitignore` entries present. (4) Phase 1: run full corpus visual + perf from the archive binary; independently recompute metrics for ≥3 sampled pages/dpi with a separate short PPM reader (not the harness's code path) and diff against harness JSON; verify determinism and every page's probes; review `KNOWN_DIFFS.md` against cluster evidence; confirm zero open P0/P1. (5) Phase 2: rerun headless tests and real-window smoke/perf/memory on the archive binary, inspect perf log for frame pacing and upload/release balance, verify screenshots/perf artifacts contain only synthetic data or synthetic labels; confirm ux-designer sign-off; verify recents/picker with temp copies only. (6) Phase 3: fresh archive build, run every documented command and key label, verify LICENSE/tag/sha and release-safety check; verify docs claims against tree. Every gate result is recorded as numbers in `ACCEPTANCE.md`; the archive directory is kept until close-out (`out/` is gitignored and never committed). Fix rounds repeat the archived-commit run on the new fix commit sha.

## Open questions

- Confirm whether `heme render` should accept `-o *.ppm` (needed for literal same-format PPM comparison/timing); if rejected, metrics and timing switch to PNG both sides and thresholds are re-proposed before Phase 1.
- Confirm `HEME_PERF_LOG` / `HEME_BENCH_SCROLL` are acceptable dev-facing env hooks in the shipped viewer (no user-visible CLI change).
- Confirm release-safety check scope: tracked `*.pdf` allowlist plus tracking of private-path/hash strings; no private file names anywhere in tracked docs.
