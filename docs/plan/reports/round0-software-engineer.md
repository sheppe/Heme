# Round 0 — software-engineer report: Heme technical plan review (Blood 0.0.28)

Evidence base: `blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a)`; throwaway package `~/.hermes/cache/scratch/heme-probe/pk` (all deps locked, `blood check` ok) and `.../layout/heme` (module layout probe). Sources read from `~/.cache/blood/v1/pkgs/` (`ui` 7cda25d0…, `svg` 5ee21768…, `pdf` c15d46d3…, `text.font` 84a9ded4…). Nothing in this report comes from the private corpus.

## 1. Blood toolchain sanity — PASS

**One package `heme` (recommended, verified).** `blood new heme`, root `package.blood`, `entry: "heme.main"`, subfolders keep the root package and carry dotted namespaces: `doc/doc.blood` → `namespace heme.doc`, `raster/raster.blood` → `namespace heme.raster`. Probe: `doc/`, `content/`, `probe/` with `namespace heme.*` and `*_tests.blood` → `blood check` = `ok: check`; `blood test` = `picked=1 executed=1 passed=1`. Do **not** add nested `package.blood` files: `doc/package.blood` (`name: "heme.doc"`) passes `check` but root `blood test` then reports `refused : no matching tests / picked=0` — sub-packages fall out of the root test scope unless a `workspace.blood` lists them, and each would repeat `deps`/`caps`. Split into `heme.*` packages only where a distinct capability/FFI boundary appears (none is planned for v0.1).

**Manifest** (verified: `blood pkg lock` → `pkg: 6 verified dependencies`; `blood pkg add` accepts one name per call):
```blood
Package {
    name: "heme"
    entry: "heme.main"
    caps: [.Fs, .Stdio]                       // CLI reads the file; add .Env if recents/harness needs env
    deps: [
        Dep { name: "pdf", source: .Blood },
        Dep { name: "svg", source: .Blood },
        Dep { name: "image", source: .Blood },
        Dep { name: "text.font", source: .Blood },
        Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] },
        Dep { name: "ui.app", source: .Blood, allow_ffi: true },
    ]
}
```
- `ui` needs `allow_ffi: true` + `allow_callbacks: ["blood_ui_live_relayout_cb"]` on its **Dep edge**; `ui.app` needs `allow_ffi: true`. With `ui` as a direct dep, no `Grant` is written (a `Grant { via: ["ui.app","ui"] }` would fail `pkg lock`). `blood pkg add ui.app --dry-run` suggests that Grant only for the `ui.app`-only case.
- **Drop `motion`**: it is choreography (`Knot`/`Mark`/`Pulse`/`Reach`/`Ease`); the viewer's motion needs are already in `ui` (`v.spring`, `v.spring_size`, `Style.transition`, overscroll/fling in `ui.overscroll`).
- Hand-editing `deps` without `blood pkg lock` → `error: package.lock: external dependency 'pdf' … needs blood pkg lock`.
- `caps` on the root only limits what Heme itself may use; tests get `test_caps` if ever needed. `std.sys.Fs.read` needs `needs { std.sys.Fs }` on the calling fn and `provide { std.sys.Host }` at `main`.

**Tests.** Sibling `foo_tests.blood` next to `foo.blood`, same `namespace`, `test "title" { … }` blocks (no `Batch` needed for a single package; `blood test` picks them). A test title is a **named item in the namespace**: `test "area"` beside `fn area` → `duplicate_definition: heme.doc.area is declared in doc/doc.blood and doc/doc_tests.blood`. Use sentence titles. `blood test` exits 2 on 0 matches.

**CLI shape.** One `pub fn main() -> u8` (`heme.main`) dispatching `render`/`info`/viewer on `std.os.args()`; `blood build heme.main -o ./heme`. There is no need for several `main`s.

**Worker model expressible.** `PoolTasks` in `main`/tests via `provide { std.tasks.PoolTasks }`; any fn calling `std.tasks.par_*` must carry `needs { std.tasks.Tasks }` (probe diagnostic: `service_wiring … this call needs std.tasks.Tasks`). `std.sync.Channel<T>` works (probe test passed 8/8 tiles). `par_for(0..n)` ranges are `u64` (`type_mismatch: expected u64, found u32` on a `u32` bound).

