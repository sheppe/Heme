# Heme — Team Log

## Planning round 0 — 2026-12-31

**Status: complete.** `PLAN.md` v1.0 incorporates the three round-0 reports and is **awaiting owner confirmation** (decisions D1–D12). No implementation code, no scaffold.

### Briefs dispatched (`docs/plan/briefs/round0-*.md`)

| Role | Report (committed) | Session | Outcome |
|---|---|---|---|
| `software-engineer` | `docs/plan/reports/round0-software-engineer.md` — commit `2115e96` | `local-c5bd157fa803a899e7b86cb99544e2064919ed268806e9a48d44064d43ec1adc` | First run hit the 50-turn cap after the analysis; resumed with a finish-only brief, report written and committed. Findings: one package `heme` (no nested packages); verified manifest (no `motion` needed; `ui` allow_ffi + callback on its Dep edge); 15-WP Phase-1 re-slice; Phase-2 split (2.2a/2.2b); Blood traps table; concrete P0 probes; 5 risks (worker ownership, display-list contract, soft-mask split, CFF sink, texture seam). |
| `application-tester` | `docs/plan/reports/round0-application-tester.md` — commit `0016bdb` | `local-7188b71fc1260e3bbffff21bd10f7ddf92dbae63551c26af48bd689e811e12fe` | L0–L7 verification levels; 21 synthetic fixture groups; private-corpus protocol (labels A1/A2/B1, PPM refs, metrics, tolerance table); perf gates G1-PERF-1..4 + G2-SCROLL/FIRST/TURN/MEM; acceptance template; P0/P1/P2 definitions; independent re-derivation on an archived commit. |
| `ux-designer` | `docs/plan/reports/round0-ux-designer.md` — commit `5f86e24` | `local-8550863f45e0da77d205ef1ec792058f2ea489a8d5327883e4a47950dfb9fb20` | Full v0.1 UX spec: layout/theme tokens, interaction model, keyboard map, exact chrome copy and state copy, in-app `Open PDF` picker with recents, Linux workarounds, out-of-scope, acceptance checklist U1–U30, three owner questions. |

### Coordinator rulings (round 0)

- **R1 — svg rasterizer adaptation (answers software-engineer Q2):** vendoring/widening MIT `svg` rasterizer helpers inside `raster/` is allowed (prefer public-API wrapping; keep MIT attribution). Per the engineer's probe, path clips and luminosity masks need no fork; only a rect-clip helper needs widening.
- **R2 — package layout (Q3):** one package `heme` for v0.1; no nested `package.blood` files.
- **R3 — D7:** wgpu-native v29 root install remains an owner prerequisite for Phase 0 P0-UI; not resolvable by agents.
- **R4 — WP order:** Phase 1 runs 1.1a → 1.1b → 1.1c → 1.2a → 1.2b → 1.3a → 1.3b → 1.4 → 1.7a → 1.6 → 1.5a → 1.5b → 1.7b → 1.8 → 1.9 (1.6 after 1.7a because Profile A carries soft masks inside pattern resources).
- **R5 — PPM output (tester Q1):** adopt `heme render -o *.ppm` (binary P6) in addition to PNG → owner decision D10.
- **R6 — verification adoption:** adopt the tester's L0–L7 levels, tolerance table (to be frozen in `docs/phase0/TOLERANCES.md`), and perf gates → owner decision D8.
- **R7 — CFF is Tier 1 and gate-required**; no skipped-CFF fallback for the corpus gate.
- **R8 — dev env hooks (tester Q2):** `HEME_PERF_LOG` and `HEME_BENCH_SCROLL` proposed as dev-facing viewer hooks → owner decision D11.

### Owner decisions put forward (PLAN.md §10)

D1 approve phases/gates · D2 v0.1 scope · D3 Linux-only v0.1 · D4 private-corpus handling · D5 Python dev tooling allowed · D6 svg rasterizer adaptation · D7 wgpu-native root install · D8 tolerance-based visual acceptance · D9 check in after each phase gate · D10 PPM output · D11 perf env hooks · D12 UX defaults (recents 6, 16 px gap, stable fit scale, fullscreen keeps chrome).

### Privacy

The owner's corpus PDFs are not in this repository and must never be; agents were told not to open or name them. Corpus profiles are labelled A (Chrome/Skia books) and B (legacy Word/Ghostscript profile) in `PLAN.md`; corpus runs use opaque labels A1/A2/B1 via `HEME_CORPUS_DIR` at run time only.
