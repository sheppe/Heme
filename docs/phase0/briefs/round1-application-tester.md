# Coding brief — application-tester — Heme Phase 0 acceptance plan (round 1)

Repo: `/home/sheppe/projects/Heme`   Branch: `main`
Goal (verbatim): **Phase 0 feasibility gate for Heme — independent acceptance plan and checks for the four probes (P0-RASTER, P0-UI, P0-UPLOAD, P0-HARNESS).**

## Context

- Owner approved `PLAN.md` v1.0 and **Phase 0 only**. No implementation code; no Phase 1 work.
- Read first: `PLAN.md` §5 Phase 0 and §6, `docs/phase0/PLAN.md` (scope, PASS criteria, rulings R0-1..R0-6), `docs/plan/reports/round0-application-tester.md` (§3 corpus protocol, §4 perf, §5 acceptance artifacts), `docs/plan/reports/round0-software-engineer.md` §4 (probe details).
- `software-engineer` is building, in parallel: the scratch probe package `~/.hermes/cache/scratch/heme-phase0-probe/` (P0-RASTER tests+bench, P0-UI, P0-UPLOAD) and the repo harness `tools/corpus/`. It is not finished yet — do not wait for it and do not edit its files.
- Private corpus: do not open, name, or copy private PDFs. Phase 0 verification uses the scratch probe package, the harness self-test, and the coordinator's recorded corpus artefacts (labels/numbers only).
- D7 (wgpu-native v29 into `/usr/local`) is pending an owner install; P0-UI/P0-UPLOAD may be `BLOCKED`/`PENDING` until then.

## Task

Write `docs/phase0/ACCEPTANCE.md` — the independent verification plan for Phase 0 the tester will execute after the engineer reports DONE:

1. **Check table** with one row per check: `P0-RASTER`, `P0-UI`, `P0-UPLOAD`, `P0-HARNESS` (plus any sub-checks). Columns: check id, exact command or artefact inspected, expected result (from `docs/phase0/PLAN.md` PASS criteria and the round-0 reports), evidence source, initial status `PENDING`. Include the negative/guard checks (private-data guards, `git ls-files '*.pdf'` empty, harness `CI=true` guard, report-field guard).
2. **Re-derivation steps** (what you will personally run, not accept on trust):
   - probe package: `blood check`, `blood lint`, `blood test`, the P0-RASTER probe test, `blood bench` (re-read numbers; compare with engineer's reported values), determinism check;
   - P0-UI/P0-UPLOAD: how you will verify once the window opens (screenshot exists and is non-trivial, exit code 0, upload/release counts, heap-alloc flatness log) and what you will mark `PENDING (D7)` if the renderer is absent;
   - `tools/corpus`: `run.py selftest` output, synthetic-pair metric recomputation with your own independent code path (separate short PPM reader, not the harness's functions), report-guard attempts (forbidden fields rejected), manifest/labels check on the coordinator's `.corpus-cache/` numbers (you may inspect `.corpus-cache/manifest.json` if present — labels/hashes/page counts only; never put names or paths in your report).
3. **PASS/FAIL rules and defect severities** for Phase 0 (align with the round-0 report's P0/P1/P2 definitions; a privacy leak is P0; a failed PASS criterion is P1; a missing wgpu renderer is `PENDING (D7)`, not a defect).
4. **Exit criteria** for the Phase 0 gate: what must be true for you to sign the attestation, and the exact line you will put in `ACCEPTANCE.md`.

Keep it ≤ ~150 lines. Do not implement anything; do not modify other files.

## Owned paths

- `docs/phase0/ACCEPTANCE.md` — only you edit it.
Do not edit `PLAN.md`, `docs/plan/**`, `docs/phase0/PLAN.md`, `docs/phase0/TEAM_LOG.md`, `docs/phase0/reports/**`, `tools/**`.

## Commit & report

- Commit only your file with explicit paths (retry up to 5× on `.git/index.lock`, sleep 2):
  `git add -- docs/phase0/ACCEPTANCE.md`
  `git commit -q -m "phase0(r1): application-tester acceptance plan" -- docs/phase0/ACCEPTANCE.md`
- Reply in the brief format:

```
STATUS: DONE | PARTIAL | BLOCKED
SUMMARY: ...
FILES: ...
EVIDENCE: <commands run + quoted output>
QUESTIONS: ...
NEXT: ...
```
