# Phase 1 verification — Heme PDF core

Tester: application-tester · Verification date: 2026-12-31 (UTC) · Pins verified: `9cf2624` (WP-1.1a; archive `out/archive/9cf2624`, 38 files == tree), `0a5c5f4` (WP-1.1b; archive `out/archive/0a5c5f4`, 44 files == tree), `028bde7` (WP-1.1c; archive `out/archive/028bde7`, 90 files == tree); pristine `git archive` copies
Status: **WP-1.1a PASS @ 9cf2624; WP-1.1b PASS @ 0a5c5f4; WP-1.1c PASS @ 028bde7** (open P0/P1 = 0; open P2 = 0 — V-1 closed by P1-R19 + test `182e7ce`; `check_fixtures.py` end-to-end PENDING (WP 1.8))
Environment: `env: cpu=Intel(R) Core(TM) i7-8700K CPU @ 3.70GHz nproc=12 ram_gb=15.3 kernel=7.4.0-5-cachyos governor=powersave blood=blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a) poppler=pdftoppm version 26.12.0 commit=a66bb40d3bf878fb0af595c8a824092148e29a28 date=2026-12-31T21:57:53Z display=wayland=none x11=none session=unknown` — `tools/env_note.sh` was run on the live repo at docs-only commit `a66bb40`; `git diff --name-status 9cf2624..a66bb40` shows only the two round-2 brief files added, no code change. Verified pin is `9cf2624`.
Independence: every command below was re-run by the tester from the archive root with its own build of the binary; the engineer report (`docs/phase1/reports/wp-1.1a-engineer.md`, coordinator-composed) was compared, never accepted as evidence. The live tree was not used for verification (it held an untracked `content/` WIP from the parallel WP 1.1b session, ignored).
Privacy: no private corpus file was opened, named, or copied; labels/numbers only.

## WP-1.1a verification — commit 9cf2624 — verdict: PASS

Scope: `doc` + `filters` + package skeleton (WP 1.1a DoD + rulings P1-R1, P1-R2, P1-R4, P1-R8, P1-R11, P1-R13..P1-R18). Archive check: `find . -type f` at extraction = 38 files; 0 `*.pdf` tracked at pin (`git ls-tree -r --name-only 9cf2624`). Verification artifacts were written only under the archive's `out/` (not tracked).

### Headline gate outputs (tester re-run, archive root)

```
$ blood pkg lock
pkg: 16 verified dependencies
  ui: ffi (13 c_sources, 20 libs)
  ui.app: ffi (0 c_sources, 0 libs)
exit=0
$ sha256sum package.lock   # before and after blood pkg lock
c0f8203465d08c1044b8f4b8e344ea2ced6da8ed54c95ec568905bfab3108aa2  package.lock
c0f8203465d08c1044b8f4b8e344ea2ced6da8ed54c95ec568905bfab3108aa2  package.lock
$ blood check
ok: check
$ blood lint
ok: 0 lint findings
$ blood test --list
query-v2 test scope=workspace
heme.doc.doc assembles decoded page contents (depth 0, Direct)
... (34 titles: 11 heme.doc.*, 22 heme.filters.*, 1 heme.usage.*)
ok listed=34 picked=34 executed=0 passed=0 failed=0 skipped=0 refused=0
$ blood test
note: test verdict cache disabled for .: native link inputs could not be proved
ok listed=0 picked=34 executed=34 passed=34 failed=0 skipped=0 refused=0
$ blood build heme.main -o out/heme
ok: built heme.main -> out/heme
$ ./out/heme; echo stub_exit=$?
usage: heme <render|info> ... (CLI lands in WP 1.8)
stub_exit=2
```

### Per-row results

