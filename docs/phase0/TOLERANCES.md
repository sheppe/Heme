# Phase 1 acceptance tolerances (frozen)

Frozen 2026-12-31 under D8 (owner approved `PLAN.md` v1.0 incl. D8 and the Phase 1 gate). Thresholds change only with owner sign-off recorded here.
Source: `docs/plan/reports/round0-application-tester.md` §3 (corpus protocol) — verbatim numbers. Applies to the private-corpus acceptance run (Phase 1 gate, `P1-CORPUS-VIS`) and the harness metrics in `tools/corpus/run.py`.

## Per-page metric thresholds (never averaged)

`Δ = max(|ΔR|, |ΔG|, |ΔB|)`; `mae` = mean absolute channel error (0–255); `p99` = 99th percentile of Δ; `gt32` / `gt128` = share of pixels with Δ > 32 / > 128.

| Profile | dpi | mae ≤ | p99 ≤ | Δ>32 ≤ | Δ>128 ≤ | flat-block pass ≥ |
|---|---|---|---|---|---|---|
| A (Chrome/Skia) | 72 | 2.5 | 64 | 2.5% | 0.10% | 99.0% |
| A | 144 | 2.0 | 64 | 2.0% | 0.08% | 99.0% |
| B (Word/Ghostscript) | 72 | 1.5 | 48 | 1.0% | 0.05% | 99.0% |
| B | 144 | 1.2 | 40 | 0.75% | 0.03% | 99.0% |

Every page must pass individually (never averaged).

## Structural probes (every page)

- Flat blocks: 16×16 grid blocks with zero variance in the reference and ≥8 px from the page edge: Heme block mean error ≤ 2.0 per channel; ≥99.0% of all flat blocks pass and ≥98.0% of non-white flat blocks pass (skip the non-white class only if none exist).
- Ink bbox: reference ink = pixel within 8 of white; bbox edges within 4 px at 72 dpi / 8 px at 144 dpi.
- Ink pixel fraction within ±1.0 percentage point.
- Dimension mismatch, non-opaque alpha, crash, timeout or blank page (ref ink > 1% but Heme ink < 0.1%) = automatic failure independent of metrics.

## Diff triage

For a failed page compute 8-connected clusters of Δ>32; cluster table: bbox, area, max Δ, mean Δ, share within 2 px (72 dpi) / 3 px (144 dpi) of a reference edge mask.

1. Dimension / blank / timeout / alpha / flat-block / bbox failure → **bug**.
2. **Edge-only candidate:** all clusters lie within edge dilation, non-edge re-metric mae ≤ 0.8, gt32 ≤ 0.1%, gt128 ≤ 0.01%, probes pass → may be logged in `docs/phase1/KNOWN_DIFFS.md` only with owner sign-off (id, page label, dpi, numeric signature, cause); without sign-off it is a P1 tolerance failure.
3. Any cluster outside the edge mask, or non-edge metrics over limits → **bug**, attributed by region/feature (text/fonts, images, patterns/shadings, masks/groups/raster, page-box/doc) with numeric evidence only.
4. Never classify flat-region colour/geometry differences as intentional.

Defects carry label `Profile A-1 p07`, dpi, metric row and cluster numbers. Reports carry numbers and labels only — no images, filenames, paths, hashes or text.

## Performance gate numbers (Phase 1, PPM both sides)

Protocol (tester report §4): commands timed process spawn→exit; `heme render <file> --page N --dpi D -o out/….ppm` vs `pdftoppm -r D -f N -l N <file> out/…`; alternated order; 1 warm-up + 3 measured reps per page (median, min/max recorded); all pages of all three PDFs at 72 and 144 dpi; PNG arm at 144 dpi for the 21-page book total only.

- **G1-PERF-1:** every page, both profiles, 72 and 144 dpi: `median_heme ≤ 0.85 × median_poppler`.
- **G1-PERF-2:** sum of page medians per book/profile ≤ `0.80 ×` Poppler same total.
- **G1-PERF-3:** no page `> 1.0 ×` Poppler; zero timeouts/crashes.
- **G1-PERF-4 (absolute, vs PLAN §2 baselines):** A dense page 72 dpi ≤ ~417 ms; A 144 dpi ≤ 1.53 s; B 4-page total 72 dpi ≤ ~244 ms; A 21-page 144 dpi PNG ≤ ~56.8 s.

If same-machine Poppler re-measurement differs >10% from the PLAN §2 baselines, record both and recompute absolute caps from the re-measured Poppler with the same ratios (ratios never loosen).
