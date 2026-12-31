# Phase 1 — Round 4 — application-tester: verify WP 1.1c on pin `028bde7` + append WP-1.2a acceptance plan

Resume of your Phase 1 acceptance session. Part 1: verify WP 1.1c on the pristine archive. Part 2: append the WP-1.2a acceptance-plan section (the engineer starts WP 1.2a in parallel).

## Setup facts

- **Pin to verify:** `028bde7bcdbb68c51a9d4f872e1840d91e77a0c3` (`028bde7`, engineer report commit). Code commits under it: `3043058` checker + schema docstrings, `66ba1b4` generator, `15101c7` 20 fixtures + expected JSON + MANIFEST, `fee6f3f` alignment, `028bde7` report. Docs commits above the pin: `2140f66` (rulings) and `8887087` (`.gitignore` adds `__pycache__/`, `*.pyc` — after the pin). Archive with `mkdir -p out/archive/028bde7 && git archive 028bde7 | tar -x -C out/archive/028bde7`; run everything from the archive root.
- Coordinator pre-check on `028bde7`: `blood check` ok · `blood lint` 0 findings · `blood test` 58/58 · `python3 -m py_compile tools/fixtures/gen.py tools/check_fixtures.py` ok · `python3 tools/fixtures/gen.py --check` → `gen: check ok (41 files byte-identical)` exit 0 · `tools/check_fixtures.py --help` ok · `(cd tests/fixtures && sha256sum -c MANIFEST.sha256)` all OK (40 entries) · `git ls-files '*.pdf'` = 20 (all under `tests/fixtures/synthetic/`) · 90 tracked files. Repeat it yourself.
- **Rulings P1-R22..P1-R24** (expected, not defects):
  - **R22:** the 20 fixtures span **142** pages (17 single-page fixtures + `patterns-tiling` 2 + `page-boxes-robust` 3 + `scroll-120p` 120). Your acceptance row W1.1c-04 says "total pages 133" — that is an arithmetic slip in the plan; correct it in `ACCEPTANCE.md` when you record results. `images-inline` DecodeParms carrying both `/P 15` and `/Predictor 15` is accepted (`/Predictor 15` is functional).
  - **R23:** DeviceCMYK Tier 1 = naive subtractive `R=255(1−C)(1−K)`, `G=255(1−M)(1−K)`, `B=255(1−Y)(1−K)` → `colour-alpha`'s `0 1 1 0 k` probe expects `[255,0,0] ± 4`. Poppler's ICC output (e.g. `(237,28,36)`) is a recorded reference difference, not a defect.
  - **R24:** `colour-alpha` fixture unchanged (no explicit `G`/`K` stroke probe); `G`/`K` coverage belongs to WP-1.2a interpreter unit tests.
- **`check_fixtures.py` end-to-end is PENDING (WP 1.8)** (`heme render` does not exist yet): mark the end-to-end part of W1.1c-15 as `PENDING (WP 1.8)` — it is not a FAIL. Static review + `--help`/compile are runnable now. The engineer's local Poppler-wrapper validation (528/530 checks pass; the 2 deviations are the DeviceCMYK probe under Poppler ICC — R23) is engineer-reported scratch evidence, not accepted for the fixture feature rows — run your own static probe.

## Part 1 — verify WP-1.1c

1. Execute all 18 rows of `docs/phase1/ACCEPTANCE.md` §`WP-1.1c acceptance plan` on the archive; map each to quoted outputs (your own static stdlib probe decoding content streams / scanning dicts; `pdfinfo`, `pdfimages`, `pdffonts`, `pdftotext` if useful; `sha256sum -c`; `gen.py --check`; scratch-copy regeneration determinism test).
2. Judge substance: are the fixtures real (features actually present in decoded content, not placeholder comments)? Are expected probe RGB values consistent with each fixture's content (spot-check ≥3 fixtures independently, per W1.1c-13)? Does the generator have no time/random/dict-order drift? Does `--check` avoid writing the repo, and does a scratch regeneration reproduce all 41 files byte-for-byte (twice)?
3. Append a **new** section to `docs/phase1/VERIFICATION.md`: `## WP-1.1c verification — commit 028bde7 — verdict: PASS|FAIL` with per-row table, quoted headline outputs, defects `V-n` continuing after V-1 (V-2…; P0/P1/P2 with evidence + what would close), substance review; update the top `Status:` line to include WP-1.1c.
4. Update `docs/phase1/ACCEPTANCE.md`: WP-1.1c per-row results at `028bde7` (add a Result column/table like 1.1a/1.1b), fix the 133→142 erratum, section-index row.

## Part 2 — append `## WP-1.2a acceptance plan`

WP 1.2a (`docs/phase1/PLAN.md` row 4 + `PLAN.md` §3.2/§5): `dl` display-list IR frozen (versioned op enum + golden serialization; additive changes only — the hinge contract) and `interp` state machine: q/Q/cm, path ops m/l/c/v/y/re/h, paint f/F/f*/B/B*/b/b*/S/s/n, colours g/G/rg/RG/k/K/cs/CS/sc/scn/SC/SCN (R23 naive CMYK; R24 G/K test), clips W/W*, ExtGState (ca/CA alpha, line width/cap/join/miter; dash recorded/skipped; SMask/BM recorded), Forms (Do: BBox clip, Matrix, resources, nested, depth limit), unknown operators recorded + skipped (R8). Text state is WP 1.2b (1.2a skips text ops gracefully); images/patterns/masks later WPs.

Rows should cover at least:

- `dl/dl.blood` (`namespace heme.dl`) + `dl/dl_tests.blood`: a versioned display-list model; canonical deterministic serialization (`encode`/`serialize`) with a golden test pinning the byte/hash literal; documented additive-only policy; ops carry owned data; `blood check`/`lint`/`test` green.
- `interp/interp.blood` (`namespace heme.interp`) + tests: `interpret` entry over a `doc` page → `DisplayList`; graphics-state stack (q/Q, cm, ExtGState alpha + line state, colour); path construction incl. `v`/`y`/`re`/`h`; paint ops incl. `B`/`B*`/`b`/`b*`/`s`/`n`; fill rules; clip ops; colour ops; Form Do handling; unknown ops recorded and skipped; malformed operand sequences handled without trap; skipped/unknown counters exposed.
- every op 1:1 to a test assertion (DoD): a test table mapping each implemented op to its assertion;
- determinism: interpreting the same page twice → byte-identical serialization;
- fixture spot-checks: `paths-basic`, `clips`, `colour-alpha`, `forms-xobject` (and `page-boxes-robust` where in scope) produce the expected op structure/counts and golden bytes;
- scope fences: no text glyph runs (1.2b), no images/raster/patterns (1.3b/1.6), no CLI (1.8); `blood-lint.json` unchanged (only `unwired_export`);
- baseline at `028bde7`: `dl/`, `interp/` absent → rows fail now (negative self-test).

## Rules

- Read-only on code; no implementation, no commits. You own only `docs/phase1/ACCEPTANCE.md` and `docs/phase1/VERIFICATION.md`.
- Write files early; patch results in as probes finish (small edits). Keep it efficient (~45 turns).
- Private corpus untouched; labels/numbers only.
- Reply with `STATUS: DONE|PARTIAL|BLOCKED`, `SUMMARY`, `FILES`, `EVIDENCE`, `QUESTIONS`, `NEXT`.