| Check id | Result | Observed |
|---|---|---|
| W1.1a-01 | PASS | `package.blood` at root: `name: "heme"`, `entry: "heme.main"`, `caps: [.Fs, .Stdio]`, `grep -c 'Dep {'` = 6 (pdf, svg, image, text.font, ui with `allow_ffi: true` + `allow_callbacks: ["blood_ui_live_relayout_cb"]`, ui.app with `allow_ffi: true`), all `source: .Blood`, no Grant/motion/extra dep |
| W1.1a-02 | PASS | `package.lock` committed (16 LockedDep entries); `blood pkg lock` exit 0 → `pkg: 16 verified dependencies`; sha256 unchanged before/after; 6 direct deps resolve to 16 lock entries (plan erratum, see ACCEPTANCE WP-1.1a notes) |
| W1.1a-03 | PASS | `main.blood` has `pub fn main() -> u8 needs { std.sys.Stdio }`; build `ok: built heme.main -> out/heme`; stub exit 2; 52 bytes on stderr (usage line quoted in the headline output above), 0 on stdout; no argument dispatch |
| W1.1a-04 | PASS | `find . -name package.blood` → only `./package.blood`; `find . -name workspace.blood` → empty; no nested package |
| W1.1a-05 | PASS | `doc/doc.blood` + `doc/doc_tests.blood` (`namespace heme.doc`); `filters/filters.blood`, `filters/predictors.blood`, `filters/inline.blood`, `filters/filters_tests.blood` (all `namespace heme.filters`); sentence-style test titles |
| W1.1a-06 | PASS | `blood check` → `ok: check`, exit 0 |
| W1.1a-07 | PASS | `blood lint` → `ok: 0 lint findings`, exit 0; `blood-lint.json` allows exactly `["unwired_export"]` (R13, narrow allowance) |
| W1.1a-08 | PASS | `--list` 34 tests (`heme.doc.` 11, `heme.filters.` 22, `heme.usage.` 1); `blood test` exit 0, `picked=34 executed=34 passed=34 failed=0 skipped=0 refused=0` |
| W1.1a-09 | PASS | `Document.page_count`, `Document.pages`, `Document.page_box`, `Document.page_rotate`, `Document.page_content` present; test asserts page count 5 and entries index/obj_num; plan grep used `fn pages` (actual methods are `pub fn Document.<name>`; see erratum) |
| W1.1a-10 | PASS | 3-level tree (root obj 2 → node obj 3 → leaf obj 8); inherited MediaBox/CropBox/Rotate/Resources asserted, incl. leaf page 4 inheriting boxes/rotate/resources; Rotate suite 90→90, 450→90, 180→180, 0→0, −90→270 and independent probe 360→0, 45→90 (R14); CropBox default = MediaBox and explicit CropBox returned as-is (R15); V-1 note on reversed-order boxes |
| W1.1a-11 | PASS | single Flate stream decodes to `BT /F1 12 Tf ET\n`; `/Contents [12 0 R 13 0 R]` → `0 0 m\n\n10 10 l S\n` (one `\n` separator between streams, R16); absent Contents → 0 bytes; `MAX_CONTENT_BYTES = 134_217_728` cumulative checks present (doc/doc.blood:548-598) |
| W1.1a-12 | PASS | classic xref table PDF and xref stream + `/ObjStm` PDF both resolve page count/box/rotate/resources/content; `/Prev` delegated to `pdf.parse_doc` (dependency handles `/Prev`); independent incremental-update probe (new xref + `/Prev`) → `page_count() == 2`; no Heme-level `/Prev` unit test (note) |
| W1.1a-13 | PASS | `resource_lookup` + six helpers (`resource_font/xobject/extgstate/colorspace/pattern/shading`); test hits F1/F2/Im0/GS0/CS0/P0/Sh0, misses → `.None`, inherited resources on page 4 (`resource_font(4, "F1")`), bad `/Resources` → `.InvalidResource` |
| W1.1a-14 | PASS | Flate content decodes through `page_content`/`stream_decode` (obj 9 → `BT /F1 12 Tf ET\n`; obj 13 Flate+Predictor 12 → `10 10 l S\n`); simple Flate/ASCIIHex chains delegate to `pdf.decode_stream_with_dict`; local `decode_flate` is a Stage used by `decode_chain` for mixed chains (note) |
| W1.1a-15 | PASS | ASCIIHex: even/odd/whitespace/EOF-terminated/empty/`>` vectors; odd nibble padded low 0 (`41 4>` → `0x41 0x40`); `4G>` → `.BadHexDigit`; limit → `.LimitExceeded` |
| W1.1a-16 | PASS | ASCII85: groups, `z`, partial finals 2/3/4 bytes, whitespace, trailing bytes after `~>` ignored; missing `~>` → `.MissingEod`; bad char / group-of-1 final / `z` mid-group / bare `~` → `.BadAscii85`; limit → `.LimitExceeded` |
| W1.1a-17 | PASS | RunLength literal (0–127), repeat (129–255), EOD 128, empty vectors; truncation / missing EOD / limit overflow → specific error variants |
| W1.1a-18 | PASS | LZW known text vectors (with and without clear) → `TOBEORNOTTOBEORTOBEORNOT`; 600-byte EC1 and EC0 vectors both decode exactly; EC0 decoded with EarlyChange=1 → `.BadLzw` (flags genuinely distinguish width transitions); garbage/truncated/limit tests |
| W1.1a-19 | PASS | DCT bridge `decode_dct` on fixed 2×2 baseline JPEG → width/height 2, 16 RGBA bytes, red sample >200 / g,b <60, alpha 255; scale 3 → `.DctScale`; malformed/`abc` → `.Dct`; calls `image.jpeg_decode` |
| W1.1a-20 | PASS | PNG predictors 10/11/12/13/14 vectors and 15 mixed-row-filter vector all decode to the same expected bytes; multi-byte Sub (colors 3, bpp 3) tested; rejects predictor 9, colors 0, bpc 3, columns 0, bad row data, filter byte 5, limit overflow |
| W1.1a-21 | PASS | TIFF predictor 2: colors 3 / columns 2 two rows and colors 1 / columns 5 exact byte vectors; bpc 4 → `.BadPredictorParams` |
| W1.1a-22 | PASS | `scan_inline_image` returns payload range + `next_pos`; payload containing literal `EI EI \x01\x02` is not cut early (`payload_end = payload_start + 8`); CRLF separator handled; missing `EI` / `EIX` → `.BadInline`; `scan_inline_image_known_length` exact size, wrong size → `.BadInline` (R18) |
| W1.1a-23 | PASS | truncated stream, malformed xref, empty/garbage/truncated PDF tests assert `.Pdf`, `.MissingMediaBox`, `.InvalidBox`, `.InvalidContents`, `.InvalidResource`, `.NotAStream`, `.InvalidArray`, `.PageOutOfRange`; 8 `try/catch` helpers in doc tests + 10 in filter tests; suite completes 34/34 (a trap would abort); code review: bounds checks and short-circuit logical operators on untrusted bytes, no unchecked index on untrusted input, typed `fails` enums |
| W1.1a-24 | PASS | out-of-scope paths (`tools/fixtures`, `tests/fixtures`, `tools/check_fixtures.py`, `tests/golden`, `content`, `interp`, `dl`, `fonts`, `images`, `patterns`, `raster`, `page`, `view`) all absent; archive has 38 files = pre-existing 26 (`docs/phase1/ACCEPTANCE.md` from `b051c51` included) + 12 WP-1.1a files (`package.blood`, `package.lock`, `main.blood`, `main_tests.blood`, `blood-lint.json`, doc 2, filters 4, report 1); no PDFs/binaries/scratch/`__pycache__`; `main.blood` stub only |
| W1.1a-25 | PASS | `grep '/\*'`, `'let mut'`, `'::'` → 0 hits across package/doc/filters sources and tests; `blood check`/`lint` clean; code review: owned `Vec<u8>` bytes in `Document`, `[u8]` for PDF bytes, no `String`/`as`, typed `fails` enums, no silent failures |

