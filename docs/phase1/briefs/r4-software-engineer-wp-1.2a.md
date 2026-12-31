# Phase 1 — Round 4 — software-engineer: WP 1.2a (`dl` display list frozen + `interp` state machine)

Resume of your Phase 1 engineer session. WP 1.1c is being verified in parallel on its archive pin — **do not touch `tools/fixtures`, `tools/check_fixtures.py`, `tests/fixtures`, `doc/`, `filters/`, `content/` this round** (report a real bug instead of fixing). Your WP: **1.2a only**.

## Read first

1. `docs/phase1/PLAN.md` — WP table row 4, rulings **P1-R2, P1-R8, P1-R11, P1-R12, P1-R13, P1-R15, P1-R19, P1-R23, P1-R24**.
2. `PLAN.md` §3.1–§3.3 (architecture, display list as "the hinge contract", caches), §4.1 Tier 1 (interpreter/path/colour/clip/ExtGState/Forms operator lists), §5 WP 1.2a.
3. `docs/plan/reports/round0-software-engineer.md` §3 (Blood traps) and §5 risk 2 ("the display-list contract (1.2a) is the hinge").
4. `docs/phase1/reports/wp-1.1a-engineer.md` (doc API), `wp-1.1b-engineer.md` (tokenizer/OperatorId/operator_class), `wp-1.1c-engineer.md` (fixtures/expected schema) — build on these APIs; don't re-implement.
5. `docs/phase1/ACCEPTANCE.md` §`WP-1.1a`/`WP-1.1b` sections for the contract style; the WP-1.2a acceptance section is being appended by the tester in parallel — the DoD below + PLAN are the source.

## Task — WP 1.2a

Two new modules (+ tests), namespaces per P1-R2: `dl/dl.blood` → `namespace heme.dl`, `interp/interp.blood` → `namespace heme.interp` (split into helper files in the same namespace if it gets large — e.g. `interp/state.blood`, `interp/path.blood` — same `heme.interp` namespace, like `filters/`).

**A. `dl` — the display-list IR (freeze it this round; later WPs add variants only).**

- A versioned display list (`DL_VERSION` constant; `DisplayList` with `ops`, and anything else the rasterizer will need — e.g. skipped/unknown counters, page-space bounds). Op enum with **owned** data, designed so the rasterizer (WP 1.3a+) can consume it sequentially with no document access:
  - graphics state: save/restore (q/Q), alpha state (fill alpha, stroke alpha — from ExtGState `ca`/`CA`), maybe a single `.State { fill_alpha, stroke_alpha, ... }` or per-paint alpha fields — your call, document it;
  - paths: move/line/cubic/close + rect (keep `re` as a rect op or expand to 4 lines + close — your call), coordinates in the coordinate space you choose (see "CTM/geometry policy" below);
  - paint: fill (rule NonZero/EvenOdd, colour), stroke (width, cap, join, miter, colour), fill+stroke (both colours), end-path (n);
  - clips: clip (path, rule) — raster will intersect;
  - forms: your choice — inline the form's ops into the list (with q/cm/BBox clip/Q semantics) or a nested-display-list op; document;
  - reserved additive slots: text glyph run, image draw, shading/pattern fill, group/mask — **do not implement them now**, but say in the dl doc comment where they slot in (the enum stays open to new variants; serialization tags new variants with new ids).
- **Canonical deterministic serialization**: `encode(dl) -> Vec<u8>` (fixed endianness, f64 as bit patterns, explicit lengths, no map iteration order), and a `decode` for a round-trip test if cheap. Golden serialization test: a fixed 1.2a-only content stream → byte literal/hash pinned in a test; interpreting a fixture page twice → byte-identical.
- Document the additive-only policy in `dl.blood` (version bump rules, new variant = new tag).
- **CTM/geometry policy** — decide and document (this is the contract the rasterizer will rely on): either (a) interp bakes the CTM into device/page coordinates and emits `stroke width` scaled/handled per the transform, or (b) ops carry their own transform. Think about strokes under non-uniform CTM (PDF strokes in user space, then transforms): the corpus (profile A) uses mostly scale+translate and 90° rotations, rect fills and some stroked paths. Pick the design that is correct for uniform scale + translation + 90° multiples and document what happens for non-uniform/shear (correct handling preferred if cheap; otherwise document limitation). Page `/Rotate` and CropBox origin: interp works in default user space (unrotated, origin per PDF default); the page/raster stage applies CropBox∩MediaBox origin + `/Rotate` — state this in the report.

**B. `interp` — content-stream interpreter (`interpret_page(doc, page) -> DisplayList fails` or equivalent).**

