# Round 1 — application-tester verification: Phase 0 feasibility gate

**STATUS:** DONE — SIGNED (gate PASS on `29dd43a`)
**Commit verified:** `29dd43a` (archive `out/archive/29dd43a`, 19 tracked files; `git status` clean)
**Date:** 2026-12-31 UTC

## SUMMARY

All 19 rows of `docs/phase0/ACCEPTANCE.md` re-derived independently and set to **PASS**; attestation signed in that file.

- **P0-RASTER — PASS.** `blood check` ok, `blood lint` 0 findings, `blood test` 19/19 passed, `blood test -k raster` 11/11. Own PNG decoder re-verified the 1024×1024 artefact (15 probes OK, 0 out of tolerance); two fresh exporter runs were byte-identical to the settled PNG. Bench re-run: large fill 9,984–10,360 Mpixel/s (target ≥100 met); small fill 370,604–392,372 fills/s (**FLAG**, target ≥500k); stroke/blit/mask within ≤4% of reported values.
- **P0-UI — PASS.** Fresh build exit 0; run on `DISPLAY=:20`: `quit_requested=true`, exit 0, wall 0.91 s (<5 s).
- **P0-UPLOAD — PASS (1 FLAG).** Run exit 0 (~44 s): 1967 frames, 100 pages scrolled to list end, 100 uploads / 100 replaces / 0 reallocations / 100 releases / live 0 / balanced, 0 `ImageId.none()`, frame work p99 12.543 ms (≤16 ms met), steady heap-alloc delta 0 (flat), upload mean 9.801 ms (**FLAG**, target ≤8 ms). Screenshot non-trivial (1440×900, 735–741 colours; window "Heme P0-UPLOAD" with quadrant-coloured page textures visible). Headless tests pass (paint-only scroll frames allocate zero heap bytes).
- **P0-HARNESS — PASS.** `run.py selftest` 10/10 exit 0; own PPM reader matched harness metrics to 1e-9 on four pairs and detected both seeded defects; report guard rejected `/`, `.pdf`, manifest name/hash (synthetic and real) with no output file and no echo, accepted labels-only; CI guard exit 2, `--allow-ci` 10/10; unset `HEME_CORPUS_DIR` exit 2; no hard-coded paths. Manifest A1=21 / A2=24 / B1=4 pp, 64-hex sha256, neutral staged names; 98 refs (42/48/8) at 72/144 dpi with dims 612×792 / 1224×1584 all valid; stub metrics 98/98 pass; report 98 rows, labels/numbers only; compare log 98/98/0 timeouts/0 errors.
- **Guards — PASS.** `git ls-files '*.pdf'` = 0; no `corpus/`, `private/`, `.corpus-cache/`, `out/` tracked; no `package.blood`/`package.lock` tracked; private hash hits 0; `%PDF` magic 0; only neutral label-based staged names appear in `PHASE0_REPORT.md` (allowed).
- **Counts:** open P0 = 0, open P1 = 0, open P2 = 2 (listed), FLAGs = 2 (confirmed, not probe failures).

## EVIDENCE (tester re-runs; labels and numbers only)