### Defects / findings

- **V-1 — P2 — check W1.1a-10 (ruling R17 wording) — reversed-order page boxes normalize instead of failing `InvalidBox`.** Evidence from an independent probe on an archive copy (`doc/probe_tests.blood` in tester scratch, not committed): MediaBox `[300 400 0 0]` → `Rect { x0: 0.0, y0: 0.0, x1: 300.0, y1: 400.0 }`; CropBox `[200 300 50 100]` → `Rect { x0: 50.0, y0: 100.0, x1: 200.0, y1: 300.0 }`; degenerate `[10 10 10 10]` → `.InvalidBox` (asserted in the committed suite). `parse_rect` normalizes via `std.num.min`/`max` then rejects only zero-area boxes (doc/doc.blood:638-644). No trap/crash; PDF rectangle normalization is spec-consistent, but R17 as written ("degenerate/reversed-normalizing boxes → `InvalidBox`") can be read as requiring reversed-order boxes to fail. **What would close:** coordinator confirms normalization is intended and clarifies the R17 wording, or engineer makes reversed-order boxes fail `.InvalidBox` with a test. Non-blocking (no P0/P1 impact; WP 1.1a verdict PASS).

Open counts at `9cf2624`: P0 = 0, P1 = 0, P2 = 1 (V-1).

### Substance review

Assertions are real, not vacuous: tests compare exact byte vectors and numeric values (page boxes, rotates, decoded content bytes, predictor outputs, LZW 600-byte sequence, JPEG RGBA sample, inline payload ranges) and assert specific error variants through `try … catch` helpers (`attempt_*`) rather than bare `is_err`. The LZW suite genuinely distinguishes EarlyChange: two distinct 600-byte encodings decode under EC1 and EC0 respectively, and the EC0 vector fails `.BadLzw` under EC1; the text vectors cover clear and no-clear streams. The inline scanner test really embeds literal `EI` bytes (`EI EI \x01\x02`) in the payload and asserts the payload is not cut early; the known-length and heuristic variants both have tests and match R18. Robustness tests cover truncated PDFs, malformed xref, bad stream length, degenerate/missing boxes, bad Contents/Resources and every filter/predictor failure path; `blood test` completes 34/34, so no path traps, and manual review found no unchecked indexing or unchecked arithmetic on untrusted input (all slices/indices are guarded or loop-bounded; `&&`/`||` short-circuit is used in guards). Independent probes beyond the suite confirmed R14 (`360→0`, `45→90`) and `/Prev` incremental updates (`page_count == 2`, delegated to `pdf.parse_doc`). Notes, not defects: the suite does not test rotate `360`/`45` or a Heme-level `/Prev` incremental PDF (both verified by probe; `pdf` has its own `/Prev` tests); R16's over-limit content array is code-inspected (limit checks present) but not exercised; `filters/` is split across `filters.blood`/`predictors.blood`/`inline.blood` in the same `heme.filters` namespace (compliant with P1-R2; the plan's "exactly four files" wording was too narrow); a local `decode_flate` stage exists inside `decode_chain` while direct Flate/ASCIIHex chains still delegate to `pdf` (not a duplicate decode path).


## WP-1.1b verification — commit 0a5c5f4 — verdict: PASS

Pin: `0a5c5f42489875f08bf22593d73eada9b7fa9e56` · Archive: `out/archive/0a5c5f4` (44 files == `git ls-tree -r --name-only 0a5c5f4`; extracted before any build; pristine `git archive` copy)
Scope: `content` tokenizer + operator table (WP 1.1b DoD; rulings P1-R2, P1-R8, P1-R11, P1-R18, P1-R20). WP-1.1a status carried forward: `git diff --stat 9cf2624..0a5c5f4 -- doc filters main.blood package.blood package.lock blood-lint.json` shows only `doc/doc_tests.blood` (+30 lines, the P1-R19 addendum `182e7ce`); production `doc`/`filters`/manifest/main unchanged, so **WP-1.1a stays PASS** at `9cf2624`. The addendum test `doc normalizes reversed corner order rectangles` (`doc/doc_tests.blood:625`) passes (`blood test -k reversed` → 1/1), closing V-1 (P1-R19).
Environment: `env: cpu=Intel(R) Core(TM) i7-8700K CPU @ 3.70GHz nproc=12 ram_gb=15.3 kernel=7.4.0-5-cachyos governor=powersave blood=blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a) poppler=pdftoppm version 26.12.0 commit=51954dfa8ecc2ecd24d5f1005b86e64cd0a23954 date=2026-12-31T22:09:47Z display=wayland=none x11=none session=unknown` — `tools/env_note.sh` was run on the live repo at docs-only commit `51954df`; verified pin is `0a5c5f4` (r3 briefs commit `51954df` is docs-only on top of `0a5c5f4`).
Independence: all commands re-run by the tester from the archive root with its own build; engineer report claims compared, never accepted. Live tree not used (parallel WP 1.1c WIP ignored).
Privacy: no private corpus file opened, named, or copied; labels/numbers only.

