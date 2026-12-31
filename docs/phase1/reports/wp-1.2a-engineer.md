# WP 1.2a — software-engineer report (`dl` frozen display list + `interp` state machine)

## STATUS

DONE — `dl` (frozen, versioned display-list IR with canonical serialization) and
`interp` (content-stream interpreter for paths, paint, colour, clips, ExtGState,
Forms, display-list building) implemented, tested (85 tests), committed.
`blood check` / `blood lint` / `blood test` green.

## SUMMARY

### `dl/dl.blood` (namespace `heme.dl`)

- **Version:** `DL_VERSION = 1` (u64 field on `DisplayList`, encoded as u32 LE).
- **Types:** `Matrix` (PDF a b c d e f; `identity`, `apply`, `concat` = `current`
  applied after `added` = PDF `cm` semantics, `invert`, `determinant`,
  `has_non_finite`), `Rect {x0,y0,x1,y1}` (+ `width`, `height`, `intersect`),
  `Color {r,g,b}` (0..1), `FillRule::{NonZero, EvenOdd}`, `LineCap::{Butt,Round,Square}`,
  `LineJoin::{Miter,Round,Bevel}`, `StrokeStyle {width, cap, join, miter}`,
  `DisplayList {version, ops, media, crop, rotate, skipped_ops, unknown_ops, malformed_ops}`.
- **Op enum (all owned/Copy values, no document references):**
  `Save` (tag 1), `Restore` (2), `MoveTo` (3), `LineTo` (4), `CurveTo` (5),
  `Rect` (6), `ClosePath` (7), `Fill` (8: rule, color, alpha, ctm, clip),
  `Stroke` (9: color, alpha, style, ctm, clip), `FillStroke` (10: rule, fill,
  fill_alpha, stroke, stroke_alpha, style, ctm, clip), `ClipOnly` (11: rule, ctm),
  `EndPath` (12). `clip` is the pending `W`/`W*` rule applied after painting;
  `ClipOnly` is `W n`. `Save`/`Restore` are the rasterizer clip stack (q/Q).
- **Reserved additive slots (not emitted in 1.2a):** tags 16 TextRun, 17 ImageDraw,
  18 ShadingFill, 19 GroupBegin, 20 GroupEnd, 21 SoftMaskBegin, 22 SoftMaskEnd.
  Additive-only policy documented in `dl.blood` header: existing encodings/tags
  never change; new variants get new tags; `DL_VERSION` bumps only for
  incompatible header/encoding/semantics changes; decode rejects unknown tags.
- **Canonical serialization:** `encode(dl) -> Vec<u8>` (+ alias `serialize`) and
  `decode(data) -> DisplayList fails { Error }`. Format 1 (all integers/floats
  little-endian; f64 as IEEE-754 bit patterns via `std.f64.to_bits`):
  magic `HEDL` (4) | version u32 | media Rect (4×f64) | crop Rect (4×f64) |
  rotate u16 | skipped u64 | unknown u64 | malformed u64 | op_count u64 |
  ops (tag u8 + fixed payload; FillRule/clip/cap/join u8 enums). No hash-map
  iteration, padding, or pointers. Decode validates magic/version/enum bytes,
  checks `op_count <= MAX_DL_OPS = 262_144` and `op_count <= remaining bytes`
  before reserving (grew only up to `min(count, 4096)`), rejects truncation and
  trailing bytes. `encode`/`decode` round-trip covers all 12 op variants.
- **Golden:** `dl/dl_tests.blood` pins the exact 592-byte hex encoding of a
  sample DL (sha256 of those bytes `8b608a37a3c4bea621f5b4dac2aa93a0fc4d590b232d574a429bd545b50f973d`)
  and asserts decode/re-encode byte equality; `serialize` alias tested.
- **CTM/geometry policy (documented in `dl.blood`):** option (b) — ops carry
  their own transform. Path coordinates are in the *path user space* frozen at
  the first path-construction operator of the current path; paint/clip ops carry
  `ctm` mapping that path space to PDF default page user space (unrotated, PDF
  origin, CropBox not applied). Fill geometry is `transform(ctm, path)`; stroke
  geometry is `expand_stroke(path, style)` in path user space **then**
  `transform(ctm, ...)` — exact for uniform scale/translation/90° rotations and
  when the rasterizer expands strokes before transforming (correct for
  non-uniform/shear too). `DisplayList.media`/`crop`/`rotate` carry page geometry
  (crop already intersected with media) so the page/raster stage composes its
  page transform with each op's `ctm` without document access.

### `interp/interp.blood` (namespace `heme.interp`)

- **Entry:** `pub fn interpret_page(mut doc: heme.doc.Document, page: u64) -> heme.dl.DisplayList fails { Error }`
  (0-based page index). `Error::{Doc{err}, Content{err}, LimitExceeded{what}}` with
  `format_error`.
