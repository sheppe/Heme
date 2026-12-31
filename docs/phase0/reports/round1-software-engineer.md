# Phase 0 round 1 — software-engineer report: probe package and corpus harness

## STATUS

**DONE (Phase 0 round 1; D7 landed during the session, so all four probes were executed).**
P0-RASTER PASS · P0-UI PASS on `DISPLAY=:20` · P0-UPLOAD PASS with two recorded target misses (upload time; see EVIDENCE) · P0-HARNESS self-test PASS (private-corpus run remains the coordinator's step per R0-3).

## SUMMARY

Built both Phase 0 deliverables without adding any repo-side Blood package or app code:

1. **Scratch probe package** `~/.hermes/cache/scratch/heme-phase0-probe/` (never committed):
   - `package.blood` with the PLAN §3.1 deps (`pdf`, `svg`, `image`, `text.font`, `ui` with `allow_ffi` + `blood_ui_live_relayout_cb`, `ui.app` with `allow_ffi`); `blood pkg lock` → 16 verified dependencies.
   - **P0-RASTER** — 1024×1024 `svg.Canvas` proving cubic-path fill, `expand_stroke` + fill, linear gradient (`prepare_linear_gradient` + `raster_fill_gradient`), coverage-mask clip (`0xFFFF_FFFF` white-fill mask × premultiplied layer via `mask_layer`; path clips need no fork), 50% alpha masked composite, fractional-edge AA rect, `canvas_into_surface` → `image.png_encode` → `out/p0-raster.png`. Pixel probes: centre exact, AA edge ±2/255, clip/outside untouched, gradient ramp ±1/255, mask blend ±2/255, blit, determinism (two PNGs byte-equal). Six `std.perf.Bencher` benches recorded.
   - **P0-UI** — minimal window program driven by the same `Window.open` → `Scene.new` → `RunDriver.begin/after_draw/after_on` loop as `ui.app.run` (needed to post the scripted Escape and attempt `Window.screenshot`): title + text, Escape → `Msg.Close` → `cmds.after(300 ms, Msg.Quit)` → `cmds.quit()`. Headless test covers key routing, timer arming and quit.
   - **P0-UPLOAD** — 100-row `ui.VList` in `v.list`, `v.image` per visible page, 1224×1584 RGBA 4-quadrant + 1 px checker pattern, 6-slot LRU `TextureCache` (`upload_image` on miss, one `replace_image` refresh per resident page with inverted checker phase, `release_image` on LRU eviction and exit), self-driven tick scroll to the list end (~44 s, all 100 pages), frame work/interval p50/p99, per-upload timing, steady `std.perf.heap_allocs()` delta after 256-frame warm-up, upload/release accounting asserted. Headless tests cover the pattern, LRU accounting, and a `@budget(max_heap_allocs: 0)` warm scroll render over `FakeShell` + `OutlineText`.
   - Headless coverage: 19 tests, all passing; `blood check`, `blood lint` (0 findings), `blood test` clean.

2. **Repo dev-only corpus harness** (`tools/`):
   - `tools/corpus/run.py` — `init` (requires `HEME_CORPUS_DIR`, scans `*.pdf`, `pdfinfo` page counts must match 21/24/4 → labels A1/A2/B1, sha256, atomic gitignored `.corpus-cache/manifest.json`, symlink/path-escape rejection, abort on mismatch), `refs` (`pdftoppm -r DPI -f N -l N -aa yes -aaVector yes -thinlinemode shape -singlefile`, P6 PPM validation, meta-keyed cache), `compare` (`heme render FILE --page N --dpi D -o X.ppm`, 30 s timeout with process-group kill, metrics `mae`/`p99`/`gt32`/`gt128`, 16×16 flat-block pass, ink bbox/fraction, blank/dimension failures, tolerance table from tester report §3, 8-connected cluster triage + non-edge re-metrics, `pass`/`known_diff_candidate`/`bug`), `report` (numbers/labels only; refuses fields containing `/`, `\`, `.pdf`, manifest names/stems, manifest hashes or hash-like strings), `selftest` (synthetic only; no private data). Global `CI=true` refusal with explicit `--allow-ci` local override. All outputs under gitignored `.corpus-cache/` with `umask 077` (0600 files/0700 dirs where created by the harness).
   - `tools/requirements.txt` (`numpy>=2.0`, `Pillow>=10.0`); `tools/env_note.sh` one-line environment summary.
   - `git ls-files '*.pdf'` remains empty; no private paths/names/hashes in tracked files; the private corpus was never opened, named or copied.

## FILES

Scratch (not committed):
- `~/.hermes/cache/scratch/heme-phase0-probe/{package.blood,package.lock,main.blood,raster.blood,raster_tests.blood,bench.blood,p0_ui.blood,p0_ui_tests.blood,p0_upload.blood,upload_pattern.blood,upload_cache.blood,upload_tests.blood,upload_pattern_tests.blood,upload_cache_tests.blood}`
- Artifacts under the same scratch `out/`: `p0-raster.png`, `p0-ui`, `p0-upload`, `p0-upload.png` (root screenshot), logs.

Repo (this commit):
- `tools/corpus/run.py`
- `tools/requirements.txt`
- `tools/env_note.sh`
- `docs/phase0/reports/round1-software-engineer.md`

## EVIDENCE

Environment (one line):

```
env: cpu=Intel(R) Core(TM) i7-8700K CPU @ 3.70GHz nproc=12 ram_gb=15.3 kernel=7.4.0-5-cachyos governor=powersave blood=blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a) poppler=pdftoppm version 26.12.0 commit=c1f611a80207b8a3c0b45b843a247aab6ccd961f date=2026-12-31T21:14:00Z display=wayland=none x11=none session=unknown
```

### P0-RASTER — PASS

```
$ cd ~/.hermes/cache/scratch/heme-phase0-probe
$ blood check
ok: check
$ blood lint
ok: 0 lint findings
$ blood test
ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0
$ blood run phase0_probe.main
p0-raster: wrote out/p0-raster.png
$ sha256sum out/p0-raster.png
dc331aa9bc1109e0560829936db88411c685b40683ef56be33a9394aa26b75f8  out/p0-raster.png
$ file out/p0-raster.png
out/p0-raster.png: PNG image data, 1024 x 1024, 8-bit/color RGBA, non-interlaced
```

Probe tests (titles): cubic-fill centre exact; AA fractional edges 0.75/0.25 coverage → alpha 191/64 ±2; stroke opaque core + transparent surroundings; clipped layer leaves outside pixels untouched; gradient ramp at three x positions ±1/255; masked red 50% over white → (255,127,127) ±2; small-canvas mask+`composite_layer`; fused `composite_masked` agrees with `mask_layer`+`composite_layer` ±1; blit premultiply/source-over; undersized blit rejected without touching destination; two PNG renders byte-equal.

Bench (`blood bench -k fill --samples 30 --save phase0` and `blood bench --samples 30`):

```
name                                     median ns/iter  p95 ns/iter     MB/s  peak RSS
---------------------------------------------------------------------------------------
phase0_probe.bench.bench_blit                   1454709      1490155    720.8   4.5 MiB
phase0_probe.bench.bench_fill_large              112674       115788  37225.0   6.5 MiB
phase0_probe.bench.bench_fill_small              2564.4       2676.5   6389.0   6.5 MiB
phase0_probe.bench.bench_fill_solid              40236        42154  26060.5   6.5 MiB
phase0_probe.bench.bench_mask_composite          332967       350022   3149.2   5.5 MiB
phase0_probe.bench.bench_stroke                  145101       151526        -   6.5 MiB
```

Derived against PLAN targets:
- large fill (1024×1024 px): 8,875 fills/s = **9,306 Mpixel/s** (target ≥100 Mpixel/s — met)
- 64×64 small fill: **389,955 fills/s** (target ≥500k small fills/s — **missed**, 2.56 µs/fill; reported per R0-5, not an auto-fail)
- 512×512 solid fill: 24,853 fills/s = 6,515 Mpixel/s
- stroke (cubic rounded rect, width 12): 6,892 strokes/s
- blit (512×512 straight RGBA): 687 blits/s = 180.2 Mpixel/s
- mask composite (512×512): 3,003 composites/s = 787.3 Mpixel/s

### P0-UI — PASS

`Window.screenshot` returns false on this host (known host behavior); external capture was used for P0-UPLOAD. `DISPLAY=:20` needs the bot-desktop `XAUTHORITY` in this shell:

```
$ DISPLAY=:20 XAUTHORITY=/home/sheppe/.hermes/bot-desktop/Xauthority timeout 20 ./out/p0-ui
exit=0
p0-ui: screenshot unavailable on this host
p0-ui: closed cleanly (quit_requested=true)
```

Builds: `ok: built phase0_probe.p0_ui.main -> out/p0-ui`. Headless test proves Escape → delayed quit timer → `quit_requested`.

### P0-UPLOAD — PASS (recorded target misses flagged)

Screenshot (captured externally while the window was open):

```
$ DISPLAY=:20 XAUTHORITY=... /usr/sbin/import -display :20 -window root out/p0-upload.png
$ file out/p0-upload.png
out/p0-upload.png: PNG image data, 1440 x 900, 8-bit/color RGB, non-interlaced
$ sha256sum out/p0-upload.png
ce9e19385b00f1cb5296f8783c3fdd105e056b939b9dee02bf323cae0374b52e  out/p0-upload.png
```

The screenshot shows the "Heme P0-UPLOAD" window with the 4-quadrant page texture (orange/mint/blue/cream quadrants; the 1 px checker is below the root-capture downscale). Run:

```
$ DISPLAY=:20 XAUTHORITY=... ./out/p0-upload
exit=0
p0-upload: pixel_size=0x0 host_handle=4294967297
p0-upload: screenshot unavailable on this host
p0-upload: frames=1967 ticks=1964 scroll_y=5024000
p0-upload: frame_work_ms p50=0.00218 p99=12.477265 frame_interval_ms p50=22.342567 p99=29.764575
p0-upload: uploads=100 replaces=100 replace_allocations=0 releases=100 live=0 balanced=true
p0-upload: upload_ms max=11.347214 mean=9.83399495 replace_ms max=11.261395 mean=9.84843742
p0-upload: none_returns=0 none_draws=0 steady_alloc_delta=0 alloc_flat=true
```

- 100 synthetic pages traversed to the list end (`scroll_y=5024000` = max offset); 100 uploads, 100 refreshes via `replace_image`, 100 releases, live 0, balanced, zero `ImageId.none()` returns or draws.
- Frame work (draw + uploads + view build): p50 0.002 ms, **p99 12.48 ms** (target p99 ≤16 ms — met). Present-to-present interval p50 22.34 ms / p99 29.76 ms (16 ms timer pacing + draw).
- 1224×1584 upload: mean **9.83 ms**, max 11.35 ms (target ≤8 ms — **missed** with this pattern/host; replace mean 9.85 ms, max 11.26 ms; recorded for gate report).
- Heap allocs flat after 256-frame warm-up: `steady_alloc_delta=0` over ~1711 steady frames (~38 s; total run ~44 s). Note: with an earlier 8-frame warm-up the probe saw a single one-time allocation (`delta=1`) during cache initialisation; warm-up was raised to cover cache fill/eviction warm-up, after which the steady window is exactly 0.
- Build: `ok: built phase0_probe.p0_upload.main -> out/p0-upload`. Headless tests cover pattern bytes, LRU eviction/accounting, refresh flag, FakeShell render, zero-alloc warm scroll (`@budget(max_heap_allocs: 0)`), and Start/Tick/timer scroll-to-end.

### P0-HARNESS — PASS (synthetic self-test; private corpus run is coordinator's)

```
$ python3 -m py_compile tools/corpus/run.py
py_compile-ok
$ python3 tools/corpus/run.py selftest
selftest: PASS ppm parser
selftest: PASS metric math
selftest: PASS flat blocks
selftest: PASS triage cluster math
selftest: PASS edge-only shift
selftest: PASS structural failures
selftest: PASS report guard
selftest: PASS label assignment
selftest: PASS ci guard
refs: label=B1 pages=1 dpis=1 generated=1 cached=0
compare: label=B1 page=1 dpi=72 status=ok pass=true verdict=pass mae=0.0000 p99=0.00 gt32=0.000000 gt128=0.000000 flat_pass=1.0000 elapsed_ms=22.2
compare: run=selftest pages=1 passed=1 failed=0 timeouts=0 errors=0
selftest: PASS synthetic corpus end-to-end
selftest: 10/10 passed
$ CI=true python3 tools/corpus/run.py selftest
exit=2
corpus: error: refusing to run while CI is set; pass --allow-ci for an explicit local override
$ CI=true python3 tools/corpus/run.py selftest --allow-ci
selftest: 10/10 passed
exit=0
$ git ls-files '*.pdf' | wc -l
0
```

Self-test covers: strict P6 PPM parser (comments accept; P3/maxval/truncated/trailing/zero/no-terminator reject), exact metric math (identical / uniform +4 / p99), 16×16 flat-block counting and failure, 8-connected cluster stats and bbox/area/max/mean/edge-share, edge-only shifted-rect → `known_diff_candidate` with non-edge metrics zero, blank-page and dimension-mismatch bugs, report guard rejecting paths/`.pdf`/manifest names/short-stem false-positive/hashes without echoing the value, label assignment (21/24/4 + mismatches), CI guard, and a synthetic 3-PDF (21/24/4 pp) `init` → `refs` (real `pdftoppm`) → `compare` (stub renderer) → `report` path with manifest-name leak refusal. No private data touched; outputs in temp dirs.

Repo hygiene at commit time: only `tools/corpus/run.py`, `tools/requirements.txt`, `tools/env_note.sh` and this report are staged; `__pycache__` removed and not committed; no PDFs, binaries, screenshots or corpus data in the repo.

## QUESTIONS

- None blocking. Two probe metrics missed their PLAN targets and are recorded for the gate report per R0-5 / owner discretion: `bench_fill_small` 390k fills/s vs ≥500k; 1224×1584 `upload_image` mean 9.8 ms vs ≤8 ms.
- `Window.screenshot` returns false on this Linux host; external `import` root capture was used for screenshot evidence (coordinator already noted this host behavior).

## NEXT

1. Coordinator: run the private-corpus path on this commit: `HEME_CORPUS_DIR=<dir> python3 tools/corpus/run.py init`, `refs`, then `compare --heme-bin <heme>` (Phase 1 renderer does not exist yet; Phase 0 uses `refs` + synthetic/stub validation per R0-3), `report`; record labels/numbers only.
2. Application-tester: independent re-run of the scratch `blood check/lint/test`, P0-RASTER probes + bench, DISPLAY=:20 P0-UI/P0-UPLOAD, and `run.py selftest` on this commit; sign `docs/phase0/ACCEPTANCE.md`.
3. Coordinator/owner: Phase 0 gate report (`docs/phase0/PHASE0_REPORT.md`) with the two recorded target misses flagged.
