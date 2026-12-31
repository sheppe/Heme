# Phase 1 — Round 1 — application-tester: Phase 1 acceptance plan + WP 1.1a section

You are the persistent `application-tester` for Heme Phase 1. This round writes the acceptance plan; verification rounds follow per WP. Owner approved Phase 1 on 2026-12-31.

## Read first

1. `docs/phase1/PLAN.md` — Phase 1 scope, 15-WP table, rulings **P1-R1..P1-R12**, per-WP loop.
2. `docs/phase0/TOLERANCES.md` — the frozen ruler (metrics, structural probes, triage, G1-PERF-1..4).
3. `PLAN.md` §4.1 (Tier 1), §5 Phase 1, §6 (levels L0–L7, named checks, severities).
4. Your round-0 report `docs/plan/reports/round0-application-tester.md` (§2 fixture groups, §3 corpus protocol, §4 perf protocol, §5 artifacts) and `docs/phase0/ACCEPTANCE.md` (your Phase 0 format — reuse its check-table structure).
5. `docs/plan/reports/round0-software-engineer.md` §1/§3 (toolchain facts, Blood traps) for what checks are feasible.
6. The `blood` + `pdf-rendering-profile` skills in your profile (`skill_view name="blood"`).

## Task — write `docs/phase1/ACCEPTANCE.md`

**Part A — overall Phase 1 acceptance plan.**

- Header: tester, plan date, gate criteria (PLAN §5 Phase 1 gate; TOLERANCES; P1 checks), environment line format (`tools/env_note.sh`), privacy rule (labels/numbers only; private corpus never opened by the tester; `.corpus-cache` artefacts readable for recomputation), independence rule (verify on `git archive <pin>` copy `out/archive/<pin>`, never the live tree; never accept engineer numbers).
- Section 1: **named-check table** with rows for `P1-UNIT` (`blood check`, `blood lint`, `blood test`), `P1-FIXTURES` (`python3 tools/fixtures/gen.py --check` byte-identical; `python3 tools/check_fixtures.py --heme <bin> --dpi 72,144`), `P1-GOLDEN` (golden compare rules: MAE ≤ 0.25, p99 Δ ≤ 12, pixels Δ>16 ≤ 0.05%, probes exact; updates need tester approval), `P1-DETERMINISM` (two renders byte-identical), `P1-CORPUS-VIS` (all pages A1 21 / A2 24 / B1 4 at 72+144 dpi against `docs/phase0/TOLERANCES.md`, per-page, plus structural probes + triage), `P1-CORPUS-PERF` (G1-PERF-1..4 protocol + numbers), `P1-RELEASE-SAFETY` (`git ls-files '*.pdf'` only `tests/fixtures/**`; no private names/paths/hashes tracked; `.gitignore` guards; no `out/`/`.corpus-cache`/scratch committed). Columns: check id | command / artefact | expected (PASS) | evidence source | status (all `PENDING` now).
- Section 2: **per-WP section index** — list the 15 WPs and state that each gets its own `## WP-x acceptance plan` section appended before its verification round (only WP 1.1a is filled in now).
- Section 3: severity rules (P0/P1/P2 per PLAN §6.5) and the attestation block template.

**Part B — `## WP-1.1a acceptance plan` section** (the only WP section this round). Rows derived from `docs/phase1/PLAN.md` WP 1.1a DoD + rulings P1-R1/P1-R2/P1-R4/P1-R8/P1-R11:

- skeleton: `package.blood` exists at repo root with the exact manifest fields of P1-R1 (name/entry/deps incl. `ui` allow_ffi + `blood_ui_live_relayout_cb`, `ui.app` allow_ffi); `package.lock` committed and `blood pkg lock` reports verified deps; `main.blood` stub exits 2 with usage; no nested `package.blood`; `blood check` ok; `blood lint` 0 findings; `blood test` all picked tests pass.
- doc: page count; inherited MediaBox/CropBox/Rotate through a multi-level page tree; Rotate normalization; `/Contents` array concatenation order; resource lookup; xref table AND xref stream + object stream; Flate-compressed content decode; page info accessors exist.
- filters: ASCIIHex, ASCII85, RunLength, LZW (EarlyChange 1 and 0), DCT→`image.jpeg_decode` bridge, PNG predictors 10–15, TIFF predictor 2, inline-image scanner (payload containing literal `EI` bytes; returns range + next pos).
- robustness: truncated/garbage input → `fails` value, never trap; assert the tests actually exercise `catch` paths; a trap would abort `blood test`.
- scope fence: no `tools/fixtures`, `tests/fixtures`, tokenizer, interpreter, raster or CLI implementation yet (those are later WPs) — note the baseline at the current pin `6de46a7` + coordinator docs commit: the `heme` package does not exist yet, so the check rows fail now (negative self-test baseline).
- Each row: check id | observable truth | exact check command (feasible on a `git archive` copy) | expected | baseline observation at current pin.

## Rules

- Write the file (skeleton first, then fill), then reply with `STATUS: DONE|PARTIAL|BLOCKED`, `SUMMARY`, `FILES`, `EVIDENCE`, `QUESTIONS`, `NEXT`.
- **Do not commit** — the coordinator commits `docs/phase1/ACCEPTANCE.md` with explicit paths. You own only `docs/phase1/ACCEPTANCE.md` and `docs/phase1/VERIFICATION.md` (create the latter only at the first verify round).
- Read-only on code; no implementation work. Do not edit `PLAN.md`, `docs/phase1/PLAN.md`, `TEAM_LOG.md` or `docs/phase0/*`.
- Private corpus: never open the private PDFs; labels/numbers only. No private name/path/hash in any row.
- Keep it efficient (~35 turns): the plan is the deliverable; verification of WP 1.1a is the next round.
