# Phase 0 — Feasibility gate report (Heme)

Date: 2026-12-31 (UTC) · Coordinator: Ipa · Phase: 0 (blocking gate)
Scope: `docs/phase0/PLAN.md` (four probes, rulings R0-1..R0-6) · Settled commits: `b976f4d` (probe report + harness), `57c55eb` / `c1f611a` (log)
Gate verdict: **PASS — signed**. All four probes pass; independent `application-tester` verification on `29dd43a` signed in `docs/phase0/ACCEPTANCE.md` (commit `99598d6`, report `docs/phase0/reports/round1-application-tester-verification.md`): open P0/P1 = 0, open P2 = 2 (non-blocking). Two bench/upload targets missed and recorded as FLAGs per R0-5 (owner call, not probe failure). **Phase 1 must not start without explicit owner approval.**

## 1. Result at a glance

| Probe | Verdict | Key evidence |
|---|---|---|
| P0-RASTER (pure-Blood `svg` raster core) | **PASS** | `blood check` ok · `blood lint` 0 findings · `blood test` 19/19 · 1024×1024 RGBA PNG emitted and byte-stable · pixel probes within tolerance |
| P0-UI (`ui` window lifecycle) | **PASS** | `blood build` ok · window opens on `DISPLAY=:20` · scripted Escape → clean quit, exit 0 |
| P0-UPLOAD (`Window` + `Scene` + `RunDriver`, 100 pages, texture cache) | **PASS** (2 FLAGs) | 100 pages scrolled, 100 uploads / 100 replaces / 100 releases balanced, 0 `ImageId.none()`, p99 frame work 12.6 ms, heap flat (`steady_alloc_delta=0`), screenshot captured; FLAGs: upload mean 9.9 ms (>8 ms target), small-fill bench <500k/s |
| P0-HARNESS (`tools/corpus` dev harness) | **PASS** | selftest 10/10 · CI guard exit 2 · `init` on private corpus → labels A1/A2/B1 (21/24/4 pp) · 98 Poppler refs (72 + 144 dpi) · stub-renderer compare 98/98 → guarded report · zero private names/paths/PDFs tracked |

## 2. Environment

```
cpu=Intel(R) Core(TM) i7-8700K CPU @ 3.70GHz nproc=12 ram_gb=15.3
kernel=7.4.0-5-cachyos  governor=powersave
blood=blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a)
poppler=pdftoppm version 26.12.0 (commit c1f611a80207b8a3c0b45b843a247aab6ccd961f)
renderer=wgpu-native v29.0.1.1 in /usr/local (owner D7 install): /usr/local/include/webgpu/{webgpu.h,wgpu.h}, /usr/local/lib/libwgpu_native.{so,a}
display=bot desktop X11 :20 (Xauthority /home/sheppe/.hermes/bot-desktop/Xauthority); Wayland none
```

Notes: `/usr/local/lib` is not in this host's `ld.so.conf`, so `ldconfig -p` does not list `libwgpu_native`; the Blood `ui` package links with `-L/usr/local/lib -Wl,-rpath,/usr/local/lib`, so the probe binaries resolve it at runtime (verified by the runs below). `Window.screenshot` returns false on this Linux host (`screenshot unavailable on this host`); screenshot evidence was captured externally with ImageMagick `import -display :20 -window root`.

## 3. P0-RASTER — PASS

Scratch probe package (never committed): `~/.hermes/cache/scratch/heme-phase0-probe/` (`package.blood` with `pdf`, `svg`, `image`, `text.font`, `ui`, `ui.app`; 16 locked deps).

```
$ blood check
ok: check
$ blood lint
ok: 0 lint findings
$ blood test
ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0
$ blood run phase0_probe.main
p0-raster: wrote out/p0-raster.png
$ file out/p0-raster.png
PNG image data, 1024 x 1024, 8-bit/color RGBA, non-interlaced
$ sha256sum out/p0-raster.png
dc331aa9bc1109e0560829936db88411c685b40683ef56be33a9394aa26b75f8
```

Pixel probes (from `raster_tests.blood`, all executed): cubic-fill centre exact; AA fractional edges (0.75 / 0.25 coverage → alpha 191 / 64, ±2/255); stroke opaque core + transparent surroundings; clip leaves outside pixels untouched (alpha 0); linear gradient ramp at three x positions ±1/255; masked red 50% over white → (255,127,127) ±2/255; fused masked composite agrees with mask-layer + composite ±1; blit premultiply/source-over; undersized blit rejected without touching destination; two renders byte-equal (determinism).

Bench (`blood bench -k fill --samples 30`, coordinator re-run):

