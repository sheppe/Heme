# Planning brief — software-engineer — Heme development plan (round 0)

Repo: `/home/sheppe/projects/Heme`   Branch: `main`
Round: **planning only.** The owner asked for a plan and will confirm it before any implementation starts. Do not write implementation code, do not create `package.blood` or any Blood source files in this repo, do not add PDFs.

## Context

Heme will be a pure-Blood, MIT-licensed PDF viewer (Linux first) for large, graphics-heavy PDFs. `PLAN.md` in the repo root is the draft plan: ground rules, the private corpus profiles it must render, architecture, phases, work packages, verification, team model and open decisions. Read `PLAN.md` fully first. Your report feeds the final plan.

## Your task

Review and harden the technical plan for Blood 0.0.28. Be concrete and actionable.

1. **Blood toolchain sanity.** Confirm the architecture and module layout are expressible in Blood: package layout and namespaces, test-file conventions, `package.blood` dependency list (`pdf`, `svg`, `image`, `text.font`, `ui`, `ui.app`, `motion` if needed), and the `allow_ffi` / `allow_callbacks` requirements of `ui` / `ui.app`. You may probe with `blood guide …`, `blood map`, `blood show`, and a throwaway scratch package under `~/.hermes/cache/scratch/` — never commit code to the repo.
2. **Work-package review.** Critique the Phase 1/2 WP split in `PLAN.md` §5: what is missing, mis-ordered, over- or under-sized, and where a WP should split (fonts? transparency?). Give a dependency order and a one-line definition of done per WP.
3. **Blood traps that will bite this code.** From `blood guide language|ownership|effects|traps|concurrency|style` and the `blood` skill, list the specific traps and idioms for this codebase — e.g. no `let mut`, view/`move` call-site conventions, closure capture limits, `Vec`/`Map` APIs, `fails`/`needs`/`provide` structure, `PoolTasks` worker rules, `shareable extern service` (not needed here, but say what applies), `@budget`, SIMD availability, abrupt `[i]` traps. Give the recommended idiom next to each trap.
4. **Phase 0 probes made concrete.** For each of the four Phase 0 probes (`PLAN.md` §5 Phase 0), give exact steps/commands and PASS criteria. Focus on:
   - the `ui` `Window` + `Scene` loop with `Window.upload_image` / `replace_image` / `release_image` and `v.image` inside `v.list` / `v.scroll` (what `RunDriver`/`Scene` calls are needed; what `ui.FakeShell` / headless tests can cover);
   - the `svg` rasterizer extension points for clip stacks, image blits, soft-mask compositing (which public APIs exist, which MIT code to adapt or wrap);
   - what microbenchmark to run (fills/sec) to predict per-page render budgets.
5. **Top five technical risks** with concrete mitigations.

## Deliverable

- Write `docs/plan/reports/round0-software-engineer.md` — you own only this file. Write a skeleton first, then refine in place. Target ≤ 250 lines, dense: file paths, API names, commands, numbers.
- Do **not** edit `PLAN.md` or any other file. Do **not** add PDFs, images, or any reference to the owner's private documents (the corpus is described only by the profiles in `PLAN.md`; do not open or name private files).
- Commit your report with explicit paths: `git add -- docs/plan/reports/round0-software-engineer.md`, then retry up to 5 times on `.git/index.lock`: `git commit -q -m "docs(plan): round0 software-engineer report" -- docs/plan/reports/round0-software-engineer.md` (sleep 2 between retries).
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
