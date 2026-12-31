# Coding brief — software-engineer — Heme Phase 0 (round 1)

Repo: `/home/sheppe/projects/Heme`   Branch: `main`
Goal (verbatim): **Phase 0 feasibility gate for Heme — make the four probes (P0-RASTER, P0-UI, P0-UPLOAD, P0-HARNESS) real and runnable, with quoted evidence.**

## Context

- Owner approved `PLAN.md` v1.0 and **Phase 0 only**. Do not start Phase 1 work: no `package.blood` in the repo, no app code.
- Read first: `PLAN.md` §3.1 (manifest/package rules), §5 Phase 0, §6 (verification), `docs/plan/reports/round0-software-engineer.md` §1, §3, §4, `docs/phase0/PLAN.md` (Phase 0 scope, rulings R0-1..R0-6).
- D7 (wgpu-native v29 into `/usr/local`) is an **owner action still pending**. Do not attempt sudo or install anything system-wide. Your P0-UI/P0-UPLOAD code must build now; running it needs the renderer and may print the known headless message / exit 2 until the owner installs wgpu-native.
- Private corpus: do not open, name, or copy any private PDF. The coordinator runs `tools/corpus` against the private corpus; you self-test it with synthetic data only.

## Task (own both parts)

### A. Phase 0 probe package — scratch only (`~/.hermes/cache/scratch/heme-phase0-probe/`)

A Blood package (`package.blood` with the `PLAN.md` §3.1 deps; run `blood pkg lock`), never committed to the repo:

1. **P0-RASTER** — tests + bench per `docs/plan/reports/round0-software-engineer.md` §4 P3:
   - 1024×1024 `svg.Canvas`; cubic path fill via `svg.raster_fill_solid`; stroke via `svg.expand_stroke` + fill; linear gradient via `svg.raster_fill_gradient`/`prepare_linear_gradient`; an alpha/mask composite; `svg.canvas_into_surface` → `image.png_encode` → write a PNG to the scratch dir.
   - Pixel probes: centre exact, AA edge ±2/255, clipped/outside untouched, gradient ramp ±1/255, mask blend ±2/255. Verify determinism (two renders byte-equal).
   - Bench with `std.perf.Bencher`: `bench_fill_solid`, `bench_fill_small` (64-px rects), `bench_fill_large`, `bench_stroke`, `bench_blit`, `bench_mask_composite`; run `blood bench -k fill …` (or the equivalent) and record ops/s; derive small-fills/s and Mpixel/s against the PLAN targets (≥500k small fills/s, ≥100 Mpixel/s large — reported, not an auto-fail).
2. **P0-UI** — minimal `ui.app.run` window program (`ui.app` or `ui.run` per the verified manifest): title, small text; scripted close so the process exits 0 within ~5 s of opening (e.g. a `cmds.after` → msg → `cmds.quit()`); `Window.screenshot("<scratch>/p0-ui.png")` before exit if reachable. Build it (`blood build`, `blood check`, `blood lint`). Do **not** expect the window to open before D7; report the exact runtime output if run.
3. **P0-UPLOAD** — the `Window.open` → `Scene.new` → `RunDriver.begin/after_draw/after_on` loop from `pkg/ui/window/run.blood` (see round0-software-engineer §4 P2): inside the draw callback `sh.upload_image(...)` a 4-quadrant + checker RGBA test pattern once, then `sh.replace_image(id, …)` per page and `sh.release_image(id)` on eviction; draw with `v.image` inside a `v.list` (or `v.scroll`) of 100 synthetic pages. Log frame p50/p99 and per-upload time, assert upload count == release count on exit; a 30 s wheel-scroll allocation check with `std.perf.heap_allocs()` flat after warm-up (run only when the window can open; headless path: `ui.FakeShell` + `Tape` tests where possible, and prove the program builds).
4. Headless checks: `blood check` + `blood test` in the scratch package (any pure logic you can test without a display).

### B. `tools/corpus/` + `tools/requirements.txt` + `tools/env_note.sh` — in the repo (dev-only Python)