```
name                                 median ns/iter  p95 ns/iter     MB/s  peak RSS
phase0_probe.bench.bench_fill_large          102730       104958  40828.5   6.4 MiB
phase0_probe.bench.bench_fill_small          2636.1       4668.1   6215.3   6.4 MiB
phase0_probe.bench.bench_fill_solid           35857        38048  29243.2   6.4 MiB
```

Derived (coordinator run): large 1024×1024 fill ≈ 9,734 fills/s ≈ **10,200 Mpixel/s** (target ≥100 — met); 64×64 small fill ≈ **379,000 fills/s** (target ≥500k — **FLAG**, see §7); 512×512 solid ≈ 27,900 fills/s. Engineer's 30-sample run was 8,875 / 389,955 fills/s (within ~9% host variance). Full bench also recorded: stroke 6,892/s, blit 687/s (180 Mpixel/s), mask composite 3,003/s (787 Mpixel/s).

## 4. P0-UI — PASS

`Window.open` → `Scene.new` → `RunDriver.begin/after_draw/after_on` loop, title + text; scripted Escape → `Cmds.after(300 ms, Quit)` → `cmds.quit()`. Headless test covers key routing, timer arming, quit.

```
$ blood build phase0_probe.p0_ui.main -o out/p0-ui
ok: built phase0_probe.p0_ui.main -> out/p0-ui
$ DISPLAY=:20 XAUTHORITY=/home/sheppe/.hermes/bot-desktop/Xauthority timeout 20 ./out/p0-ui
p0-ui: screenshot unavailable on this host
p0-ui: closed cleanly (quit_requested=true)
p0-ui exit=0
```

