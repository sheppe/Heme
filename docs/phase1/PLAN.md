# Phase 1 — PDF core (headless renderer)

**Status:** IN PROGRESS — started 2026-12-31. Owner approved **Phase 1** on 2026-12-31 ("Looks good, go ahead with Phase 1") and thereby accepted the two Phase 0 FLAGs (small-fill bench, upload mean). Phase 0 gate signed (`docs/phase0/PHASE0_REPORT.md`, `ACCEPTANCE.md` at `99598d6`). Phase 2+ must not start without explicit owner approval.
**Source of truth for scope:** `PLAN.md` §3 (architecture), §4.1 (Tier 1), §5 Phase 1, §6 (verification), `docs/phase0/TOLERANCES.md` (frozen ruler), round-0 reports under `docs/plan/reports/`.

## Definition of done

- The `heme` Blood package (repo root, one package `heme`, entry `heme.main`, deps per PLAN §3.1) implements the 15 Phase-1 WPs: `doc`+`filters`, `content` tokenizer, synthetic fixture generator, `interp` + frozen `dl` display list, text state, `raster` core, image blits, `images` (Flate/1-bit/stencil/ImageMask/DCT/inline), `patterns` (tiling + shading types 1 & 2), `fonts` small (Type 3, simple TrueType) and large (Type 0 CID, CFF/Type 1C Type 2), transparency groups + constant alpha, luminosity soft masks, CLI (`heme render` PPM/PNG deterministic, `heme info`), corpus acceptance run.
- `blood check` / `blood lint` / `blood test` clean; `tools/fixtures/gen.py --check` byte-identical; `tools/check_fixtures.py --heme <bin> --dpi 72,144` passes (probes + goldens); `heme render` deterministic (two runs byte-identical); `git ls-files '*.pdf'` only `tests/fixtures/**`; zero private names/paths in tracked files.
- **Corpus gate (P1-CORPUS-VIS + P1-CORPUS-PERF):** every page of A1 (21 pp), A2 (24 pp) and B1 (4 pp), at 72 and 144 dpi, renders without crash/timeout within `docs/phase0/TOLERANCES.md`; G1-PERF-1..4 met on the same machine; any known diff signed off by the owner in `docs/phase1/KNOWN_DIFFS.md`; numbers in `docs/phase1/PHASE1_CORPUS_REPORT.md` (labels/numbers only).
- `docs/phase1/VERIFICATION.md` signed by `application-tester` on the settled pin: every P1-* check re-run on a `git archive` copy; zero open P0/P1; P2s listed in `ACCEPTANCE.md`.
- `docs/phase1/PHASE1_REPORT.md` written by the coordinator with quoted evidence and verdict; **owner approval at the gate before Phase 2**.

## Work packages (order — PLAN §5)

