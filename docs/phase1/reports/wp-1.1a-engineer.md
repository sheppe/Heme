# WP 1.1a — software-engineer report (`doc` + `filters` + package skeleton)

> Coordinator-composed from the engineer's final summary (the session hit its 80-turn cap after all code commits, before updating this file). Code commits: `a871226`, `2dba587`, `d853ba4`, `ff3ebdf` (on top of `b051c51`). Coordinator pre-check on `ff3ebdf`: `blood check` ok, `blood lint` 0 findings, `blood test` 34/34 passed, `blood build heme.main -o out/heme` ok, `./out/heme` prints usage and exits 2.

## STATUS

DONE — WP 1.1a implemented and committed: package skeleton, `heme.filters`, `heme.doc`, inline-image scanner, synthetic in-test PDFs, 34 tests.

## SUMMARY

- Skeleton committed: root `package.blood` per P1-R1, `package.lock` (16 verified deps), `main.blood` stub (`heme.main`, prints usage, returns 2), `main_tests.blood`.
- `filters/`: ASCIIHex, ASCII85 (`z`, `~>`, partial finals), RunLength (literal/repeat/EOD), LZW (9–12 bit, EarlyChange 1/0, clear/EOD, table freeze), Flate, DCT bridge (`decode_dct` → owned `JpegImage` RGBA8 via `image.jpeg_decode`), predictors 10–15 + TIFF 2, `decode_chain`, `filter_kind`, `format_error`; inline scanner `scan_inline_image` + `scan_inline_image_known_length`.
- `doc/`: `open` (owns bytes, validates size), `page_count`, `pages`, `page_info`, `page_object`, `object_id`, `obj`, `deref`, `dict_get`, `dict_get_resolved`, `array_items`, `int_value`, `number_value`, `name_is`, `name_bytes`, `stream_parts`, `stream_raw`, `stream_decode`, `decode_stream_dict`, `page_content`, `page_box`, `page_crop_box`, `page_rotate`, `page_resources`, `lookup_in_resources`, `resource_lookup`, `resource_font/xobject/extgstate/colorspace/pattern/shading`, `format_error`. Inherited MediaBox/CropBox/Rotate/Resources via `pdf.collect_pages`; `/Prev`, xref streams, object streams delegate to `pdf`.
- Delegation: direct Flate/ASCIIHex chains go to `pdf.decode_stream_with_dict` (including `/DecodeParms` predictors); only chains with ASCII85/RunLength/LZW or indirect metadata use `heme.filters.decode_chain`.
- Test PDFs built inline: classic xref 3-level page tree (5 pages, inherited media/crop/rotate 90/450/180/0/−90, resources all 6 categories, Flate content, Flate+PNG-predictor content, array contents), xref stream + `/ObjStm`, filter-chain PDF (LZW, ASCII85+Flate, EarlyChange 0 parms), bad `/Length`, malformed xref/PDF, degenerate/missing box + bad Contents/Resources. Filter vectors include libTIFF-validated LZW EC1 and an EC0 vector that fails under the wrong flag.

## COMMITS

| Commit | Subject |
|---|---|
| `a871226` | phase1(1.1a): heme package skeleton (manifest, lock, main stub) |
| `2dba587` | phase1(1.1a): filters module (ASCIIHex/85, RunLength, LZW, Flate, DCT bridge, predictors, inline scanner) |
| `d853ba4` | phase1(1.1a): filter decoder and inline-scanner tests |
| `ff3ebdf` | phase1(1.1a): doc layer (objects, page tree, boxes/rotate, resources, content assembly) + tests |

## FILES

- `package.blood`, `package.lock` (16 verified deps), `main.blood` (`heme.main`, usage, returns 2), `main_tests.blood`
- `blood-lint.json` (`allow: ["unwired_export"]`)
- `filters/filters.blood`, `filters/predictors.blood`, `filters/inline.blood`, `filters/filters_tests.blood`
- `doc/doc.blood`, `doc/doc_tests.blood`

## EVIDENCE (final runs)

```
$ blood pkg lock
pkg: 16 verified dependencies
$ blood check
ok: check
$ blood lint
ok: 0 lint findings
$ blood test
ok listed=0 picked=34 executed=34 passed=34 failed=0 skipped=0 refused=0
$ blood build heme.main -o out/heme
ok: built heme.main -> out/heme
$ ./out/heme; echo stub_exit=$?
usage: heme <render|info> ... (CLI lands in WP 1.8)
stub_exit=2
```

## DELIBERATE CHOICES / QUESTIONS FOR COORDINATOR (ruled in P1-R13..P1-R18)

- `blood-lint.json` allows `unwired_export`: public module APIs are tested now but only wired into main/later WPs over Phase 1 (CLI is WP 1.8). → **P1-R13: accepted**; keep the allowance narrow (only `unwired_export`).
- Rotate normalization: any integer mapped to nearest multiple of 90 (450→90, −90→270, 360→0); non-multiples like 45 map to 90. → **P1-R14: accepted** (PDF requires multiples of 90; output must be 0/90/180/270).
- CropBox default = MediaBox, explicit CropBox returned as-is (no intersection with MediaBox yet). → **P1-R15: accepted for 1.1a**; rendering WPs must intersect CropBox with MediaBox in the page transform and record it.
- `/Contents` array separator: one `\n` inserted before each stream after the first; limit `MAX_CONTENT_BYTES = 134_217_728` cumulative. → **P1-R16: accepted**; over-limit → `fails`.
- Missing MediaBox fails `MissingMediaBox`; degenerate/reversed-normalizing boxes fail `InvalidBox`. → **P1-R17: accepted**.
- Inline scanner: whitespace-delimited `EI` + token-continuation check; exact-length variant requires whitespace then `EI`; inherent ambiguity for embedded ` EI ` followed by valid-looking text is documented in code comments. → **P1-R18: accepted**; the 1.1b tokenizer uses the known-length variant when the inline dict carries a length.

## VERIFIER NOTES (not defects)

- `blood test` on the bare skeleton needs ≥1 test (`main_tests.blood`).
- `blood-lint.json` is required for `blood lint` exit 0 while module exports await later WPs (P1-R13).
- `out/` and scratch were not committed; `git ls-files '*.pdf'` remains empty.
- This report was composed by the coordinator from the engineer's final summary after the turn cap; code commits above are the engineer's.

## NEXT

WP 1.1b (content tokenizer + operator table) — next engineer round, then WP 1.1c (fixtures).