## 2. Work-package review and re-slice

Problems in PLAN §5: (a) 1.1 bundles document, tokenizer, four filters and inline images — three testable layers in one; (b) 1.3 rasterizer is under-specified: the display-list **contract** is the riskiest interface and has no owner; (c) 1.5 fonts is 3–4× any other WP (four font technologies + glyph cache); (d) 1.7 hides two different mechanisms (constant alpha/group compositing vs luminosity soft masks, which need a mask pipeline); (e) nothing owns the **synthetic fixture generator** that 1.9 and every pixel test depend on; (f) 1.8 CLI is tiny and should carry the determinism/scale flag work, not stand alone late.

**Dependency order** (1.1 → 1.2 → 1.3 → 1.4/1.6 → 1.5a/1.5b → 1.7 → 1.8/1.9), with split and one-line DoD:

| Order | WP | Deliverable | Definition of done |
|---|---|---|---|
| 1 | 1.1a | `doc` + `filters`: xref/objstm/page tree, inherited boxes/rotate, content-stream assembly, ASCII85/RunLength/LZW, DCT→`image.jpeg_decode`, predictor hooks, inline-image byte scanner | `blood test` on synthetic PDFs: boxes/rotate/resources/stream decoding for every corpus-profile filter; every failure is a `fails` value, never a trap |
| 2 | 1.1b | `content` tokenizer + operator table | tokenizer round-trips a synthetic stream of every Tier-1 operator + inline image; unknown operators yield a recorded token, not an error |
| 3 | 1.1c | `fixtures` (dev generator, Blood or `tools/`) | 40+ tiny synthetic PDFs under `tests/fixtures/` cover every Tier-1 feature; `git ls-files '*.pdf'` shows only `tests/fixtures/**` |
| 4 | 1.2a | `interp` state machine: q/Q/cm, paths m/l/c/v/y/re/h, paint ops, colours, clip W/W*, ExtGState (alpha, line state), Forms, display-list builder | display list for fixture pages is byte-identical on re-run and every op maps 1:1 to a test assertion |
| 5 | 1.2b | text state: BT/ET/Tf/Tm/Td/TD/T*/TL/Tc/Tw/Tz/Ts/Tr/Tj/TJ/'/`"` | glyph runs emitted with positions for Type 3, simple TrueType and CID fixtures; `W`/`W*` clipping carried on the run |
| 6 | 1.3a | `raster` core: tile surface, clip stack (rect clip + coverage masks), alpha, strokes (`expand_stroke`), premultiplied output, `canvas_into_surface` | pixel probes on synthetic paths: fills, strokes, even-odd, rect clip, path clip, soft-mask alpha all within tolerance |
| 7 | 1.3b | image blits + scaling + colour conversion (Gray/RGB/CMYK/1-bit/ImageMask) into the raster surface | 1×1, 2×2, scaled and masked blits match reference pixels; premultiply/unpremultiply round-trips |
| 8 | 1.4 | `images`: Flate raw/1-bit/stencil/ImageMask, DCT, inline fast path (predictors, strips, stencils), image cache keyed by (obj, scale) | profile-B gadget: 18,919 inline images on one page decode + blit under the render budget; decoded image cache hit = 0 allocs |
| 9 | 1.6 | `patterns`: tiling cell render + reuse, shading type 1 (function-based) and type 2 (axial), shading patterns | a page-sized tiling pattern renders once per (page, scale); gradient ramp probes match analytic values |
| 10 | 1.5a | `fonts` small: Type 3 CharProcs (compiled path/glyph cache), simple TrueType via `text.font` + Widths + Differences→GID, `text.font.Store` ownership | glyph fixtures: Type 3 + TrueType strings draw at the pen positions the widths predict; per-glyph cache hit = 0 outline calls |
| 11 | 1.5b | `fonts` large: Type 0 CID TrueType (Identity-H, CIDToGIDMap, W/DW), Type 1C CFF parser + Type 2 charstring interpreter | CID and CFF fixture strings match reference glyph shapes within tolerance; unsupported charstring ops fail the glyph, not the page |
| 12 | 1.7a | transparency groups + constant alpha (`ca`/`CA`, Form group layers, `composite_layer`) | a group with alpha blends as one layer, not per-object; probes on nested groups |
| 13 | 1.7b | luminosity soft masks (mask render → alpha scale → composite) | mask fixture suite: 0/50/100 % masks, inverted `/Decode`, masks in pattern resources (profile-A shape) |
| 14 | 1.8 | CLI `heme render FILE --page N --dpi D -o out.png`, `heme info FILE`, `--tile WxH`; deterministic output | same input + flags → identical PNG hash twice; `heme info` prints page count, box, rotate without rendering |
| 15 | 1.9 | corpus acceptance run + report | every page of the three profiles renders without crash/trap, within agreed tolerance, median time below Poppler baseline; numbers in `docs/phase1/PHASE1_REPORT.md` |