Window opens on the bot desktop, exits 0 well within the 5 s budget. (Coordinator re-ran; engineer's run identical.)

## 5. P0-UPLOAD — PASS (2 FLAGs)

100-row `ui.VList` in `v.list` with `v.image`, 1224×1584 RGBA 4-quadrant + 1 px checker page textures, 6-slot LRU texture cache (`upload_image` on miss, one `replace_image` refresh per resident page, `release_image` on eviction and exit), tick-driven scroll to list end.

Coordinator re-run:

```
$ DISPLAY=:20 XAUTHORITY=... timeout 90 ./out/p0-upload
p0-upload: pixel_size=0x0 host_handle=4294967297
p0-upload: screenshot unavailable on this host
p0-upload: frames=1967 ticks=1964 scroll_y=5024000
p0-upload: frame_work_ms p50=0.002248 p99=12.62106 frame_interval_ms p50=22.527525 p99=30.231253
p0-upload: uploads=100 replaces=100 replace_allocations=0 releases=100 live=0 balanced=true
p0-upload: upload_ms max=11.939422 mean=9.91013773 replace_ms max=11.447558 mean=9.91475294
p0-upload: none_returns=0 none_draws=0 steady_alloc_delta=0 alloc_flat=true
p0-upload exit=0
```

Engineer's run: frames=1967, frame_work p50=0.00218 / p99=12.477 ms, interval p50=22.34 / p99=29.76, upload mean 9.834 / max 11.35, replace mean 9.848, identical counts and `alloc_flat=true`.

- 100 synthetic pages traversed to list end (`scroll_y=5024000`); 100 uploads == 100 releases, live 0; 0 `ImageId.none()` returns/draws.
- Frame work p99 **12.48–12.62 ms** (target ≤16 ms — met).
- Steady `std.perf.heap_allocs()` delta **0** after 256-frame warm-up (~1,711 steady frames; an earlier 8-frame warm-up saw one one-time cache-init allocation, warm-up raised to cover it).
- Upload time mean **9.83–9.91 ms** for 1224×1584 (target ≤8 ms — **FLAG**, see §7).
- Screenshot `out/p0-upload.png`: 1440×900 root capture, sha256 `ce9e19385b00f1cb5296f8783c3fdd105e056b939b9dee02bf323cae0374b52e`; visually confirmed: window titled "Heme P0-UPLOAD" showing the 4-quadrant page texture (orange / mint / blue / cream).

## 6. P0-HARNESS — PASS

Dev-only harness in repo `tools/corpus/run.py` (+ `tools/requirements.txt`, `tools/env_note.sh`); no private path or filename in tracked files.

Self-test (coordinator re-run):

```
$ python3 tools/corpus/run.py selftest   → selftest: 10/10 passed
$ CI=true python3 tools/corpus/run.py selftest → exit 2: refusing to run while CI is set; pass --allow-ci for an explicit local override
$ CI=true python3 tools/corpus/run.py selftest --allow-ci → 10/10 passed
```

Coordinator corpus run (private PDFs referenced only through `HEME_CORPUS_DIR` = a hidden staging directory of hard links outside the repo, neutrally named A1/A2/B1; labels/numbers only below):

```
$ HEME_CORPUS_DIR=<stage> python3 tools/corpus/run.py init
init: label=A1 profile=A pages=21 bytes=5245566
init: label=A2 profile=A pages=24 bytes=5982526
init: label=B1 profile=B pages=4 bytes=858113
init: 3 labels verified; manifest written

$ ... run.py refs --dpi 72,144
refs: label=A1 pages=21 dpis=2 generated=42 cached=0
refs: label=A2 pages=24 dpis=2 generated=48 cached=0
refs: label=B1 pages=4 dpis=2 generated=8 cached=0
```

- Manifest `.corpus-cache/manifest.json` (gitignored, 0600): labels A1=21 pp / A2=24 pp / B1=4 pp, 64-hex sha256 per label, bytes, profile; the `file` field carries only the neutral staged name (`A1.pdf`/`A2.pdf`/`B1.pdf`) — no private filename or path.
- References: 98 P6 PPM files at `.corpus-cache/ref/<label>/pNNN-{72,144}.ppm`; dims sampled across all three labels: 72 dpi 612×792, 144 dpi 1224×1584 (pages 1 and N each label).
- Pipeline evidence per R0-3 (no renderer exists yet): `compare --heme-bin <scratch stub that re-emits the reference>` → `compare: run=phase0-stub pages=98 passed=98 failed=0 timeouts=0 errors=0`; guarded report `report --run-id phase0-stub` → `.corpus-cache/report/phase0-stub.md` (`Pages: 98  Passed: 98  Failed: 0`; rows carry label/page/dpi/metrics only). Stub metrics are pipeline evidence only, not renderer quality.

Repo guards:

```
$ git ls-files '*.pdf' | wc -l            → 0
$ git ls-files | grep package.blood|package.lock → 0
$ git check-ignore .corpus-cache/manifest.json .corpus-cache/report/phase0-stub.md → ignored by /.corpus-cache/
$ git grep -i for the three source names, their folder names and the drive path → 0 hits
   (only "arena" hit = the memory-arena prose in docs/plan/reports/round0-software-engineer.md)
```

Probe package, binaries, PNGs, corpus cache, manifest and report stay outside the repo (scratch / `.corpus-cache/`).

## 7. Recorded target misses — FLAGs for the owner (R0-5)

| Item | Target | Measured | Status |
|---|---|---|---|
| 64×64 small fill | ≥500,000 fills/s | 379,000–389,955 fills/s (2.56–2.64 µs/fill) | **FLAG** — not a probe FAIL |
| 1224×1584 RGBA `upload_image` | ≤8 ms | mean 9.83–9.91 ms, max 11.35–11.94 ms | **FLAG** — probe PASS criteria only require recording |

Context: (1) the small-fill path is per-call overhead-bound (single-rect GPU-less raster; batching/rect-stream design from PLAN §4 is unstarted); (2) upload timing includes `wgpu_queue.write_texture` for 7.8 MB plus driver overhead and was measured with the 16 ms driver loop running. Neither blocks the gate per R0-5; the owner decides whether they are acceptable carry-overs into Phase 1's performance work.

## 8. Scope & privacy compliance

- **R0-1**: no `package.blood`/app code in the repo; probe package only in scratch. `git ls-files` = 18 files: `.gitignore`, `PLAN.md`, `docs/plan/**`, `docs/phase0/**`, `tools/**`.
- **R0-2 / D7**: owner installed wgpu-native v29 into `/usr/local`; probes run and pass.
- **R0-3**: renderer does not exist in Phase 0; harness end-to-end = init + refs on the private corpus + stub-renderer compare/report + selftest synthetic path.
- **R0-4**: private paths appear only in local shell commands; no private name, path, filename, hash or image in any tracked file (checked above).
- **R0-5**: misses flagged in §7.
- **R0-6**: independent tester re-run is next (see §9).

## 9. Next steps

1. ✅ `application-tester` verification round complete — tables re-run independently on `29dd43a`, `ACCEPTANCE.md` signed (`99598d6`), open P0/P1 = 0, open P2 = 2 (P2-1: `Window.screenshot` returns false on this host → external `import` capture used; P2-2: upload probe logs `pixel_size=0x0` while the window is live → do not use `pixel_size` as a GPU-target check in Phase 2). Both P2s are carried into Phase 2 planning.
2. **Owner gate decision (pending):** accept the two FLAGs in §7 and approve Phase 1 (PDF core renderer). No Phase 1 work starts before that.