- **Page geometry:** reads `page_box`, `page_crop_box`, `page_rotate`,
  `page_resources`, `page_content`; `DisplayList.crop = intersect(CropBox, MediaBox)`;
  page `/Rotate`/CropBox origin are left to the page/raster stage (state stated
  in dl + report); coordinates stay in PDF default user space.
- **Graphics state:** `q`/`Q` (GState stack, cap `MAX_STATE_DEPTH = 1024`, deeper q
  suppressed and malformed-counted; unmatched Q malformed-counted; leftover q at
  EOF closed with Restore ops and counted), `cm` (concat; refreshes path mapping
  when a path is open), fill/stroke colour + space, `fill_alpha`/`stroke_alpha`,
  `StrokeStyle` (width default 1, cap Butt, join Miter, miter 10).
- **Operators implemented (all covered by tests):**
  - paths: `m l c v y re h`; `re` stays a `Rect` op when path mapping is identity
    (normalized positive w/h), otherwise expands to 4 lines + close; `v`/`y`
    expand using current point; path points map via `inv(path_ctm) * ctm` when
    `cm` occurs mid-path (singular inverse clears path + malformed count).
  - paint: `f F f* B B* b b* S s n` (close ops emit `ClosePath` first; `n` emits
    `EndPath` or `ClipOnly` with pending clip); fill rules recorded.
  - clips: `W W*` set pending clip consumed at the next paint/**n**; `W n` →
    `ClipOnly`; `W f/S/B...` → paint op `clip = Some(rule)` (rasterizer paints
    with old clip, then intersects with current path).
  - colour: `g G rg RG k K`; `cs CS sc scn SC SCN` for DeviceGray/DeviceRGB/
    DeviceCMYK including `/G /RGB /CMYK` abbreviations and named ColorSpace
    resources resolving to those (arrays accepted); unknown/Pattern colour space
    or pattern component list → recorded skip (`skipped_ops += 1`), stream
    continues; `cs` resets components to zero for the new device space; DeviceCMYK
    converts at paint time with the frozen P1-R23 naive formula
    `R=(1-C)(1-K)`, `G=(1-M)(1-K)`, `B=(1-Y)(1-K)`.
  - line state: `w` (negative clamped 0), `J` (0/1/2), `j` (0/1/2), `M`
    (clamped >= 1); invalid enums count malformed and keep prior state.
  - ExtGState `gs`: looks up `/ExtGState` in current resources (page or form);
    applies `ca`, `CA`, `LW`, `LC`, `LJ`, `ML`; `/BM` non-Normal → recorded skip;
    `/SMask` (non-Null/non-`/None`) → recorded skip for WP 1.7b; `/D` non-Null →
    recorded skip (dashes out of scope); unknown keys ignored; missing/non-dict
    entry → recorded skip.
  - Forms `Do`: Form XObject only; requires `/BBox` (4 numbers, normalized,
    non-degenerate), optional `/Matrix` (6 numbers, default identity), optional
    `/Resources` (own, else inherit parent resources, per spec), `/Group` present
    → recorded skip for WP 1.7a while still executing content; decode failure or
    content-tokenization failure → recorded `malformed_ops` and continue;
    missing XObject / Image / unknown subtype → recorded skip.
  - Form execution is **inlined**: `Save`, BBox `Rect` + `ClipOnly` with
    `ctm_form = ctm_at_Do.concat(Matrix)`, form ops with `ctm_form`, `Restore`
    (q/Q and BBox clip isolation); graphics state (colour/alpha/line/ctm) saved
    and restored around the form; form q/Q stack isolated; unbalanced q in a
    form is closed with Restore ops and counted; recursion depth limit
    `MAX_FORM_DEPTH = 12` (deeper Do recorded-skipped, never traps); forms start
    with a fresh path (any open parent path ended with `EndPath` before Save;
    residual form path ended before Restore — documented isolation choice).
  - Out of scope / skipped (styled recorded): all text ops `BT ET Tf Tm Td TD T*
    TL Tc Tw Tz Ts Tr Tj TJ ' "` (`skipped_ops += 1` each; token-by-token, no
    text state), inline image tokens, `sh`, `d` dash → skipped. Marked content
    `BMC BDC EMC MP DP`, `ri`, `i`, `BX`, `EX`, `d0`, `d1` are ignored without
    counting. Unknown operators → `unknown_ops += 1` (operands cleared, stream
    continues). Stray `ID`/`EI` known tokens also counted skipped.
  - **Malformed operand recovery:** operand stack holds numbers/names/strings/
    booleans/null plus array/dict containers (contents discarded, nesting capped
    at `MAX_OPERAND_DEPTH = 32`; `MAX_OPERANDS = 256` before an operator). For
    implemented operators the operand count must match exactly and types must
    match; any mismatch/underflow/wrong type increments `malformed_ops`, clears
    operands, and skips that operator; q/Q still execute after clearing stray
    operands to preserve save balance. Operators inside arrays/dicts, mismatched
    closers, unclosed containers/operands at EOF, leftover operands, and
    recursion/size limits increment `malformed_ops` (or fail `LimitExceeded` for
    DL op budget `MAX_DL_OPS`). Never traps. Form failures recorded as above;
    page content decode/tokenize failure fails `.Doc`/`.Content`.
- **Counters:** `skipped_ops` = out-of-scope known ops + unsupported resources/
  ExtGState keys/colour spaces/forms; `unknown_ops` = unknown operator tokens;
  `malformed_ops` = operand/nesting/state/PDF-form-content recovery events.

## COMMITS

| Commit | Subject |
|---|---|
| `d325858` | phase1(1.2a): frozen display-list IR with versioned canonical serialization |
| `2ec923b` | phase1(1.2a): display-list matrix, serialization, and decode tests |
| `1e1ffb2` | phase1(1.2a): content-stream interpreter and display-list builder |
| `4653672` | phase1(1.2a): interpreter operator, form, robustness, and fixture tests |
| `619a7ee` | phase1(1.2a): bound display-list decode allocation and pin golden hash tests |
| `190fca5` | phase1(1.2a): expand interpreter coverage, clip/cm, colour and malformed tests |
| (this report) | docs(phase1): WP-1.2a engineer report |

## FILES

- `dl/dl.blood`, `dl/dl_tests.blood`
- `interp/interp.blood`, `interp/interp_tests.blood`
- `docs/phase1/reports/wp-1.2a-engineer.md` (this report)

No other files added/modified; `tools/fixtures`, `tests/fixtures`, `doc/`,
`filters/`, `content/`, `package.blood`, `main.blood`, `blood-lint.json`
untouched; no out-of-scope dirs.

## EVIDENCE

```
$ blood check
ok: check
$ blood lint
ok: 0 lint findings
$ blood test
ok listed=0 picked=85 executed=85 passed=85 failed=0 skipped=0 refused=0
$ blood test --list | grep -c '^heme.dl\.'       -> 8
$ blood test --list | grep -c '^heme.interp\.'   -> 19
$ git ls-files '*.pdf' | wc -l                    -> 20 (all fixtures; untouched)
$ grep -c 'Dep {' package.blood                   -> 6
$ cat blood-lint.json                             -> {"allow": ["unwired_export"]}
for p in raster fonts images patterns page view tests/golden; do test -e ...   -> nothing
grep -n '/\*' dl/... interp/... ; grep -n 'let mut' ... ; grep -n '::' ...      -> nothing
```

Golden serialization (interp fixed 1.2a-only stream `q 2 0 0 2 10 20 cm 1 0 0 rg
0 0 5 5 re f 0 1 0 RG 2 w 0 0 m 10 10 l S Q`): blake3 =
`f74cb95d3f8259bdd50066b0d1e9099ed99515644460ab3bdfd20e3f799a918d`,
encoded length 358 bytes, pinned in `interp_tests.blood`.

Fixture spot-check summaries (op counts / counters / blake3 of encode):
```
paths-basic   len=39 sk=0 un=0 mal=0 rect=8 fill=5 stroke=2 fs=4 clip=0 close=6
  blake3 75e2a874b2a5ef6937e303ce728c3cdf942505a5725f8eb6147e8241467f1c65
clips         len=41 sk=6 un=0 mal=0 save=7 rest=7 rect=14 fill=5 clip=7
  blake3 c5d626be0c125483bcb1cd40b6bdd816222e1f71f1a29ab50dcfb613084abfb9
colour-alpha  len=25 sk=0 un=0 mal=0 save=3 rest=3 rect=8 fill=8 stroke=1
  blake3 8b4f75c961f9ac376e0a469f0715f549c3dd2434035be300485699be8be23b4f
forms-xobject len=26 sk=0 un=0 mal=0 save=6 rest=6 rect=7 fill=4 clip=3
  blake3 0ba5d80d52eb51a3ed7966674b9af4bebef56baec0fd640534a99d9c3e1095fc
```
(`clips` skips are its 5 text ops + 1 image `Do`; `colour-alpha` has 3 half-alpha
fills and 3 red fills including the naive-CMYK one; determinism asserted by
interpreting `paths-basic` twice and comparing encoded bytes.)

## QUESTIONS / DEFECT REPORT (no out-of-scope fix made)

- **WP 1.1c fixture defect found — `page-boxes-robust` page 3 fails content
  tokenization under P1-R20.** The page-3 content stream ends with
  `...\n% trailing comment with newline` with **no trailing newline** (the
  generator's last array line is `b"% trailing comment with newline"` joined by
  `b"\n"`, so the comment reaches EOF without CR/LF). P1-R20 keeps
  `content.tokenize` strict: `.UnterminatedComment` at EOF. Consequently
  `interpret_page(doc, 2)` fails `.Content { err: .UnterminatedComment { .. } }`
  and page 3's BDC/EMC/unknown-operator content is never interpreted. Minimal
  fix would be one trailing `\n` on that line in `tools/fixtures/gen.py` +
  regenerate/commit fixtures (not done this round per "do not touch
  tools/fixtures/tests/fixtures; report a real bug instead"). Page 3 unknown
  operators are covered by synthetic interpreter tests; `page-boxes-robust`
  pages 1–2 are spot-checked in `interp_tests.blood` (media/crop/rotate metadata
  and 3 fills each). Flagged as a WP 1.1c fixture bug / follow-up.
- **Form `/Group` policy:** forms carrying `/Group /Transparency` increment
  `skipped_ops` (groups are WP 1.7a) but their content is still interpreted
  without isolation; 1.7a will replace this with group ops. Flagged for the
  coordinator if forms with `/Group` should instead be skipped entirely until
  1.7a.
- **Form path policy:** forms execute with a fresh path; an open parent path at
  `Do` is ended (`EndPath`) and discarded, and residual form path ops are ended
  before `Restore` (PDF files in scope never `Do` with an open path). Documented
  in code; alternative is carrying the path through forms.
- **Path transform policy for mid-path `cm`:** points are mapped into the path
  user space frozen at path start via `inv(path_ctm) * ctm`; singular inverse
  clears the path and counts `malformed_ops`. Strokes expand in path user space
  before applying `ctm` (exact for non-uniform/shear when rasterizer follows
  the documented order).
- **`MAX_DL_OPS` lowered to 262_144** (from an initial 1M draft) to bound decode
  allocation amplification; decode additionally rejects `op_count > remaining
  bytes` before reserving. Corpus densest known page is ~18k ops, so 4×+ headroom.

## VERIFIER NOTES

- `DisplayList` fields `version`, `ops`, `media`, `crop`, `rotate`,
  `skipped_ops`, `unknown_ops`, `malformed_ops` are public; `Op` and all payload
  structs/enums derive `Copy, Eq, Show`; `dl.serialize` is an alias of
  `dl.encode`. DL golden bytes and sha256 are pinned in `dl/dl_tests.blood`
  (592 bytes, hex literal; sha256 in the test doc comment).
- Operator handling table (for mapping tests): implemented = q Q cm, m l c v y
  re h, f F f* B B* b b* S s n, W W*, g G rg RG k K, cs CS sc scn SC SCN, w J j
  M, gs, Do; skipped-counted = text ops (17), inline image token, sh, d; ignored
  = BMC/BDC/EMC/MP/DP, ri, i, BX, EX, d0, d1; unknown = unknown_ops.
- `G`/`K` explicit tests (P1-R24) are in the colour test (`0.75 G` grey stroke,
  `0 1 0 0 K` magenta stroke; CMYK `0 1 1 0 k` red asserted). DeviceCMYK naive
  conversion P1-R23 asserted in unit tests and `colour-alpha` fixture spot-check.
- Fixture `colour-alpha`/`clips`/`paths-basic`/`forms-xobject` are read from
  `tests/fixtures/synthetic/*.pdf` in `interp_tests.blood` using
  `provide { std.sys.SystemFs }` + `std.sys.Fs.read_regular_bounded`; tests
  assume repo-root working directory (standard for `blood test`).
- No glyph-run/text emission types exist in `interp` (text operators only skip
  and count); no image/pattern/raster types; no CLI changes.
- File count: current tracked tree before this report is 96 files
  (`ec3eef9` already contained the two `dl` files; this WP added exactly
  `dl/dl.blood`, `dl/dl_tests.blood`, `interp/interp.blood`,
  `interp/interp_tests.blood` relative to `028bde7`, plus this report). The
  "previous 90 + 4 + report = 95" in acceptance row W1.2a-20 appears stale
  because of intervening `docs/phase1/VERIFICATION.md`/coordinator commits.

## NEXT

WP 1.2b (text state: BT/ET/Tf/Tm/Td/TD/T*/TL/Tc/Tw/Tz/Ts/Tr/Tj/TJ/'/") —
extends `dl` with additive text-glyph-run op (reserved tag 16) and `interp`
text state, consuming the skipped text operators and Type 3/simple fonts later.
