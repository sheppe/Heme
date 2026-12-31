# Phase 1 — Team Log

## Round 1 — 2026-12-31

- Owner: "Looks good, go ahead with Phase 1." → Phase 1 approved; Phase 0 FLAGs (small-fill bench, upload mean) accepted.
- Coordinator: wrote `docs/phase1/PLAN.md` (15 WPs, rulings **P1-R1..P1-R12**, per-WP loop), froze `docs/phase0/TOLERANCES.md` (D8), copied the `blood` + `pdf-rendering-profile` skills into the `software-engineer` and `application-tester` profile skill trees (they were missing there).
- Briefs dispatched (`docs/phase1/briefs/`):
  - `software-engineer` → WP 1.1a (`doc` + `filters`, package skeleton) — round-1 session: pending.
  - `application-tester` → `docs/phase1/ACCEPTANCE.md` (Phase 1 named checks + WP-1.1a section) — session `local-1f54fddd28152d16247b5abce3aed5ba21c1edd2e129cb52c5203630951c0a43` — **DONE** (4m 7s, 0 questions): 7 named checks + 25 WP-1.1a rows with negative-self-test baseline at `901fa5b`.
- Coordinator committed `docs/phase1/ACCEPTANCE.md`; WP-1.1a verification waits on the engineer commit (pin = its report commit).
- **WP 1.1a code landed** — engineer session `local-ca0e8311a44cbeba7bb7d357a85545a021590cc59472efad033e243149e9755a` hit the 80-turn cap after committing `a871226` (skeleton), `2dba587` (filters), `d853ba4` (filter tests), `ff3ebdf` (doc + tests). Coordinator pre-check on `ff3ebdf`: `blood check` ok · `blood lint` 0 findings · `blood test` 34/34 · `blood build heme.main -o out/heme` ok · stub exit 2 with usage. Report `docs/phase1/reports/wp-1.1a-engineer.md` composed by coordinator from the engineer's final summary.
- Rulings **P1-R13..P1-R18** (accepted engineer choices): R13 `blood-lint.json` allows only `unwired_export`; R14 Rotate → nearest multiple of 90 (0/90/180/270); R15 CropBox defaults to MediaBox, explicit CropBox as-is (rendering WPs must intersect with MediaBox); R16 `/Contents` array joined with `\n`, 128 MiB cumulative limit; R17 missing/degenerate boxes → `fails`; R18 inline scanner heuristic + known-length variant (1.1b uses it when length present).
- Next dispatched: tester verifies WP-1.1a on archive pin (`docs/phase1/reports/wp-1.1a-engineer.md` commit) + appends `## WP-1.1b acceptance plan`; engineer resumes for WP 1.1b (content tokenizer + operator table).
- **WP-1.1a verified PASS @ `9cf2624`** — tester round (session `local-1f54fddd28152d16247b5abce3aed5ba21c1edd2e129cb52c5203630951c0a43`, 5m 55s): all 25 rows PASS on the archive; open P0/P1 = 0; open P2 = 1 (V-1, reversed-order boxes normalize rather than fail — wording, non-blocking). `docs/phase1/VERIFICATION.md` created; `docs/phase1/ACCEPTANCE.md` updated (WP-1.1a PASS; `## WP-1.1b acceptance plan` appended, awaiting engineer commit); two tester plan errata recorded (lock has 16 entries for 6 direct deps; `filters/` split into 3 same-namespace files — compliant with P1-R2).
- **P1-R19** (closes V-1, no code change): R17 clarified — reversed-order rectangles normalize via min/max; zero-area boxes fail `InvalidBox`. A committed test pinning reversed-order normalization is owed in the engineer's next round (small addendum).
- Rulings P1-R1..P1-R12 recorded in `docs/phase1/PLAN.md`; P1-R13..P1-R18 recorded there too; P1-R19 added.