Phase 2 re-slice (keep 2.1–2.5, add one): **2.1a** layout/zoom/rotate model + `ui.VList` height table (pure, headless-testable) → **2.1b** doc open/close & page-list binding → **2.2a** worker scheduler + cancellation generation counter + channels → **2.2b** texture LRU with byte budget + upload/release on the UI thread → **2.3** chrome/input → **2.4** file open/recents/picker → **2.5a** headless `Tape`/`FakeShell` tests, **2.5b** real-window captures. 2.2a and 2.2b must be separate: one is threaded correctness, the other is GPU resource accounting, and the second can only be proven on a real window.

## 3. Blood traps that will bite this code

| Trap | Symptom / rule | Idiom |
|---|---|---|
| No `let mut` | `let` is already mutable; `i += 1` fine | `let n: u64 = 0` |
| Call-site conventions | callee convention wins; annotating `mut`/`move` wrongly → `convention_mismatch`; `moved_read_param` | repeat `mut`/`move` at call sites (dot receiver automatic); add `move` only for sinks |
| `v[i]` traps | `bounds_check` trap; `Vec.get` clones/fails `NotFound` | `get_view(i)` for borrow, `get_cloned(i)` for owners, `std.buf.get` for slices; `v.len()` |
| `s[a..b]` traps | `utf8_boundary` on `str` | operate on `[u8]` (`s` as `[u8]` once via `let b: [u8] = s`) — PDF bytes are never UTF-8 |
| Views don't own | `view T` dies with lender; `view_escapes`; arena slices can't leave `provide { std.mem.Arena }` | PDF working data uses owned `Vec<u8>`/`Bytes`; `.to_owned()`/`.to_vec()` at boundaries; `text.font.Store` owns font bytes (a `Face` is `from { bytes }`) |
| No imports | only `@prelude` is bare (`Vec`, `Option`, `Result`, `Map`, `Box`, `Ordering`, `NotFound`) | full paths `std.sys.Fs`, `svg.raster_fill_solid`, `heme.raster.tile`; `blood show --docs SYM` for signatures |
| Closures | stored `fn(T) -> R` cannot capture; literals go straight into calls; `layer` can't capture `mut` | pass `{ x => … }` inline; keep callbacks as top-level fns; `needs` functions called from callbacks need inline closures |
| `fails`/`needs`/`provide` | `fail .Bad { at: 0 }` picks the unique variant; enum error patterns must name a variant; `catch` guards are read-only; `defer` skips traps | `enum ParseError { BadXref { at: u64 }, UnsupportedFilter }`; `try { f()? } catch { _ => v }`; `_ => ?` to re-raise; `main() -> u8`, print with `std.sys.Stdio.eprintln` |
| `?` on Option vs Result | `?` on `Option` only in Option-returning fn | `?? d` defaults |
| Overflow | release keeps checks; `+ - *` trap `integer_overflow`; `.to_u64()` wraps | clamp with `std.num.max`/`clamp`; `@overflow(wrap)` only on proven-tight pixel/coverage loops (svg does this) |
| `@budget` | traps `heap_budget_exceeded` on the offending alloc; stops inlining | put `@budget(max_heap_allocs: 0)` on private test wrappers only, never hot leaves |
| SIMD | `std.simd.u32x8` / `u8x32`, default target x86-64-v3 (AVX2) | use for coverage blits/blends; keep a scalar reference fn and a test comparing both |
| `Map`/`Set` | unseeded, insertion-ordered, `get` clones | `get_view`; `std.SecureMap` only for untrusted keys (not PDF keys) |
| `for` loops | `for x in v` borrows; `match` copies enum payloads; no `iter()` | `for i in 0..n`, `v.get_view(i)`; `match move x` for owned enums; avoid recursive enum payloads (use `Vec` arena + indices) |
| `PoolTasks` workers | 8 MiB stacks; only `shareable` services/state reachable — most `std.sys`/`std.os` I/O is not | read the file bytes on the UI thread; workers get owned page slices (`Vec<u8>` moved into the job) or an index range into a `Shared` buffer; results over `Channel<T>` |
| `Channel<T>` | linear MPMC; `send` blocks; close before join | `try_send`/`try_recv` for the UI loop, `Channel.close`, drain with `close_drain`/`into_vec`; bounded output before joining blocked senders |
| `Shared<T>` | linear atomic-RC: `new_mutex`, `with_mutex`, `release_mutex`; `x.share()` inside `fork` | one `Shared` document handle shared to workers; never a raw view into a `Vec` that the UI thread may grow |
| `shareable extern service` | only for thread-safe C handles; not applicable | Heme is pure Blood: 0 FFI edges outside `ui`'s toolchain-owned shim |
| `test` title collision | test blocks are namespace items | sentence titles, never reuse a function name |
| `blood test` scope | nested `package.blood` or `tests.blood` outside package drops out of root runs | one package; `blood test` after each WP |
| Lints/style | `/* */` refused; one statement/line; no `String`/`as`/`dyn`/`::`; `pub` on exports and fields (bare items are public today) | `"$x"`/`"${a.b}"`, `x.to_u64()`, `priv` for internals, `///` docs |

