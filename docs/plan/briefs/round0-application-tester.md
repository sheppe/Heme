# Planning brief — application-tester — Heme verification strategy (round 0)

Repo: `/home/sheppe/projects/Heme`   Branch: `main`
Round: **planning only.** The owner asked for a plan and will confirm it before any implementation starts. Do not write implementation code, do not create Blood source files or fixtures in this repo, do not add PDFs.

## Context

Heme will be a pure-Blood, MIT-licensed PDF viewer (Linux first) for large, graphics-heavy PDFs. `PLAN.md` in the repo root is the draft plan: ground rules, the private corpus profiles it must render, architecture, phases, work packages, verification, team model and open decisions. Read `PLAN.md` fully first. Your report feeds the verification sections of the final plan.

## Your task

Write the verification and acceptance strategy for the plan. Be concrete: named checks, commands, thresholds, file paths.

1. **Test levels and where each runs**: Blood unit tests, synthetic fixtures in-repo, pixel probes, golden images, headless UI tests, real-window/agent-screen checks, local private-corpus runs. State what CI can run without the private corpus.
2. **Synthetic fixture plan**: which small PDFs Heme's own test tooling should generate to cover each Tier 1 feature — paths/fills/strokes/clips, colours/alpha, each image type (Flate raw, 1-bit mask, DCT JPEG, inline RGB strips, 16×16 1-bit stencils), Type 3 / simple TrueType / Type 0 CID TrueType / Type 1C CFF text, tiling and shading patterns, luminosity soft masks, transparency groups, `TJ`/`TL`/`T*`/`'`, Form XObjects. For each fixture: what it must contain and which assertions/probes catch a regression. No private data.
3. **Private-corpus run protocol**: `HEME_CORPUS_DIR`; `pdftoppm` reference renders (PPM, same dpi/format); comparison metrics (e.g. mean absolute error, p99 error, percent of pixels over threshold) and **proposed tolerance thresholds** at 72 and 144 dpi; structural/pixel probes for known-flat regions; triage rules for diffs (intentional vs bug); what lives in gitignored `.corpus-cache/` vs committed reports (numbers only — no private images, filenames or paths).
4. **Performance protocol and gate numbers**: warm-up and reps (median), dpi/format, machine note; a proposed Phase 1 timing gate against the baselines in `PLAN.md` §2; Phase 2 scroll / first-page / memory targets; how to measure honestly (repeated `heme render`; viewer frame timings from an instrumented log or a headless measurement mode).
5. **Acceptance artifacts**: a checklist template per WP/phase (`docs/phaseN/ACCEPTANCE.md`), defect severity definitions P0/P1/P2, and what you independently re-derive at each gate (including verifying on an archived commit copy, not the live working tree).

## Deliverable

- Write `docs/plan/reports/round0-application-tester.md` — you own only this file. Write a skeleton first, then refine in place. Target ≤ 200 lines, dense.
- Do **not** edit `PLAN.md` or any other file. Do **not** add PDFs, images, or any reference to the owner's private documents (the corpus is described only by the profiles in `PLAN.md`; do not open or name private files).
- Commit your report with explicit paths: `git add -- docs/plan/reports/round0-application-tester.md`, then retry up to 5 times on `.git/index.lock`: `git commit -q -m "docs(plan): round0 application-tester report" -- docs/plan/reports/round0-application-tester.md` (sleep 2 between retries).
- No destructive commands; stay inside the repo.

## Report back

```
STATUS: DONE | PARTIAL | BLOCKED
SUMMARY: ...
FILES: ...
EVIDENCE: <commands run + quoted output>
QUESTIONS: ...
NEXT: ...
```
