# Phase 1 verification — Heme PDF core

Tester: application-tester · Verification date: 2026-12-31 (UTC) · Pin: `9cf2624` (`9cf26242a8adb5b959eb3bde00458f815d9355e4`) · Archive: `out/archive/9cf2624` (38 files == `git ls-tree -r --name-only 9cf2624`; pristine `git archive` copy)
Status: **WP-1.1a PASS @ 9cf2624** (open P0/P1 = 0; open P2 = 1, V-1 listed below)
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