- Graphics state: CTM (matrix multiply/concat, `cm`), colour state (fill/stroke), alpha (`ca`/`CA` via `gs`), line state (width `w` and ExtGState `LW`, cap `J`/`LC`, join `j`/`LJ`, miter `M`/`ML`; dash `d` → recorded-skip, not implemented — dashes are out of scope), text-state placeholders are WP 1.2b.
- Colour operators: `g G rg RG k K` (K23: naive CMYK→RGB on paint or deferred to raster — document), `cs CS sc scn SC SCN` for DeviceGray/DeviceRGB/DeviceCMYK (named `/DeviceRGB` etc. and `/G`/`/RGB`/`/CMYK`); unknown colour space or pattern colour usage → recorded-skip (patterns are WP 1.6) and keep the stream going.
- Path ops: `m l c v y re h`; paint ops `f F f* B B* b b* S s n`; clip `W W*` (clip applies at next paint/`n` per PDF semantics — get this right: `W` sets pending clip; the clip takes effect at the next path-painting operator, including `n`); correct even-odd/nonzero flags.
- ExtGState (`gs`): look up the ExtGState resource in `doc` (`resource_extgstate`); apply `ca`/`CA`/`LW`/`LC`/`LJ`/`ML`; `/BM` only Normal (others → recorded-skip); `/SMask` → recorded for WP 1.7b (skip now); `/D` dash → recorded-skip; unknown keys ignored.
- Forms (`Do`): Form XObject from resources: apply `/Matrix`, clip to `/BBox`, use the form's `/Resources` (with fallback to parent per spec), nested forms (with a recursion depth limit, e.g. 12, on hit → recorded-skip not trap), colour/graphics-state isolation via q/Q. Unknown XObject subtype (Image) → recorded-skip for now (images are 1.3b/1.4). `Do` with missing XObject → skip recorded.
- Operators out of this WP's scope (text ops `BT`…`"`, `BI` inline images, `sh`, `BI/ID/EI`): **skip gracefully and count** (a `BT`/`ET` region can be skipped as a block or token-by-token — document; `BDC`/`EMC`/`BMC` ignored; `d0`/`d1` outside Type 3 ignored). Unknown operators: recorded (`count_unknown_operators` from 1.1b) and skipped; the stream continues (R8).
- Malformed operand sequences (stack underflow, wrong operand type): never trap — record a skipped op (or `fails` only for structural document failures) and clear/recover the stack so the rest of the page still interprets; document the recovery policy; test it.
- Output: `DisplayList` + skipped/unknown counters (for the viewer's status warning later).
- Tests (`interp/interp_tests.blood`, `dl/dl_tests.blood`): **every implemented op maps 1:1 to a test assertion** (a table-driven test or one test per op is fine; include `G` and `K` explicitly per P1-R24); q/Q restore; cm concat; clip-at-paint semantics incl. `W n`; even-odd; alpha from ExtGState; line state; Forms (Matrix, BBox clip, nested resources, depth limit, colour isolation); unknown operator recorded + stream continues; malformed stack recovery; determinism (interpret twice → identical encode bytes); golden serialization literal; fixture spot-checks: `paths-basic`, `clips`, `colour-alpha`, `forms-xobject` interpreted from the committed fixtures give the expected op structure/counts and stable golden bytes (use `tests/fixtures/synthetic/*.pdf` — the fixtures exist now; `doc.open` can read them). Fixture pages with text/images may have skipped ops — that's fine; assert the path/clip/colour/form ops land.

## Out of scope

Text state/glyph runs (1.2b), rasterizer (1.3a/1.3b), images/inline decode (1.4), patterns/shadings (1.6), fonts (1.5a/1.5b), soft masks/groups (1.7a/1.7b), CLI (1.8), any change to `tools/fixtures`, `tests/fixtures`, `doc/`, `filters/`, `content/`.

## Rules

- Standing orders: well-written, robust, SECURE code; hostile content bytes; `fails`/recorded-skip not traps; tests that fail on regressions; **iterate** — self-review as a hostile reviewer, fix, re-run, repeat.
- Blood traps (round-0 report §3): no `let mut`; `get_view`/`get_cloned`; `[u8]`; owned data; full paths; `fails`; checked arithmetic; loops `for i in 0..n`; no `String`/`as`/`::`/`/* */`; sentence test titles; `blood check`/`lint`/`test` green; `blood-lint.json` stays `["unwired_export"]`.
- Commit incrementally with explicit paths (`dl/…`, `interp/…`, report); retry on `.git/index.lock`; never `git add -A`; never commit `out/`, scratch, `__pycache__`, `.corpus-cache`.
- Report at `docs/phase1/reports/wp-1.2a-engineer.md` early and update as things land: STATUS/SUMMARY/COMMITS/FILES/EVIDENCE/QUESTIONS/VERIFIER NOTES/NEXT (include the dl version, CTM policy, ops list, serialization format summary). If you approach the turn budget: commit WIP + report, stop.
- Private corpus off-limits; don't edit `PLAN.md`, `docs/phase1/PLAN.md`, `TEAM_LOG.md`, `ACCEPTANCE.md`, `VERIFICATION.md`, `docs/phase0/*`.
- Intervening coordinator/tester docs commits on top of `028bde7` are expected; the live tree is yours alone this round.
- QUESTIONS: conservative choice in code + flag in report; don't block.
