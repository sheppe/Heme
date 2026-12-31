# Phase 0 — Feasibility (blocking gate)

**Status:** COMPLETE — gate signed 2026-12-31 (tester attestation in `docs/phase0/ACCEPTANCE.md`, commit `99598d6`; gate report `docs/phase0/PHASE0_REPORT.md`). Owner approved `PLAN.md` v1.0 and **Phase 0 only**; Phase 1+ must not start without explicit owner approval (pending: owner decision on the two FLAGs + Phase 1 go/no-go).
**Source of truth for scope:** `PLAN.md` §5 Phase 0, §6 verification, and the round-0 reports under `docs/plan/reports/`.

## Definition of done

- Four probes PASS, each with quoted evidence in `docs/phase0/PHASE0_REPORT.md`:
  - **P0-RASTER** — pure-Blood `svg` rasterizer proof: 1024×1024 canvas, cubic path fill + stroke + linear gradient + alpha → surface → `image.png_encode`; pixel probes pass; fill/stroke/blit bench recorded.
  - **P0-UI** — minimal `ui.app.run` window opens on the desktop, builds, exits 0 on scripted close.
  - **P0-UPLOAD** — `Window` + `Scene` + `RunDriver` loop with `upload_image` / `replace_image` / `release_image`, `v.image` in a scrolling `v.list`/`v.scroll` over 100 synthetic pages; frame p50/p99, flat heap allocs, upload/release counts equal, screenshot evidence.
  - **P0-HARNESS** — `tools/corpus` runs: manifest/init on the private corpus via `HEME_CORPUS_DIR` (opaque labels only), reference generation, metric/triage/report on synthetic test pairs and a stub-renderer path; zero private files/names in the repo.
- `docs/phase0/ACCEPTANCE.md` signed by `application-tester`: zero open P0/P1.
- `git ls-files '*.pdf'` is empty; no private names/paths in tracked files.

## Probes, commands, PASS criteria

| Probe | Where | Command / check | PASS |
|---|---|---|---|
| P0-RASTER | scratch package `~/.hermes/cache/scratch/heme-phase0-probe` (never committed) | `blood test`; `blood bench -k fill …`; PNG output | pixel probes (centre exact, AA edge ±2/255, clip untouched, gradient ±1/255, mask ±2/255); bench ops/s recorded (targets ≥500k small fills/s, ≥100 Mpixel/s large — reported, misses flagged in gate report) |
| P0-UI | same scratch package | build; run on desktop (needs D7 wgpu-native v29 in `/usr/local`) | window appears, build exits 0, process exits 0 within 5 s of scripted close, `blood check`/`lint` clean |
| P0-UPLOAD | same scratch package | run on desktop; `Window.screenshot(path)`; logs | pattern visible, 100 pages scrolled with no `ImageId.none()`, p50/p99 recorded (targets p99 ≤16 ms scroll, 1224×1584 upload ≤8 ms), heap allocs flat after warm-up, release count == upload count on exit |
| P0-HARNESS | repo `tools/corpus/` + coordinator corpus run | `python3 tools/corpus/run.py init|refs|selftest|report …` | works on private corpus (labels A1/A2/B1, hashes/page counts in `.corpus-cache/`), self-test validates metrics, CI guard holds, no private data tracked |

## Work split (Round 1)

| Role | Deliverable | Owned paths |
|---|---|---|
| `software-engineer` | Phase 0 probe package in scratch (P0-RASTER tests + bench, P0-UI, P0-UPLOAD, headless tests); `tools/corpus/` dev harness, `tools/requirements.txt`, `tools/env_note.sh`; report | `docs/phase0/reports/round1-software-engineer.md`, `tools/corpus/**`, `tools/requirements.txt`, `tools/env_note.sh`; scratch package |
| `application-tester` | `docs/phase0/ACCEPTANCE.md` (Phase 0 checks, expected evidence, status PENDING); later verification round on settled artifacts | `docs/phase0/ACCEPTANCE.md` |
| coordinator | stage wgpu-native v29 download; run probes on settled artifacts; run `tools/corpus` against the private corpus via `HEME_CORPUS_DIR` (local shell only); write `docs/phase0/PHASE0_REPORT.md`; gate verdict | `docs/phase0/PLAN.md`, `docs/phase0/TEAM_LOG.md`, `docs/phase0/PHASE0_REPORT.md`, scratch staging |
| `ux-designer`, `technical-writer` | not required in Phase 0 (no user-facing surface, no docs deliverable yet) | — |

## Coordinator rulings (Phase 0)

- **R0-1** — Phase 0 scope is exactly the four probes. No Phase 1 app code: no `package.blood` in the repo this phase (probe package stays in scratch).
- **R0-2** — D7 (wgpu-native v29 headers + `libwgpu_native.so` into `/usr/local`, `ldconfig`) is an owner action. P0-UI and P0-UPLOAD are written and compiled now; they run only after the install. Coordinator stages the download outside the repo.
- **R0-3** — `heme render` does not exist in Phase 0. P0-HARNESS "end-to-end" is validated as: manifest/init + reference generation on the private corpus (coordinator run, labels only) + metrics/triage/report on synthetic test pairs + a stub-renderer invocation path. The real renderer path is exercised in Phase 1 (WP 1.9).
- **R0-4** — Private corpus paths never appear in briefs, docs or committed logs. The coordinator sets `HEME_CORPUS_DIR` only in the local shell command that runs the harness.
- **R0-5** — RASTER bench targets are recorded as evidence; missing them is flagged in the gate report for the owner, not an automatic probe FAIL (pixel probes are the PASS criterion).
- **R0-6** — Verification is independent: `application-tester` re-runs the probe tests/bench and the harness self-test on the settled artifacts; the coordinator's corpus run is recorded by labels/numbers only.

## Verification command (gate)

```
blood check && blood lint && blood test          # in the scratch probe package
python3 tools/corpus/run.py selftest             # repo dev harness
git ls-files '*.pdf'                             # must be empty in Phase 0
```

Gate verdict written to `docs/phase0/PHASE0_REPORT.md`; Phase 1 starts only after the owner explicitly approves it.