| # | WP | Deliverable | Definition of done |
|---|---|---|---|
| 1 | **1.1a** | `doc` + `filters`: xref/objstm/page tree, inherited boxes/rotate, content-stream assembly, ASCII85/RunLength/LZW, DCT→`image.jpeg_decode`, predictor hooks, inline-image byte scanner; plus the `heme` package skeleton (`package.blood`, `package.lock`, minimal `main.blood` stub) | `blood test` on synthetic PDFs: boxes/rotate/resources/stream decoding for every corpus-profile filter; every failure is a `fails` value, never a trap |
| 2 | **1.1b** | `content` tokenizer + operator table | tokenizer round-trips a synthetic stream of every Tier-1 operator + inline image; unknown operators yield a recorded token, not an error |
| 3 | **1.1c** | synthetic fixture generator (`tools/fixtures/gen.py`, stdlib Python) + committed `tests/fixtures/synthetic/*.pdf` + `expected/*.json` + `MANIFEST.sha256` + `tools/check_fixtures.py` | the **20** named feature groups of tester report §2; `gen.py --check` byte-identical; `git ls-files '*.pdf'` only `tests/fixtures/**` |
| 4 | **1.2a** | `interp` state machine: q/Q/cm, paths m/l/c/v/y/re/h, paint ops, colours, clip W/W*, ExtGState (alpha, line state), Forms, display-list builder (`dl` frozen + golden serialization) | display list for fixture pages is byte-identical on re-run; every op maps 1:1 to a test assertion |
| 5 | **1.2b** | text state: BT/ET/Tf/Tm/Td/TD/T*/TL/Tc/Tw/Tz/Ts/Tr/Tj/TJ/'/`"` | glyph runs emitted with positions for Type 3 / simple TrueType / CID fixtures; clips carried on the run |
| 6 | **1.3a** | `raster` core: tile surface, clip stack (rect clip + coverage masks), alpha, strokes (`expand_stroke`), premultiplied output, `canvas_into_surface` | pixel probes: fills, strokes, even-odd, rect clip, path clip, soft-mask alpha within tolerance |
| 7 | **1.3b** | image blits + scaling + colour conversion (Gray/RGB/CMYK/1-bit/ImageMask) into the raster surface | 1×1, 2×2, scaled and masked blits match reference pixels; premultiply/unpremultiply round-trips |
| 8 | **1.4** | `images`: Flate raw/1-bit/stencil/ImageMask, DCT, inline fast path (predictors, strips, stencils), decoded-image cache keyed by (obj, scale) | Profile-B gadget (18,919 inline images on one page) decodes + blits under the render budget; cache hit = 0 allocs |
| 9 | **1.7a** | transparency groups + constant alpha (`ca`/`CA`, Form group layers, `composite_layer`) | a group with alpha blends as one layer, not per-object; probes on nested groups |
| 10 | **1.6** | `patterns`: tiling cell render + reuse, shading type 1 (function-based) and type 2 (axial), shading patterns | a page-sized tiling pattern renders once per (page, scale); gradient ramp probes match analytic values; mask-bearing patterns work |
| 11 | **1.5a** | `fonts` small: Type 3 CharProcs (compiled path/glyph cache), simple TrueType via `text.font` + Widths + Differences→GID, `text.font.Store` ownership | Type 3 + TrueType strings draw at the pen positions the widths predict; per-glyph cache hit = 0 outline calls |
| 12 | **1.5b** | `fonts` large: Type 0 CID TrueType (Identity-H, CIDToGIDMap, W/DW), Type 1C CFF parser + Type 2 charstring interpreter | CID and CFF fixture strings match reference glyph shapes within tolerance; unsupported charstring op fails the glyph, not the page |
| 13 | **1.7b** | luminosity soft masks (mask render → alpha scale → composite) | mask suite: 0/50/100 % masks, inverted `/Decode`, masks in pattern resources (Profile A shape) |
| 14 | **1.8** | CLI: `heme render FILE --page N --dpi D -o out.png|out.ppm`, `heme info FILE`, `--tile WxH`; deterministic output | same input + flags → identical output hash twice; `heme info` prints page count, box, rotate without rendering |
| 15 | **1.9** | corpus acceptance run + report | every page of the three profiles renders without crash/trap, within tolerance, median time below baseline; numbers in `docs/phase1/PHASE1_CORPUS_REPORT.md` |

Dependency order is the table order. **1.6 sits after 1.7a** because the corpus carries luminosity soft masks inside pattern resources.

## Work split and round loop (per-WP)

