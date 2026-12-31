# Phase 1 — Round 3 — application-tester: verify WP 1.1b on pin `0a5c5f4` + append WP-1.1c acceptance plan

Resume of your Phase 1 acceptance session. Part 1: verify WP 1.1b on the pristine archive. Part 2: append the WP-1.1c acceptance-plan section (engineer starts WP 1.1c in parallel).

## Setup facts

- **Pin to verify:** `0a5c5f42489875f08bf22593d73eada9b7fa9e56` (`0a5c5f4`, engineer report commit). Code commits under it: `666e53f` content tokenizer/operator table/inline images, `260b45d` + `2c71b5b` tests, `182e7ce` P1-R19 addendum test (`doc/doc_tests.blood` test-only — WP-1.1a production code unchanged, so WP-1.1a stays PASS; note the addendum when re-archiving), `0a5c5f4` report. Archive with `mkdir -p out/archive/0a5c5f4 && git archive 0a5c5f4 | tar -x -C out/archive/0a5c5f4`; run everything from the archive root, never the live tree.
- **Ruling P1-R20** (accepted engineer's conservative tokenizer choices — expected behaviour, not defects): `%` comment without EOL before EOF → `.UnterminatedComment`; strict numeric whole tokens (`1.2.3`, `12a` → `BadNumber`); run-together operator letters are one recorded unknown operator token; `/L` and `/Length` only for inline length (non-negative int else `BadInlineImage`); octal `\ddd` >255 masked to low 8 bits; tokenizer `MAX_*` limits as listed in the report; `MAX_TOKENS` enforced in `next_token` (not exercised by a 1M-token test).
- Coordinator pre-check on `0a5c5f4`: `blood check` ok · `blood lint` 0 findings · `blood test` 58/58 (23 `heme.content`) · `blood build heme.main -o out/heme` ok. Repeat it yourself.
- Environment line: run `tools/env_note.sh`; record the archive pin (`0a5c5f4`).

## Part 1 — verify WP-1.1b

1. Execute all rows of `docs/phase1/ACCEPTANCE.md` §`WP-1.1b acceptance plan` on the archive; map every row to quoted test titles/assertions in `content/content_tests.blood` and source in `content/content.blood`.
2. Judge substance: are assertions real (exact token sequences/values, specific error variants)? Does the operator round-trip cover every Tier-1 operator from PLAN §4.1? Inline images: known-length path with embedded ` EI ` bytes, heuristic path, `/L` vs `/Length`, payload bytes owned; unknown operator recorded (not error) and counted; malformed inputs (`(unterminated`, `<abc`, unterminated comment, bad number, garbage) fail with specific variants; limits/nesting enforced; byte offsets present.
3. Append a **new** section to `docs/phase1/VERIFICATION.md` (never rewrite the WP-1.1a section): `## WP-1.1b verification — commit 0a5c5f4 — verdict: PASS|FAIL`, with per-row table (check id | result | observed), quoted headline outputs, defects `V-n` continuing from V-2 (id, check id, severity, evidence, what would close), substance review, and update the top `Status:` line to include both WPs (`WP-1.1a PASS @ 9cf2624; WP-1.1b <PASS|FAIL> @ 0a5c5f4`).
4. Update `docs/phase1/ACCEPTANCE.md`: mark WP-1.1b row results at `0a5c5f4` (same approach as 1.1a) and the section-index row.

## Part 2 — append `## WP-1.1c acceptance plan`

`docs/phase1/PLAN.md` WP 1.1c + rulings P1-R9/P1-R21: `tools/fixtures/gen.py` (stdlib Python) + committed `tests/fixtures/synthetic/*.pdf` + `expected/*.json` + `tests/fixtures/MANIFEST.sha256` + `tools/check_fixtures.py` (Pillow+numpy per `tools/requirements.txt`). **P1-R21**: the tester report §2 names **20** fixture groups (not 21) — also correct the "21 feature groups" wording in your `P1-FIXTURES` row/notes; `tests/golden/` is out of scope for 1.1c (needs `heme render`, WP 1.8) and `check_fixtures.py` must support goldens when present but not require them.

Rows should cover:

- `tools/fixtures/gen.py` exists, stdlib-only (no third-party imports), deterministic: fixed byte blobs (no timestamps/dict-order/random), `python3 tools/fixtures/gen.py --check` exit 0 and regenerating into a temp dir is byte-identical to the committed tree (sha256 of all files incl. `MANIFEST.sha256`); `--check` does not write the repo; a `--force`/default regenerate path exists; `python3 -m py_compile tools/fixtures/gen.py`.
- all 20 fixtures present under `tests/fixtures/synthetic/` with `expected/*.json`: `paths-basic`, `clips`, `colour-alpha`, `images-flate-rgb`, `images-1bit`, `images-dct`, `images-inline`, `text-type3`, `text-truetype-simple`, `text-cid`, `text-cff`, `text-state`, `patterns-tiling` (2 pages), `patterns-shading`, `softmask-luminosity`, `transparency-group`, `forms-xobject`, `filters-decoders`, `page-boxes-robust` (3 pages), `scroll-120p` (120 pages). Each fixture's content actually carries the tester-report §2 features (checkable statically: e.g. PDF objects/filters/operators/font subtypes/CharProcs/XObjects/ExtGState keys present; page counts; default 200×150 pt; dims 200×150 px @72 and 400×300 @144; `scroll-120p` 200×280 pt ×120 pages sharing one content object). `MANIFEST.sha256` lists every fixture + expected file and matches.
- `expected/*.json` schema: probes with coordinates ≥2 px inside flat interiors, `rgb` + `tol`, `dpi` scoping unambiguous for both 72 and 144 dpi (per-dpi probe lists or a documented scale rule), `size`, `checks` (`ink-bbox`, `alpha-opaque`, etc.); expected values consistent with the fixture content (spot-check at least 3 fixtures against the PDF content).
- `tools/check_fixtures.py`: argparse `--heme <bin>`, `--dpi 72,144`, optional golden comparison only when `tests/golden/` exists; `--help` works; `python3 -m py_compile`; runs `heme render FILE --page N --dpi D -o <tmp>.ppm`, validates dimensions from page box × dpi/72, probes, `alpha-opaque` on PNG, ink bbox/fraction when specified, golden thresholds (MAE ≤ 0.25, p99 Δ ≤ 12, pixels Δ>16 ≤ 0.05%) when goldens exist. **Note:** `heme render` does not exist until WP 1.8, so end-to-end `check_fixtures.py` against a renderer is `PENDING (WP 1.8)` — at 1.1c only `--help`/compile/static review are runnable; say so explicitly in the section.
- release-safety: `git ls-files '*.pdf'` lists only `tests/fixtures/synthetic/*.pdf` (no private PDFs); no private names/paths/hashes; `__pycache__` not committed; no binaries/scratch; generator source carries no absolute paths.
- scope fence: no `interp`, `dl`, `raster`, `fonts`, `images`, `patterns`, `page`, `view` dirs, no `tests/golden`, no CLI implementation.
- baseline at `0a5c5f4`: `tools/fixtures/`, `tests/fixtures/`, `tools/check_fixtures.py` all absent → rows fail now (negative self-test).

## Rules

- Read-only on code; no implementation, no commits. You own only `docs/phase1/ACCEPTANCE.md` and `docs/phase1/VERIFICATION.md`.
- Write files early and patch results in as probes finish (small edits). Keep it efficient (~45 turns).
- Private corpus untouched; labels/numbers only.
- Reply with `STATUS: DONE|PARTIAL|BLOCKED`, `SUMMARY`, `FILES`, `EVIDENCE`, `QUESTIONS`, `NEXT`.
