# Phase 0 — Team Log

## Round 1 — 2026-12-31

- Phase 0 plan written by coordinator: `docs/phase0/PLAN.md` (four probes: P0-RASTER, P0-UI, P0-UPLOAD, P0-HARNESS). Owner approved `PLAN.md` v1.0 and Phase 0 only; Phase 1+ waits for explicit owner approval.
- Briefs dispatched (docs/phase0/briefs/):
  - `software-engineer` → `docs/phase0/reports/round1-software-engineer.md` — first session `local-0c36043a056f6df10c9abaf1589c19e8f01672dea227038f5f87572cfad8bcbe` hit the 80-turn cap mid-build (probe package + `tools/` written; report/commit pending) → **resumed finish-only** (`proc_4014ccb792f1`).
  - `application-tester` → `docs/phase0/ACCEPTANCE.md` — session `local-186c8ede9de066e2aa431ba458025abd399b3212a77d81a401783a4ac8f9519c` — **DONE** (commit `cb14b3f`). Acceptance plan written; verification round to follow once the probe package settles.
- **D7 completed** (owner): wgpu-native v29 headers + `libwgpu_native.so`/`.a` installed into `/usr/local`; `ui` links with `-L/usr/local/lib -Wl,-rpath,/usr/local/lib`, so runtime loading is covered (ldconfig does not index `/usr/local/lib` on this host; rpath makes that moot). P0-UI / P0-UPLOAD are unblocked.
- Coordinator probe: `DISPLAY=:20 ./out/p0-ui` (engineer's build) → `p0-ui: closed cleanly (quit_requested=true)`, exit 0 — window opens on the bot desktop. `Window.screenshot` returns false on this host ("screenshot unavailable on this host"); evidence capture uses ImageMagick `import -display :20 -window root`.
- Round 1 complete: engineer report + harness + probe package committed (`b976f4d`). Coordinator re-ran `blood check/lint/test` (ok / 0 findings / 19/19), P0-UI (exit 0), P0-UPLOAD (exit 0; p99 frame work 12.62 ms; 100/100/100 balances; `alloc_flat=true`; upload mean 9.91 ms), `run.py selftest` 10/10 and CI guard (exit 2).
- Coordinator corpus run (local only, `HEME_CORPUS_DIR` = hidden hard-link staging dir outside the repo, neutral names): `init` → A1 21 pp / A2 24 pp / B1 4 pp; `refs --dpi 72,144` → 98 refs (42/48/8); stub-renderer `compare --run-id phase0-stub` → 98/98 pass; `report` → `.corpus-cache/report/phase0-stub.md` (labels/numbers only). No private names/paths in tracked files; `git ls-files '*.pdf'` = 0.
- `docs/phase0/PHASE0_REPORT.md` written: verdict PASS with two FLAGs (small-fill 379–390k/s vs ≥500k; upload mean 9.8–9.9 ms vs ≤8 ms). Next: `application-tester` verification round on the settled archive.
- **Tester verification round DONE — SIGNED** (commit `99598d6`; `docs/phase0/reports/round1-application-tester-verification.md`): 19/19 rows independently re-run PASS on `29dd43a`; open P0/P1 = 0; open P2 = 2 (P2-1 `Window.screenshot` false on host → external `import`; P2-2 `pixel_size=0x0` while window live — not a GPU-target check). FLAGs confirmed (small-fill 370,604–392,372/s; upload mean 9.801 ms, max 16.247 ms).
- **Phase 0 gate: PASS and signed.** Awaiting owner decision: accept the two FLAGs + approve Phase 1. No Phase 1 work started.
- Coordinator rulings R0-1..R0-6 recorded in `docs/phase0/PLAN.md`.