Build the corpus harness per `docs/plan/reports/round0-application-tester.md` §3 (and §4 environment note), stdlib Python + Pillow/numpy listed in `tools/requirements.txt`:

- `tools/corpus/run.py` with subcommands (names may follow the report): `init` (requires `HEME_CORPUS_DIR`; scans `*.pdf`; writes `.corpus-cache/manifest.json` with opaque labels A1/A2/B1 — match profile page counts from PLAN §2: 21, 24, 4 — sha256, page counts; abort on mismatch), `refs` (`pdftoppm -r <dpi> -f <n> -l <n> -aa yes -aaVector yes -thinlinemode shape …` binary P6 PPM into `.corpus-cache/ref/<id>/`), `compare` (runs `heme render FILE --page N --dpi D -o X.ppm` via `--heme-bin <path>`, 30 s/page timeout, metrics: `mae`, `p99`, `gt32`, `gt128`, flat-block pass, ink bbox, ink fraction; tolerance table from the tester report §3), `report` (numbers + labels only; **refuse** fields containing `/`, `.pdf` or manifest names), `selftest` (synthetic PPM pairs with known perturbations prove the metric/triage math and the report guard; no private data).
- `CI=true` refusal without an explicit local override. All outputs under gitignored `.corpus-cache/` / `out/`.
- `tools/env_note.sh`: one-line environment summary (CPU model, nproc, RAM, kernel, governor, `blood --version`, `pdftoppm -v`, `git rev-parse`, date, display).
- **Do not run `init`/`refs`/`compare` against the private corpus yourself.** Self-test with synthetic images only; the coordinator runs the corpus path.

## Definition of done

- Scratch probe package: `blood check`, `blood lint`, `blood test` clean; P0-RASTER probes pass and bench numbers recorded; P0-UI and P0-UPLOAD compile (headless build) and are ready to run once D7 lands.
- `tools/corpus/run.py selftest` passes; `python3 -m py_compile tools/corpus/run.py` clean; `git ls-files '*.pdf'` still empty; no private names/paths/secrets in tracked files.
- `docs/phase0/reports/round1-software-engineer.md` written with STATUS / SUMMARY / FILES / EVIDENCE (commands + quoted output: probe results, bench numbers, build output, selftest output) / QUESTIONS / NEXT.

## Owned paths

- `docs/phase0/reports/round1-software-engineer.md` (only you edit)
- `tools/corpus/**`, `tools/requirements.txt`, `tools/env_note.sh`
- scratch package `~/.hermes/cache/scratch/heme-phase0-probe/**` (never committed)
Do not edit `PLAN.md`, `docs/plan/**`, `docs/phase0/PLAN.md`, `docs/phase0/TEAM_LOG.md`, `docs/phase0/ACCEPTANCE.md`.

## Standing orders (non-negotiable)

Produce well-written, robust, and SECURE code.
- Well-written: idiomatic Blood/Python; names say what things are; small cohesive units; no dead code; comments explain why.
- Robust: validate every input; handle errors, edge cases and partial failure; no silent failures; clean up resources; include a test that would fail if the change regressed.
- SECURE: treat all input as hostile (PDFs, paths, PPMs); never string-build shell commands with unsanitized paths; no secrets in code, logs or commits; no private data in the repo; least privilege; safe defaults.

Iterate on the code to produce the best possible result: review your own diff as a hostile reviewer, fix every weakness you find, re-run the tests, then review again — repeat until a full pass finds nothing material left to improve. Report what each pass changed.

## Commit & report

- Commit only your owned tracked files with explicit paths (retry up to 5× on `.git/index.lock`, sleep 2):
  `git add -- tools/corpus tools/requirements.txt tools/env_note.sh docs/phase0/reports/round1-software-engineer.md`
  `git commit -q -m "phase0(r1): probes package report + corpus harness" -- <same paths>`
- Write the report file early and update it as results land.
- Reply in the brief format:

```
STATUS: DONE | PARTIAL | BLOCKED
SUMMARY: ...
FILES: ...
EVIDENCE: <commands run + quoted output>
QUESTIONS: ...
NEXT: ...
```