### Headline gate outputs (tester re-run, archive root)

```
$ blood check
ok: check
$ blood lint
ok: 0 lint findings
$ cat blood-lint.json
{
  "allow": ["unwired_export"]
}
$ blood test --list
... (58 titles: 23 heme.content.*, 12 heme.doc.*, 22 heme.filters.*, 1 heme.usage.*)
ok listed=58 picked=58 executed=0 passed=0 failed=0 skipped=0 refused=0
$ blood test
note: test verdict cache disabled for .: native link inputs could not be proved
ok listed=0 picked=58 executed=58 passed=58 failed=0 skipped=0 refused=0
$ blood build heme.main -o out/heme
ok: built heme.main -> out/heme
$ ./out/heme; echo exit=$?
usage: heme <render|info> ... (CLI lands in WP 1.8)
exit=2
$ blood test -k reversed
note: test verdict cache disabled for .: native link inputs could not be proved
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0
```

### Per-row results

| Check id | Result | Observed |
|---|---|---|
| W1.1b-01 | PASS | `content/content.blood` + `content/content_tests.blood` both `namespace heme.content`; `find . -name package.blood` → only `./package.blood`; no nested package |
| W1.1b-02 | PASS | `blood check` → `ok: check`, exit 0 with content module present |
| W1.1b-03 | PASS | `blood lint` → `ok: 0 lint findings`, exit 0; `blood-lint.json` `allow` exactly `["unwired_export"]` (P1-R13) |
| W1.1b-04 | PASS | 58 tests listed (`heme.content` 23, `heme.doc` 12 incl. the P1-R19 addendum, `heme.filters` 22, `heme.usage` 1); `blood test` exit 0 `picked=58 executed=58 passed=58 failed=0 skipped=0 refused=0` |
| W1.1b-05 | PASS | Numbers: ints `0 -0 +7 42 -17 i64::MAX i64::MIN`, reals `3.5 -0.25 .5 -.5 3. +.5` exact; names `/Foo#20Bar`, `/A#23B`, `/`, `/Pair#41#42`, `/A#2FB`, `/X#FF` decoded, bad `#` escapes → `.BadNameEscape`; `true`/`false`/`null` token tests; `%` comments LF/CRLF/CR + EOF → `.UnterminatedComment` (R20); empty/whitespace stream → 0 tokens |
| W1.1b-06 | PASS | Literal strings: all escapes `\n \r \t \b \f \( \) \\` exact; octal `\101\12\0\377` → `A\x0a\x00\xff`; `\1019` → `A9`; unknown `\q` → `q`; LF and CRLF line continuation; raw CR/CRLF/LF → LF; nested `(a(b)c)` and `((x))`; unterminated `(abc`, `(abc\` → `.UnterminatedString` (octal >255 masking present in code via `& 255`, see notes) |
| W1.1b-07 | PASS | Hex strings `<48656c6c6f>`, spaced `<4 8 6 5 6c 6 c 6 f>`, odd `<414>` → `41 40`, `<abc>` → `ab c0`, empty `<>`; `<abc` → `.UnterminatedHexString`; `<4G>` / `< 4 G >` → `.BadHexString` |
| W1.1b-08 | PASS | Nested `<< /A [1 << /B [true] >> 2] >>` tokenizes to 13 tokens with exact DictStart/DictEnd/ArrayStart/ArrayEnd positions and values; container test covers dict/array/bool/null/name/string/int/real at expected indices |
| W1.1b-09 | PASS | `content tokenizes every tier one operator in order`: 73 `OperatorId`s (all Tier-1 operators of PLAN §4.1: q Q cm m l c v y re h f F f* B B* b b* S s n W W*; g G rg RG k K cs CS scn SC SCN; gs Do sh; BT ET Tf Tm Td TD T* TL Tc Tw Tz Ts Tr Tj TJ ' "; d0 d1; BDC EMC; BI/ID/EI, plus BMC/MP/DP and skip ops) built into a stream with a BI/ID/EI inline image; token sequence matches expected ids in order, inline token at the recorded index, 0 unknown tokens |
| W1.1b-10 | PASS | Operator table test loops all 73 ids: `operator_id(operator_name(id)) == id`, `operator_class(id) != .Unknown`, `classify_operator(name) == class`; class assertions for GraphicsState/Path/Color/Text/Type3/XObject/Shading/MarkedContent/InlineImage/Skip; `zz` → `.None`/`.Unknown`; BI/ID/EI mapped; `'` and `"` spellings asserted |
| W1.1b-11 | PASS | Inline images: known-length (`/L 7`) with payload `x EI Q!` containing literal ` EI ` bytes kept intact (`has_length`, payload/start/end/params 6 exact, token span BI..EI); heuristic raw strip (`has_length=false`, payload `\x00`); stencil payload `EI\x00\xff`; payload ` EI \x01\x02` (embedded space-EI-space with invalid continuation) skipped; `/Length 0` + nested `/DP << /Predictor 15 /Colors 3 >>` dict param, zero payload; `/L -1` and `/L /N` → `.BadInlineImage` (R20); payload owned `Vec<u8>` |
| W1.1b-12 | PASS | Unknown operators: `1 0 0 1 0 0 cm zz 1 0 obj q /Name 99 word` → `count_unknown_operators == 3`, 3 flagged tokens, unknown names `zz`, `obj`, `word`, known `cm`/`q` still emitted, remaining ints/name tokenized; glued `qQ` → 1 unknown token; no error |
| W1.1b-13 | PASS | Malformed: `(abc`, `(abc\` → `.UnterminatedString`; `<abc` → `.UnterminatedHexString`; `% trailing comment`, `1 2 %comment` → `.UnterminatedComment`; `1.2.3`/`12a`/`--5`/`.`/`+`/`1-2` → `.BadNumber`; overflow/long numbers → `.NumberOverflow`/`.NumberTooLong`; inline failures → `.BadInlineImage` / `.Scan`; `\x01`, `\xff` → `.UnexpectedByte`; `{ }`, `>`, `)` → `.UnexpectedDelimiter`; all asserted via `tokenize_err` specific variants; suite completes 58/58 (no trap) |
| W1.1b-14 | PASS | Limits: `MAX_NUMBER_CHARS=64` (65 digits → `.NumberTooLong`), `MAX_NAME_BYTES=1_048_576` (1 MiB+ name → `.TokenTooLarge`), `MAX_INLINE_PARAMS=128` (129 pairs → `.TokenTooLarge`), `MAX_INLINE_DEPTH=16` (20 nested `[` → `.InlineNesting`); `MAX_STRING_BYTES`, `MAX_INLINE_BYTES`, `MAX_INLINE_ARRAY`, `MAX_TOKENS` enforced in code and checked bounds; no unbounded alloc/trap observed |
| W1.1b-15 | PASS | Offsets: token spans asserted for `1 2.5 /Nm (hi) [true] q` (`(0,1) (2,5) (6,9) (10,14) (15,16) (16,20) (20,21) (22,23)`); escaped string `(a\nb)` span `(0,6)`; iterator `position()` = 4 after `q   ` and `data.len()` at EOF; inline token/payload offsets asserted in all inline tests |
| W1.1b-16 | PASS | Scope fence: no `interp/`, `dl/`, `raster/`, `fonts/`, `images/`, `patterns/`, `page/`, `view/`, `tools/fixtures`, `tests/fixtures`, `tests/golden`; `Dep {` count 6; `main.blood` usage stub unchanged; archive 44 files = tree at pin (previous 38 + content 2 + report 1 + round-2 briefs 2 + coordinator VERIFICATION 1); no PDFs/binaries/scratch |
| W1.1b-17 | PASS | `grep '/\*'`, `'let mut'`, `'::'` in content files → 0 hits; `blood check`/`lint` clean; code review: owned `Vec<u8>` payload/token data, `[u8]` input, typed `fails` Error enum, no `String`/`as`, no silent failures, sentence-style test titles |

### Defects / findings

No new defects (V-2+ not opened). **V-1 CLOSED** at `0a5c5f4`: P1-R19 clarified reversed-order rectangles normalize via min/max; commit `182e7ce` pins it in `doc/doc_tests.blood` test `doc normalizes reversed corner order rectangles` (reversed MediaBox `[300 400 0 0]` → `Rect 0,0,300,400`; reversed CropBox `[200 150 100 50]` → `Rect 100,50,200,150`), test passes. Open counts at `0a5c5f4`: P0 = 0, P1 = 0, P2 = 0.

### Substance review

Assertions are real and specific: exact token sequences, numeric values, decoded string bytes, token offset tuples, inline payload bytes/offsets/param key-value pairs, and error variants through a single `tokenize_err` helper (no silent catches). The operator round-trip is table-driven over all 73 `OperatorId`s — every Tier-1 operator in PLAN §4.1 is emitted, tokenized, and compared in order with an inline image inserted at the `BI` position; canonical spellings were cross-checked against the PDF operator list in code (`'`/`"`/`T*`/`f*`/`W*`/`d0`/`d1` etc. present). Inline images genuinely test the distinction between paths: known-length `/L 7` with payload containing literal ` EI ` bytes, `/Length 0` with nested dict params, heuristic raw strip, literal `EI` bytes at payload start, and an embedded ` EI ` with invalid continuation; payloads are owned copies and `/L`/`/Length` reject negative/non-int values (R20). Unknown operators are recorded tokens (`unknown = true`, `.Operator(.Unknown(bytes))`) and counted via `count_unknown_operators`, with the following stream tokenized normally. Malformed inputs cover unterminated literal/hex/comment, strict numbers, garbage bytes, unexpected delimiters, and malformed inline dictionaries with specific variants; nesting/param/name/number limits are exercised and the code bounds all allocations and indices (checked arithmetic, guarded slices). Minor observations (not defects, no impact at 1.1b): octal `\ddd` > 255 masking (R20) is implemented (`& 255`) but only `\377` is in the suite; `MAX_STRING_BYTES`, `MAX_INLINE_BYTES`, `MAX_INLINE_ARRAY` and `MAX_TOKENS` are enforced in code but not boundary-tested (`MAX_TOKENS` per R20); `UnclosedArray`/`UnclosedDict` are reachable at EOF but the malformed-inline tests assert `.BadInlineImage`/`.Scan` instead; `MAX_INLINE_PARAMS=128` effectively caps at 127 pairs because the loop-top check runs before reading `ID` (conservative off-by-one; docs say 128); and the operator round-trip drives spelling from `operator_name`, so spelling errors would rely on code review (none found) — the table test adds the independent `'`/`"` assertions.


## WP-1.1c verification — commit 028bde7 — verdict: PASS

Pin: `028bde7bcdbb68c51a9d4f872e1840d91e77a0c3` · Archive: `out/archive/028bde7` (90 files == `git ls-tree -r --name-only 028bde7`; extracted before any build; pristine `git archive` copy)
Scope: `tools/fixtures/gen.py` + committed `tests/fixtures/synthetic/*.pdf` + `expected/*.json` + `tests/fixtures/MANIFEST.sha256` + `tools/check_fixtures.py` (WP 1.1c DoD; rulings P1-R9, P1-R21, P1-R22, P1-R23, P1-R24). Rulings recorded as expected: **R22** 20 fixtures span **142** pages (17×1 + 2 + 3 + 120; plan's "133" was a tester arithmetic slip, corrected in ACCEPTANCE), `images-inline` `/P 15` + `/Predictor 15` accepted; **R23** DeviceCMYK naive subtractive (`0 1 1 0 k` → `[255,0,0] ±4`; Poppler ICC output is a reference difference only); **R24** `colour-alpha` unchanged (no `G`/`K` stroke probe; `G`/`K` coverage belongs to WP 1.2a interpreter tests). `check_fixtures.py` end-to-end against `heme render` is **PENDING (WP 1.8)** — not a FAIL; static review + `--help`/compile are runnable now.
Environment: `env: cpu=Intel(R) Core(TM) i7-8700K CPU @ 3.70GHz nproc=12 ram_gb=15.3 kernel=7.4.0-5-cachyos governor=powersave blood=blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a) poppler=pdftoppm version 26.12.0 commit=08cf76ffda4df9efa3ee2fd5522a47e639d75b92 date=2026-12-31T22:34:46Z display=wayland=none x11=none session=unknown` — `tools/env_note.sh` was run on the live repo at docs-only commit `08cf76f`; verified pin is `028bde7` (`2140f66` rulings and `8887087` .gitignore are docs commits above the pin; note the `__pycache__/`/`*.pyc` ignore guard lands in `8887087`, after the pin).
Independence: every command re-run by the tester from the archive root; own static stdlib PDF/content probe (parser + Flate/ASCIIHex/ASCII85/RunLength/LZW + PNG/TIFF predictor decoder, kept in tester scratch, never imported from the repo) used for the feature rows; own analytic recomputation for probe values. The engineer's scratch Poppler-wrapper run (528/530 checks, 2 CMYK deviations) was read but not accepted as evidence. Live tree not used.
Privacy: no private corpus file opened, named, or copied; labels/numbers only.

### Headline gate outputs (tester re-run, archive root)

```
$ blood check            → ok: check
$ blood lint             → ok: 0 lint findings
$ blood test             → ok listed=0 picked=58 executed=58 passed=58 failed=0 skipped=0 refused=0
$ python3 -m py_compile tools/fixtures/gen.py tools/check_fixtures.py   → exit 0
$ python3 tools/fixtures/gen.py --check
gen: check ok (41 files byte-identical)        exit 0
$ sha256 of tests/fixtures before/after --check → identical (unchanged=0; no repo writes)
$ scratch copy: rm -rf tests/fixtures; python3 tools/fixtures/gen.py --force   → exit 0
$ scratch copy: rm -rf tests/fixtures; python3 tools/fixtures/gen.py           → exit 0
committed vs regen1: IDENTICAL1 (41 files, incl. MANIFEST.sha256)
regen1 vs regen2: IDENTICAL2 (41 files)
$ tamper negative path (append 1 byte to paths-basic.pdf); gen.py --check
gen: DIFF tests/fixtures/synthetic/paths-basic.pdf (generated 904 bytes, committed 905 bytes)
gen: check FAILED (1 differences)              exit 1
$ restored tree: gen.py --check → gen: check ok (41 files byte-identical), exit 0
$ python3 tools/check_fixtures.py --help
usage: check_fixtures.py [-h] --heme HEME [--dpi DPI] [--fixtures FIXTURES] [--goldens GOLDENS]
  --heme (required), --dpi default 72,144, --fixtures default tests/fixtures/synthetic, --goldens default tests/golden
$ python3 tools/check_fixtures.py --heme /nonexistent/heme
check_fixtures: heme binary not found or not executable: /nonexistent/heme    exit 2
$ (cd tests/fixtures && sha256sum -c MANIFEST.sha256)  → 40 lines, all OK, exit 0
$ manifest set vs files: listed=40 actual=40 missing=[] extra=[]
$ pdfinfo across 20 PDFs: total_pages=142 (patterns-tiling 2, page-boxes-robust 3, scroll-120p 120, others 1)
  sizes: default 200x150 pt; page-boxes-robust 300x200 with CropBox [20 30 200 150] → 180x120, page 2 Rotate 90 → 150x200, page 3 200x150; scroll-120p 200x280 pt
$ pdffonts: text-type3 Type 3; text-truetype-simple TrueType; text-cid CID TrueType ×2 (Identity-H); text-cff Type 1C
$ pdfimages -list: images-flate-rgb 8x8 rgb + 8x1 gray; images-1bit 16x16 stencil ×2 + 13x4 1-bit gray; images-dct 64x64 jpeg; images-inline 4 inline images (16x1 rgb, 3x1 rgb, 16x16 stencil, 4x1 rgb)
$ static probe: 130 feature checks (129 pass; 1 expected miss: `G` absent from colour-alpha per R24); 42/42 analytic probe spot-checks; 20 JSONs, 442 probes all within bounds and >=2 px from edges; sizes match box*dpi/72
$ scroll-120p: 120 page objects, distinct /Contents object ids = 1; 50 `re f` + Tj in shared content
$ CFF stream: 175 bytes, header 01000401; Type 2 op bytes hstem/rmoveto/rlineto/rrcurveto/vhcurveto/hhcurveto/endchar present
```

### Per-row results

| Check id | Result | Observed |
|---|---|---|
| W1.1c-01 | PASS | `tools/fixtures/gen.py` exists; `py_compile` exit 0; imports only `argparse, base64, hashlib, json, struct, sys, tempfile, zlib, pathlib` (stdlib only); no `/home/` or `HEME_CORPUS` in source |
| W1.1c-02 | PASS | `--help` lists `--check`/`--force`; `--check` exit 0 → `gen: check ok (41 files byte-identical)`; sha256 of all `tests/fixtures` files identical before/after (`unchanged=0`), no repo writes |
| W1.1c-03 | PASS | no time/datetime/random/uuid/now-driven output in source; scratch-copy regeneration twice (`--force`, default) reproduced all 41 files (20 PDF + 20 JSON + MANIFEST) byte-identical to committed tree and to each other; tamper test → `DIFF … check FAILED` exit 1, restored → check ok |
| W1.1c-04 | PASS | 20 exact PDF names under `tests/fixtures/synthetic/` + 20 expected JSON; `pdfinfo`: 17 single-page + `patterns-tiling` 2 + `page-boxes-robust` 3 + `scroll-120p` 120 = **142** pages total; plan "133" corrected (R22) |
| W1.1c-05 | PASS | Static decoded-content probe: `paths-basic` has `re f`, `S`, `B`, `B*`, `b`, `b*`, `s`, `c`, `v`, `y`, `h`, `f*`, `w`, `m`, `l`; `clips` has `re`, `W`, `W*`, `n`, `q/Q`, `cm`, `Do`; `colour-alpha` has `g`, `rg`, `k`, `RG` (CA stroke), `cs`/`scn`, `gs`, ExtGState `/ca 0.5 /CA 0.5`; `forms-xobject` has 3 `/Subtype /Form`, `/BBox`, `/Matrix [1 0 0 1 10 5]`, page `Do`, nested `/F3 Do`. No `G`/`K` in colour-alpha (R24 expected; deferred to 1.2a tests) |
| W1.1c-06 | PASS | `pdfimages -list`: `images-flate-rgb` 8×8 rgb + 8×1 gray; `images-1bit` 16×16 stencil ×2 + 13×4 1-bit gray; `images-dct` 64×64 jpeg (`/DCTDecode /DeviceRGB`); `images-inline` 4 inline images: Flate 16×1 with `/P 15 /Predictor 15 /L` (R22), raw 3×1, 16×16 `/IM true /D [1 0]` stencil, `/L 12` payload containing literal ` EI Q` bytes; all parse |
| W1.1c-07 | PASS | `pdffonts`: Type 3, TrueType, CID TrueType ×2, Type 1C. Dicts: Type3 FontMatrix `[0.01 0 0 0.01 0 0]` + CharProcs + d0/d1 + Differences + Widths; TrueType `/FontFile2` + WinAnsi + Differences; CID `/Identity-H` ×2 + `/CIDFontType2` ×2 + `/CIDToGIDMap /Identity` + explicit stream map + `/W`/`/DW`; CFF `/FontFile3 /Subtype /Type1C` (inflated header 01 00 04 01, Type 2 ops present); text-state has all ops incl. Tm scale/rotate, TJ, Tc, Tw, Tz, Ts, Tr |
| W1.1c-08 | PASS | `patterns-tiling`: PaintType 1 + PaintType 2, BBox `[0 0 10 10]`, XStep/YStep 20 (≠BBox), Matrix scale 2 and rotate 90; `patterns-shading`: ShadingType 1 + 2, FunctionType 2 (N 1/N 2) + 4, Extend `[true true]`, PatternType 2 with Matrix `[80 0 0 80 110 40]`; `softmask-luminosity`: `/SMask << /S /Luminosity ... >>`, `/SMask /None`, DeviceGray gradient Form; `transparency-group`: 3 isolated `/S /Transparency /CS /DeviceRGB /I true` groups; `filters-decoders`: ASCIIHex, ASCII85, RunLength, LZW + EarlyChange 0, Predictor 15, Predictor 2, 1-bit Flate `/Decode [1 0]`, decoded content yields all 5 colour fills |
| W1.1c-09 | PASS | `page-boxes-robust` 3 pp: MediaBox 300×200 + CropBox `[20 30 200 150]`, page 2 `/Rotate 90`, page 3 BDC/EMC + `zz`/`unknownop` + comment + ProcSet + OPM 1; `scroll-120p` 120 pp each 200×280 pt, all 120 `/Contents` refs point to one shared content object (50 `re f` + Type3 Tj) |
| W1.1c-10 | PASS | Default MediaBox 200×150 pt for all single-page fixtures; expected JSON `size` matches box×dpi/72 for all 20 JSONs (200×150 / 400×300; page-boxes 180×120, 150×200, 200×150 / doubled; scroll 200×280 / 400×560); 0 validation errors |
| W1.1c-11 | PASS | `sha256sum -c MANIFEST.sha256` 40/40 OK exit 0; manifest listed set == actual 40 files (20 PDF + 20 JSON), no missing/extra/stale entries |
| W1.1c-12 | PASS | All 20 expected JSONs parse; keys `name`, `pages`, `size`, `probes`, `checks`; per-dpi `72` and `144` lists; 442 probes checked — all within page bounds and ≥2 px from page edges; `rgb` len 3 + int `tol`; checks only `ink-bbox`, `ink-fraction`, `alpha-opaque`; dpi scoping explicit (no ambiguous scale rule) |
| W1.1c-13 | PASS | 42/42 analytic spot-checks across 4 fixtures match expected JSON: `paths-basic` 12 (rects/strokes/even-odd holes/curves), `colour-alpha` 10 (grey, RGB, naive CMYK `[255,0,0] ±4` R23, DeviceRGB, 50% blends, state restore, CA stroke), `images-flate-rgb` 8 (quadrants + gradient samples), `page-boxes-robust` 12 (CropBox and Rotate 90 mapping) |
| W1.1c-14 | PASS | `tools/check_fixtures.py` exists; `py_compile` exit 0; `--help` exit 0 documents `--heme`, `--dpi` (default 72,144), `--fixtures`, `--goldens`; imports stdlib + numpy + PIL per `tools/requirements.txt` (`numpy>=2.0`, `Pillow>=10.0`); no `/home/` |
| W1.1c-15 | PASS (static) + PENDING (WP 1.8) | Static review: invokes `[heme, render, pdf, --page, N, --dpi, D, -o, out.ppm]`; validates rendered dims against expected `size` (generator computes box×dpi/72; validated independently above); probes `rgb`/`tol`; `alpha-opaque` renders PNG and requires alpha==255 + size; `ink-bbox` (threshold 247, optional region, tol) and `ink-fraction`; goldens only when `<name>-<dpi>.png` / `<name>-p<page>-<dpi>.png` exists, thresholds MAE≤0.25, p99≤12, Δ>16≤0.05%; exit 0/1/2, missing binary → exit 2. **End-to-end against `heme render` PENDING (WP 1.8)** |
| W1.1c-16 | PASS | Only 20 PDFs present in archive, all `tests/fixtures/synthetic/*.pdf`; 0 `__pycache__`/`*.pyc`; generator/checker contain no `/home/`; no binaries/scratch; MANIFEST hashes are fixture sha256 only, no private names/paths/hashes. Note `.gitignore` `__pycache__/`/`*.pyc` guard lands after the pin in `8887087`; none tracked at `028bde7` |
| W1.1c-17 | PASS | No `interp/`, `dl/`, `raster/`, `fonts/`, `images/`, `patterns/`, `page/`, `view/`, `tests/golden/`; `Dep {` count 6; `main.blood` stub unchanged; archive 90 files = tree at pin (previous 44 + gen.py + check_fixtures.py + 20 PDFs + 20 JSONs + MANIFEST + report + 2 round-3 brief docs); no extra files |
| W1.1c-18 | PASS | `blood check` → `ok: check`; `blood lint` → `ok: 0 lint findings`; `blood test` → 58/58 (`heme.content` 23, `heme.doc` 12, `heme.filters` 22, `heme.usage` 1); `blood-lint.json` still exactly `["unwired_export"]` |

### Defects / findings

No new defects (V-2+ not opened). Minor observations (not defects, non-blocking): `gen.py` and `check_fixtures.py` docstrings still reference a removed `tools/fixtures/README.md` (the schema is duplicated in the docstrings, so documentation is intact; stale reference only); `check_fixtures.py` compares rendered dimensions to the expected JSON `size` (derived by the generator as box×dpi/72) rather than re-parsing page boxes at check time — the tester independently validated all 20 JSON `size` arrays against the PDF boxes (0 mismatches); `images-inline` uses both `/P 15` and `/Predictor 15` per R22; `colour-alpha` has no `G`/`K` per R24. Open counts at `028bde7`: P0 = 0, P1 = 0, P2 = 0. Open pending item (not a defect): `check_fixtures.py` end-to-end → PENDING (WP 1.8).

### Substance review

The fixtures are real, not placeholders: an independent stdlib PDF parser + content-stream decoder (Flate, ASCIIHex, ASCII85, RunLength, LZW EC1/EC0, PNG/TIFF predictors) decoded the committed PDFs and confirmed every §2 feature sits in the actual streams/dictionaries — path/stroke/even-odd operators (`paths-basic`), nested/W* clips and clip-under-cm (`clips`), colours + ExtGState 0.5 alpha + overlap formulas (`colour-alpha`), four image XObjects/inline images with `/P 15`+`/Predictor 15`, `/IM true /D [1 0]`, and literal ` EI Q` payload bytes (`images-inline`), all font technologies (Type 3 CharProcs d0/d1 and FontMatrix; TrueType FontFile2 + Differences→GID; Type 0 CID with Identity-H, both CIDToGIDMap forms and W/DW; bare Type 1C CFF with Type 2 ops), patterns/shadings/functions, luminosity soft-mask form + `/SMask /None`, three isolated transparency groups, nested Forms with BBox/Matrix, filter-chain content streams, CropBox/Rotate/marked-content/unknown-op pages, and 120 pages sharing one content object. Smart checks (130 static assertions) ran with 129 passing; the single miss is the `G` operator absent from `colour-alpha`, explicitly accepted by P1-R24. Expected probe values were re-derived analytically from PDF content for 42 probes across four fixtures (rect/curve/even-odd geometry, alpha blend formula, naive CMYK per R23, image quadrant/gradient sampling, CropBox origin and Rotate 90 pixel mapping) — all 42 match the JSON, and all 442 probes lie inside bounds and ≥2 px from page edges. Rotation/pixel mapping and `last-page`/`scroll-120p` probes at pages 1 and 120 are consistent; sizes at 72 and 144 dpi match page boxes exactly. Determinism is strong: no time/random/uuid/now imports or drivers, stored-block zlib + fixed base64 TTF/CFF/JPEG assets + sorted JSON/manifest, scratch regeneration twice byte-identical across all 41 files (including `MANIFEST.sha256`), `--check` writes nothing to the repo, and a tampered fixture is detected (DIFF, exit 1). Generator imports are stdlib-only, `py_compile`/`--help` pass, and `MANIFEST.sha256` is complete (40/40). End-to-end `check_fixtures.py` remains PENDING (WP 1.8) as planned because `heme render` does not exist yet.
