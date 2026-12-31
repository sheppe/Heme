# Planning brief — ux-designer — Heme v0.1 viewer UX spec (round 0)

Repo: `/home/sheppe/projects/Heme`   Branch: `main`
Round: **planning only.** The owner asked for a plan and will confirm it before any implementation starts. Do not write implementation code, do not create UI files, do not add PDFs.

## Context

Heme will be a pure-Blood, MIT-licensed PDF viewer (Linux first) for large, graphics-heavy PDFs. The owner's core want: a simple viewer that opens a PDF and scrolls very fast through big, graphics-heavy pages — "easy to use and convenient". `PLAN.md` in the repo root is the draft plan (see §4.2 for the v0.1 viewer scope, §1.3 for Linux/`ui` constraints). Read `PLAN.md` fully first. Your report feeds the final plan and becomes the UX acceptance basis for Phase 2.

## Your task

Write the v0.1 viewer UX spec. Concrete, checkable, with exact labels and keys.

1. **User goal and feel** — what "fast and convenient" means from the user's point of view: open → page visible; scrolling never blanks or janks; zoom stays crisp; no fuss.
2. **Interaction model** — continuous vertical scroll (fit-width default), page gaps/background, zoom modes (fit-width, fit-page, percent), rotate, page jump, fullscreen, recent files, opening a file.
3. **Keyboard map** — exact keys for scrolling (Space / Shift+Space / PageUp / PageDown / arrows), Home/End, page jump, zoom in/out/reset, fit modes, rotate, fullscreen, quit. Note `ui` on Linux maps Ctrl to `cmd`.
4. **Window chrome and states** — window title pattern, page indicator, minimal status bar, loading/proxy placeholder, error state (unreadable / unsupported content), empty state, recent list. Exact copy for labels and messages.
5. **Linux constraints and workarounds** — no native file dialog (`ui.desktop` returns `Unsupported`), no horizontal scrolling in `ui` (so design fit-width/fit-page; what happens when zoomed past the viewport width?), no input method on Wayland, no screen reader. Specify the in-app file picker flow and the pan/zoom handling.
6. **Out of scope for v0.1** — list what the viewer deliberately does not offer.
7. **UX acceptance checklist** — concrete items the reviewer will score at Phase 2 (passed / failed, with evidence).

## Deliverable

- Write `docs/plan/reports/round0-ux-designer.md` — you own only this file. Write a skeleton first, then refine in place. Target ≤ 200 lines.
- Do **not** edit `PLAN.md` or any other file. Do **not** add PDFs, images, or any reference to the owner's private documents (the corpus is described only by the profiles in `PLAN.md`; do not open or name private files).
- Commit your report with explicit paths: `git add -- docs/plan/reports/round0-ux-designer.md`, then retry up to 5 times on `.git/index.lock`: `git commit -q -m "docs(plan): round0 ux-designer report" -- docs/plan/reports/round0-ux-designer.md` (sleep 2 between retries).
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