## 4. Phase 0 probes made concrete

All probes live in a scratch package (never committed). Record output in `docs/phase0/PHASE0_REPORT.md`.

**P1 — UI window on this machine.** Prerequisite (owner, D7): wgpu-native v29 headers + lib into `/usr/local` (`include/webgpu`, `lib/libwgpu_native.so`), `ldconfig`; Clang 19+, Vulkan driver, Wayland/XCB/xkbcommon/FreeType/HarfBuzz/Fontconfig dev packages. Without it `ui.run`/`ui.app.run` return `2` and print "built without the wgpu-native v29 renderer"; the README non-root `BLOOD_CC` wrapper is refused for fetched packages (issue #5959).
Steps: scratch `package.blood` with `ui`/`ui.app` edges as in §1 → `blood build pk.main -o ./p1` → run it on the desktop (`DISPLAY`/`WAYLAND_DISPLAY` set). Minimal main: `pub fn main() -> u8 { provide { ui.WindowHost } { ui.app.run("p1", 320.0, 200.0, State {}, draw, on) } }`; `draw` renders `v.text("hi", "p1", ui.StyleId.none())`.
PASS = window appears, `blood build` exits 0, process exits 0 within 5 s of a scripted close, `blood check`/`lint` clean. FAIL = no window → re-plan the viewer before Phase 1.

**P2 — Image upload seam (real window) + loop.** Use `ui.run`'s template verbatim (`pkg/ui/window/run.blood` 290–323): `let sh = ui.Window.open(900.0, 700.0, "p2", ui.tokens.Theme.Dark, ui.SurfaceMode.Standard {})`; `if !sh.is_open() { return 2u8 }`; `defer sh.close()`; `let scene = ui.Scene.new<Msg>(900.0, 700.0)`; `let (drv, pump) = ui.engine.RunDriver.begin(mut sh, mut scene, 16u64)`; loop on `pump`: `.Done => break`, `.Draw => { draw(mut state, mut scene.draft, mut sh); let (d, p) = ui.engine.RunDriver.after_draw(move drv, mut sh, mut scene, 16u64); … }`, `.On { msg } => { let sink = dispatch_prepare(mut scene); let sink2 = on(mut state, move msg, move sink); dispatch_enqueue(mut scene, move sink2); pump = drv.after_on(mut scene) }`; `defer { if !done { drv.abort(mut scene) } }`. Inside `draw`: first time `let id = sh.upload_image(rgba.view_of(), w, h)` (returns `ImageId.none()` if headless/closed — `replace_image` checks `host == 0`); each page `id = sh.replace_image(id, rgba, w, h)`; on eviction `sh.release_image(id)`. Draw with `v.list("pages", ui.Box { w: .Fill, h: .Fill }, at: list.shown()) { mut v => v.image("p$i", ui.Size { w: pw, h: ph }, ids[i]) }` inside `v.scroll` if a single scroll container is used; heights via `ui.VList.from(cap, 0, heights, heads, 0.0, 0.0)`/`push(h, true)`/`scroll_to`.
PASS = RGBA test pattern (e.g. 4 colour quadrants + 1 px checker) visible; wheel scroll through 100 synthetic pages (same pattern, distinct hues) with no `ImageId.none()` draws; wall-clock per frame p50/p99 recorded (target p99 ≤ 16 ms scroll, upload of a 1224×1584 page texture ≤ 8 ms); 30 s scroll → `std.perf.heap_allocs()` flat in steady state (warm two frames first) and `release_image` count == `upload_image` count on exit. `Window.screenshot("/tmp/…png")` (takes a path, returns bool) is the capture evidence; `Window.pixel_size()` (0 headless) confirms GPU target.
Headless coverage (no wgpu): `ui.FakeShell {}` + `ui.OutlineText {}` + `ui.Scene.open<Msg>(cap, vw, vh)`; `Scene.step_with(mut w, app, mut shell, text, draw) -> FrameKind`; `Scene.input_with(mut w, mut app, ev: ui.Input, draw, on)`; `ui.Tape { steps }` + `Tape.run_with(...) -> TapeRun { kinds, allocs, a11y }` gives per-frame `FrameKind` and heap-alloc counts (a `Paint`-only frame must have allocs 0). `FakeShell` counts presented/quads/runs/strokes/fullscreens and implements `ui.engine.Backend`, so it covers layout, `ListAt` windows, key routing (`v.key`) and alloc regressions — not pixels, not uploads, not `v.image` GPU ids.

**P3 — Rasterizer proof.** Scratch bench + test: build a 1024×1024 `svg.Canvas` (`svg.canvas_try_new`), `svg.PathBuf` cubic rounded-rect, `svg.raster_fill_solid(mut c, path, tf, svg.FillRule.NonZero, svg.pack_premul_rgba(svg.rgba(r,g,b,a)), mut sc)`; stroke via `svg.expand_stroke(src, st, tol, mut ssc, mut out)` then fill; gradient via `svg.raster_fill_gradient` + `svg.prepare_linear_gradient`; `svg.canvas_into_surface(canvas)` → `image.png_encode(surface)` → write file. Extension proofs (D6 allowed: vendored copy in `raster/`, MIT attribution): (a) rect clip — widen `priv raster_fill_solid_clipped`/`ClipRect` in the vendored copy (public `raster_fill_solid` is just the full-canvas wrapper); (b) path clip and luminosity mask — **no fork needed**: every fill is coverage-scaled then `blend_over_inv(dst, src, 255 - sa) = src + scale_premul(dst, …)`, so filling `0xFFFF_FFFF` into a *cleared* `Canvas` yields `alpha == coverage` exactly; intersect clips by multiplying alphas, mask a layer by scaling its premultiplied alpha; `composite_layer(dst, src, opacity)` covers constant-alpha groups; (c) blit — `image.Image` straight RGBA8 → premultiply into `Canvas.pixels` (fields are `pub`).
PASS = pixel probes: centre pixel exact, AA edge within ±2/255, clip region untouched (0 alpha outside), gradient ramp within ±1/255, mask blend within ±2/255. Microbenchmark: `pub fn bench_fill_solid(mut b: std.perf.Bencher) -> u64` and `bench_fill_large`, `bench_fill_small` (64-px rects), `bench_stroke`, `bench_blit`, `bench_mask_composite`, each reporting ops/s; `blood bench -k fill --samples 30 --save phase0`. Budget math: profile-A page = 1.5k–18k ops, 4–8k `re`+`f` rects at 1224×1584 (72 dpi ⇒ ~510×660 pt screen scale ≈ 1×) — if small-rect fills cost ≥ 2 µs each, 8k rects alone are 16 ms; target ≥ 500k small fills/s (~2 µs) and ≥ 100 Mpixel/s for large fills, and record fills/sec so Phase 1 can multiply by the op histogram.

**P4 — Corpus harness.** `tools/corpus` (dev-only Python, gitignored outputs): reads `HEME_CORPUS_DIR` (must be set; never a hard-coded path), `pdftoppm -r 72 -r 144` PPM references into `.corpus-cache/<hash>/`, `heme render --page N --dpi D -o …` renders, metrics per page (MAE, p99, share of pixels beyond threshold, structural probes), timings median of ≥3, writes `docs/phase1/PHASE1_REPORT.md` tables with numbers only. PASS = runs end-to-end on the three profile PDFs, `.corpus-cache/` and `corpus/`/`private/` remain untracked, `git ls-files '*.pdf'` lists only `tests/fixtures/**`.

## 5. Top five technical risks

1. **Worker data ownership in Blood.** Workers can't read files (`std.sys` I/O is not shareable) and views can't cross threads; a naive `&[u8]` page slice will not compile or will force clones. Mitigation: UI thread reads the whole PDF once into a `Vec<u8>`; jobs carry `(doc handle, page index)` plus owned copies only of the page's content-stream bytes; decoded page results move back as `Vec<u8>` over `Channel`; prove with a Phase 0/2.2a probe that `par_map` over page indices compiles and allocates flat.
2. **The display-list contract (1.3a) is the hinge.** Interpreter (1.2), rasterizer (1.3), caching (2.2) and Type 3 glyph reuse all key off it; changing it late rewrites three WPs. Mitigation: freeze a versioned `dl.blood` (op enum + glyph-run struct) in WP 1.2a with a golden serialization test before any raster code lands, and treat additions as additive variants only.
3. **Soft masks + transparency groups are two pipelines.** Luminosity masks need a mask render → per-pixel alpha scale → composite; constant alpha is a layer opacity. Conflating them (as PLAN 1.7 does) under-sizes the work and mis-orders it behind patterns (profile A carries soft masks inside *pattern* resources). Mitigation: split 1.7a/1.7b, build the mask primitive in 1.3a (coverage-mask canvas from the white-fill trick), and gate 1.6 on 1.7a.
4. **Type 1C/CFF Type 2 interpreter is a schedule sink.** `text.font.outline_into` fails `.UnsupportedOutline` for Cff/Cff2 and `pdf` gives no CMap/CID helpers; the corpus has small CFF subsets but the interpreter (subrs, hints skipping, flex, seac-less) is unbounded. Mitigation: own WP 1.5b behind 1.5a; bound it to the op set seen in fixtures; on unknown charstring op fail the glyph not the page, record it in the report; if it slips, ship v0.1 with CFF glyphs skipped and an explicit known-issue.
5. **Texture upload seam and memory ceiling.** `replace_image` needs the live `Window`; `upload_image` silently returns `ImageId.none()` when headless, so regressions are invisible in tests; and a 100-page scroll at 144 dpi with a naive cache is > 2 GB. Mitigation: P2 in Phase 0 before any viewer code; a `TextureCache` type that owns `ImageId`s and a byte budget (default 256 MiB, LRU, release on evict and on exit), with a `debug_assert`-style test that every `upload_image` is paired with a `release_image`; headless tests assert the `Tape` alloc counts stay 0 on scroll frames.

**Rulings carried in:** D7 = blocking owner prerequisite for P1 (not resolved here); D6 = vendoring/widening `svg` rasterizer code allowed, prefer public-API wrapping, keep MIT attribution, isolate in `raster/`; layout = one `heme` package for v0.1.