```
$ cd ~/.hermes/cache/scratch/heme-phase0-probe
$ blood check                                  -> ok: check (exit 0)
$ blood lint                                   -> ok: 0 lint findings (exit 0)
$ blood test                                   -> picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0
$ blood test -k raster                         -> picked=11 executed=11 passed=11
$ blood build phase0_probe.main -o out/p0-raster-tester -> ok: built (exit 0)
$ ./out/p0-raster-tester (twice)               -> sha256 dc331aa9…75f8 both runs == settled artefact
$ own PNG reader out/p0-raster.png             -> dims=1024x1024 distinct_colours_sampled=101 ALL PROBES OK
   centre (220,40,40,255); AA (255,255,255,191)/(255,255,255,64) exact; stroke (30,90,220,255);
   clip-out white exact; clip-in (0,200,0,255); corner (0,0,0,0); gradient (227,0,28)/(145,0,110)/(64,0,191) ±1;
   mask (255,127,127,255) ±2; mask-outside white
$ blood bench -k fill --samples 30
   bench_fill_large   105029 ns  -> 9521 fills/s  = 9984 Mpixel/s
   bench_fill_small    2698.3 ns -> 370604 fills/s   [FLAG <500k]
   bench_fill_solid    36590 ns  -> 27330 fills/s
$ blood bench --samples 30
   fill_large 101215 ns (10360 Mpixel/s); fill_small 2548.6 ns (392372 fills/s);
   fill_solid 34475 ns; stroke 150002 ns (6667/s); blit 1486943 ns (672/s); mask 320116 ns (3124/s)
$ blood build phase0_probe.p0_ui.main -o out/p0-ui-tester -> ok: built
$ DISPLAY=:20 XAUTHORITY=… timeout 20 ./out/p0-ui-tester
   p0-ui: screenshot unavailable on this host
   p0-ui: closed cleanly (quit_requested=true)   exit=0 wall_s=0.908
$ DISPLAY=:20 XAUTHORITY=… timeout 90 ./out/p0-upload     -> exit=0
   p0-upload: pixel_size=0x0 host_handle=4294967297
   p0-upload: frames=1967 ticks=1964 scroll_y=5024000
   p0-upload: frame_work_ms p50=0.002214 p99=12.543088 frame_interval_ms p50=22.475917 p99=29.896807
   p0-upload: uploads=100 replaces=100 replace_allocations=0 releases=100 live=0 balanced=true
   p0-upload: upload_ms max=16.246654 mean=9.80128685 replace_ms max=11.758137 mean=9.82252
   p0-upload: none_returns=0 none_draws=0 steady_alloc_delta=0 alloc_flat=true
$ own reader on two root captures during run -> dims=1440x900 bpp=3 distinct_colours=739 / 741
   visual: active window "Heme P0-UPLOAD", quadrant-coloured page textures (2x2 per page), multiple rows
$ cd out/archive/29dd43a
$ python3 tools/corpus/run.py selftest       -> selftest: 10/10 passed (exit 0)
$ CI=true python3 tools/corpus/run.py selftest
   -> corpus: error: refusing to run while CI is set; pass --allow-ci for an explicit local override (exit 2)
$ CI=true python3 tools/corpus/run.py selftest --allow-ci -> selftest: 10/10 passed (exit 0)
$ env -u HEME_CORPUS_DIR python3 tools/corpus/run.py init
   -> corpus: error: HEME_CORPUS_DIR is not set (exit 2)
$ own PPM reader vs harness analyze_pair (64x64 pairs, 72 dpi A):
   identical grey:      own mae=0 p99=0 gt32=0 gt128=0            harness identical; pass
   selftest lifted 104: own mae=4.0 p99=4 gt32=0 gt128=0          harness identical; fail/bug
   checker +100 block:  own mae=6.25 p99=100 gt32=0.0625 gt128=0  harness identical; fail/bug;
                        triage clusters=1 bbox=[20,20,35,35] area=256 max_delta=100 edge_only=False
   white/black block:   own mae=3.125 p99=200 gt32=0.015625 gt128=0 harness identical; fail/bug
$ report-guard CLI attempts:
   labels-only -> exit 0, report written, | A1 | row
   "/" / "foo.pdf" / synthetic manifest name / synthetic 64-hex hash / real manifest name / real sha256
     -> exit 2 "report refused", no output file, secret not echoed
$ manifest: labels A1=21pp (A), A2=24pp (A), B1=4pp (B); sha256 64-hex each; file=<label>.pdf neutral
$ refs: A1 42, A2 48, B1 8 = 98 files; all 72dpi 612x792, all 144dpi 1224x1584; 0 bad
   metrics/phase0-stub.json: 98 pages, 98 passed, 0 failed, forbidden_hits=0
   report/phase0-stub.md: Pages: 98  Passed: 98  Failed: 0; 98 rows; forbidden_hits=0
   compare log last: compare: run=phase0-stub pages=98 passed=98 failed=0 timeouts=0 errors=0
$ git ls-files '*.pdf' | wc -l                -> 0
$ git ls-files | grep -cE 'package\.blood|package\.lock' -> 0
$ git ls-files | grep -cE '^(corpus|private|\.corpus-cache|out)/' -> 0
$ .gitignore: /target/ /out/ /corpus/ /private/ /.corpus-cache/ /.planlogs/
$ archive scan: files=19 pdf_magic=0 private_hash_hits=0; manifest file tokens only neutral label names in PHASE0_REPORT.md
```

## FINDINGS

No P0 or P1 defects. Open P2 = 2 (non-blocking, recorded in `ACCEPTANCE.md` §1.3):

- **P2-1 (minor):** `Window.screenshot` returns false on this host ("screenshot unavailable on this host"); external ImageMagick `import -display :20 -window root` used as screenshot evidence (coordinator + tester captures inspected, non-trivial, window/pattern confirmed). Phase 2 `P2-UIREAL` needs a working capture path or the documented external method.
- **P2-2 (minor):** upload probe logs `pixel_size=0x0` with a live `host_handle=4294967297` and visible window; not a Phase 0 PASS criterion, but `pixel_size` should not be used as the GPU-target check in Phase 2 until semantics are confirmed.

FLAGs confirmed per R0-5 (not probe failures; owner call):
- Small 64×64 fill: 370,604–392,372 fills/s vs ≥500,000 target (2.55–2.70 µs/fill).
- 1224×1584 RGBA upload: mean 9.801 ms (max 16.247) vs ≤8 ms target.

Environment notes (not defects): `/usr/local/lib` not in `ld.so.conf` so `ldconfig -p` omits `libwgpu_native`; probes resolve it via the `ui` package's rpath. wgpu-core 29.0.3 build strings confirm the v29 renderer.

## QUESTIONS

None.

## NEXT

1. Owner gate decision: accept the two FLAGs and approve Phase 1 (or direct carry-over work).
2. No fix round required for this gate; P2-1/P2-2 carried into Phase 2 planning.