| Role | Deliverable | Owned paths |
|---|---|---|
| `software-engineer` (persistent session) | one WP at a time: code + tests + report | `package.blood`, `package.lock`, `main.blood`, `doc/`, `content/`, `filters/`, `interp/`, `dl/`, `fonts/`, `images/`, `patterns/`, `raster/`, `page/`, `view/` (Phase 2), `tests/`, `tools/fixtures/`, `tools/check_fixtures.py`, `docs/phase1/reports/wp-*.md` |
| `application-tester` (persistent session) | `docs/phase1/ACCEPTANCE.md` (per-WP sections, written ahead of each WP's verification), `docs/phase1/VERIFICATION.md` (append-only verdicts, `V-n` defects) — **does not commit** | `docs/phase1/ACCEPTANCE.md`, `docs/phase1/VERIFICATION.md` |
| coordinator | scope, briefs, rulings, pre-check, corpus runs (private, labels/numbers only), commits, `PHASE1_CORPUS_REPORT.md`, `PHASE1_REPORT.md`, `KNOWN_DIFFS.md` bookkeeping | `docs/phase1/PLAN.md`, `TEAM_LOG.md`, `briefs/`, `PHASE1_CORPUS_REPORT.md`, `PHASE1_REPORT.md`, cleanup of `out/archive` |
| `ux-designer`, `technical-writer` | not required in Phase 1 (no user-facing surface; docs at Phase 3) | — |

Per WP: **engineer brief** (resume of the persistent session) + **tester acceptance-plan section** → engineer commits → coordinator pre-check (`blood check/lint/test`, grep promised artifacts, read report) → **tester verify round** on a pristine `git archive <sha>` copy (`out/archive/<sha>`, never the live tree) appending `## WP-x verification — commit <sha> — verdict: PASS|FAIL` to `VERIFICATION.md` → PASS: next WP; FAIL: `V-n` fix brief to the same engineer session, re-verify affected checks at the new pin.

## Coordinator rulings (Phase 1)

- **P1-R1** — Formal phase start: `P1-R1` (this document). The repo gains the `heme` package in WP 1.1a: root `package.blood` per PLAN §3.1 (`name: "heme"`, `entry: "heme.main"`, deps `pdf`, `svg`, `image`, `text.font`, `ui` with `allow_ffi: true` + `allow_callbacks: ["blood_ui_live_relayout_cb"]`, `ui.app` with `allow_ffi: true`), `package.lock` via `blood pkg lock`, and a minimal `main.blood` stub (`pub fn main() -> u8` printing usage, exit 2). The real CLI lands in WP 1.8. No nested `package.blood` files (one package; subfolders carry dotted namespaces).
- **P1-R2** — Module layout per PLAN §3.2: `doc/`, `content/`, `filters/`, `interp/`, `dl/`, `fonts/`, `images/`, `patterns/`, `raster/`, `page/`, `main.blood` (+ `view/` in Phase 2). Sibling `*_tests.blood` in the same namespace; sentence-style test titles (never collide with function names). Caps: `[.Fs, .Stdio]`; add `.Env` only when code uses env (Phase 2 hooks).
- **P1-R3** — Ruler: `docs/phase0/TOLERANCES.md` (frozen 2026-12-31, D8). Thresholds change only with owner sign-off.
- **P1-R4** — `heme render` accepts `-o *.ppm` (binary P6) and `*.png` (D10). `heme info FILE` prints, without rendering: first line `pages: <N>`, then one line per page `page <i>: media=<x0> <y0> <x1> <y1> crop=<x0> <y0> <x1> <y1> rotate=<deg>` (points, trimmed decimals; 1-based pages). Same input + flags → byte-identical output.
- **P1-R5** — Verification loop: engineer commits per WP with explicit paths (code, tests, fixtures, `docs/phase1/reports/wp-<id>-engineer.md`); coordinator pre-checks; `application-tester` verifies on `git archive <pin>` (`out/archive/<pin>`) and appends to `VERIFICATION.md`; defects carry `V-n` IDs. Tester writes only `docs/phase1/ACCEPTANCE.md` + `VERIFICATION.md` and does not commit — the coordinator commits those with explicit paths.
- **P1-R6** — Private corpus: only the coordinator runs `tools/corpus/run.py` with `HEME_CORPUS_DIR` (hard-link staging outside the repo, neutral label names); no private name/path/hash/image in tracked files; agents never open the private PDFs. The tester may read `.corpus-cache` artefacts (labels/numbers only) to recompute metrics with its own PPM reader.
- **P1-R7** — Performance protocol per `docs/phase0/TOLERANCES.md` §"Performance gate numbers": PPM both sides, alternated order, 1 warm-up + 3 measured reps, median; all pages at 72 and 144 dpi; PNG arm at 144 dpi for the 21-page book total. If same-machine Poppler re-measurement differs >10% from PLAN §2, record both and recompute absolute caps with the same ratios (ratios never loosen).
- **P1-R8** — Robustness: every malformed/unsupported input ends in a `fails` value (recorded, skipped), never a trap; unknown operators are recorded and skipped (count per page available for the viewer warning); unsupported charstring op fails the glyph, not the page; no crash/timeout on any synthetic or corpus page (P0).
- **P1-R9** — Fixtures: `tools/fixtures/gen.py` (stdlib Python, deterministic fixed byte blobs) + `tests/fixtures/synthetic/*.pdf` + `expected/*.json` + `tests/fixtures/MANIFEST.sha256` + `tools/check_fixtures.py` (Pillow + numpy per `tools/requirements.txt`); the **20** named groups of tester report §2 (default page 200×150 pt → 200×150 px at 72 dpi; probes ≥2 px inside flat interiors). Goldens in `tests/golden/` committed by the engineer only after probes pass; updates later need application-tester approval (`golden:` commit prefix).
- **P1-R21** — Fixture-group count: the tester report §2 table names **20** fixture groups (not 21); the named list is authoritative and the "21" wording in `PLAN.md` §5/§6.2 and `docs/phase1/PLAN.md` is corrected here. `tests/golden/` is out of scope for WP 1.1c (goldens need `heme render`, which lands at WP 1.8); `tools/check_fixtures.py` must support golden comparison when `tests/golden/` exists but must not require it.
- **P1-R10** — Scope fence: annotations, editing, forms, search, text selection, dashes, blend modes, CCITT/JBIG2/JPEG 2000, encryption, base-14 fallback, rotation of page content beyond `/Rotate`, and the Phase 2 viewer (`view/`, window loop) are **out of scope** in Phase 1. `ui` is used only in Phase 2; Phase 1 is headless (tests + CLI).
- **P1-R11** — Blood discipline: `blood check`/`lint`/`test` green at every WP commit; stay inside Blood's idioms from the `blood` skill (no `let mut`, owned `Vec<u8>` boundaries, `fails`/`needs`/`provide`, `get_view`/`get_cloned`, `[u8]` for PDF bytes, no `String`/`as`/`::`, no `/* */`); `blood show --docs SYM` when unsure of a signature. Prefer the `pdf` package's parser helpers; adapt/vendor `svg` rasterizer helpers inside `raster/` with MIT attribution where the public API is short (D6).
- **P1-R12** — Commit craft: explicit paths (never `git add -A`), incremental commits, retry on `.git/index.lock`; never commit scratch, binaries, `.corpus-cache/`, `out/`, or `__pycache__`; `git ls-files '*.pdf'` stays limited to `tests/fixtures/**`.
- **P1-R13** — `blood-lint.json` at the repo root may allow **only** `unwired_export` (public module APIs tested before their wiring lands in later WPs); any other allowance needs a ruling.
- **P1-R14** — Page `/Rotate` maps to the nearest multiple of 90; output is always one of 0/90/180/270 (e.g. −90→270, 450→90, 360→0, 45→90).
- **P1-R15** — CropBox defaults to MediaBox; an explicit CropBox is returned as-is in `doc` (rendering WPs must intersect CropBox with MediaBox when building the page transform).
- **P1-R16** — `/Contents` array streams are joined with one `\n` between streams; cumulative content limit 134,217,728 bytes; over-limit → `fails`.
- **P1-R17** — Missing MediaBox → `MissingMediaBox`; degenerate/reversed-normalizing boxes → `InvalidBox`; both are `fails` values, never traps.
- **P1-R18** — Inline-image scanner: `scan_inline_image` (whitespace-delimited `EI` + token-continuation check) and `scan_inline_image_known_length` (whitespace then `EI`); the content tokenizer uses the known-length variant when the inline dict carries a length (`/L`, `/Length`), otherwise the heuristic; inherent ambiguity of embedded ` EI ` text is documented.
- **P1-R19** — **R17 clarified** (closes tester finding V-1, P2): rectangles given in reversed corner order are **normalized via min/max** (standard PDF viewer rectangle interpretation; `[300 400 0 0]` → `Rect 0,0,300,400`); only zero-area/degenerate boxes fail `InvalidBox`. No code change; a committed test pinning reversed-order normalization is owed in the engineer's next round (small addendum, not a round of its own). *(Test landed: `182e7ce`, `doc/doc_tests.blood` test "doc normalizes reversed corner order rectangles".)*
- **P1-R20** — Tokenizer conservative choices accepted as documented in the WP-1.1b report: a `%` comment without an end-of-line marker before EOF fails `.UnterminatedComment` (PDF 32000-1 §7.2.3 requires an EOL terminator; hostile-input strictness kept); numeric tokens are strict whole tokens (`1.2.3`, `12a` → `BadNumber`); run-together operator letters are one recorded unknown operator token; `/L` and `/Length` are the only inline-image length keys and must be non-negative integers; octal `\ddd` above 255 is masked to the low 8 bits; tokenizer limits as listed in the report (`MAX_*`).
- **P1-R22** — Fixture totals: the 20 fixtures span **142** pages (17 single-page fixtures + `patterns-tiling` 2 + `page-boxes-robust` 3 + `scroll-120p` 120); the "133" in acceptance row W1.1c-04 is an arithmetic slip (tester corrects it at verification). The `images-inline` DecodeParms carrying both `/P 15` and `/Predictor 15` is accepted (`/Predictor 15` is the functional key; `/P` is ignored by spec renderers; the spec wording stays satisfied).
- **P1-R23** — DeviceCMYK in Tier 1 uses the **naive subtractive** conversion `R=255·(1−C)(1−K)`, `G=255·(1−M)(1−K)`, `B=255·(1−Y)(1−K)` (so `0 1 1 0 k` → `[255,0,0]`, the fixture's expected value ±4). Poppler's ICC-managed output for CMYK objects differs (e.g. `(237,28,36)`); that is a recorded reference difference, never a Heme defect. Profile A (DeviceRGB) is unaffected.
- **P1-R24** — The `colour-alpha` fixture stays as specified (no explicit `G`/`K` stroke probe added); WP 1.2a's interpreter unit tests must cover `G` and `K` (and every other Tier-1 colour operator) explicitly.

## Verification commands (gate)

```
blood check && blood lint && blood test
blood build heme.main -o out/heme
python3 tools/fixtures/gen.py --check
python3 tools/check_fixtures.py --heme out/heme --dpi 72,144
git ls-files '*.pdf'            # only tests/fixtures/**
```

Private corpus (coordinator/tester, local only): `tools/corpus/run.py init|refs|compare --heme-bin out/heme|report`, `refs` already in `.corpus-cache/`, thresholds `docs/phase0/TOLERANCES.md`.

Gate verdict written to `docs/phase1/PHASE1_REPORT.md`; Phase 2 starts only after the owner explicitly approves it.
