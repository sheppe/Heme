# Heme — Team Log

## Planning round 0 — 2026-12-31

- Draft `PLAN.md` written by the coordinator. Status: **awaiting owner confirmation** — no implementation code, no scaffold.
- Planning briefs dispatched (docs/plan/briefs/round0-*.md):
  - `software-engineer` → `docs/plan/reports/round0-software-engineer.md` — session: pending
  - `application-tester` → `docs/plan/reports/round0-application-tester.md` — session `local-7188b71fc1260e3bbffff21bd10f7ddf92dbae63551c26af48bd689e811e12fe` — **DONE** (commit `0016bdb`). Report: 7 verification levels (L0–L7), 21 synthetic fixtures, private-corpus tolerance table, perf gates G1-PERF-1..4 and G2-SCROLL/FIRST/TURN/MEM, acceptance template and P0/P1/P2 definitions. Open questions for owner: `heme render -o *.ppm` support, dev env hooks `HEME_PERF_LOG`/`HEME_BENCH_SCROLL`, release-safety check scope.
  - `ux-designer` → `docs/plan/reports/round0-ux-designer.md` — session: pending
- Rulings: none yet.
- Privacy: the owner's corpus PDFs are not in this repository and must never be; agents were told not to open or name them. Corpus profiles are labelled A (Chrome/Skia books) and B (legacy Word/Ghostscript profile) in `PLAN.md`.
