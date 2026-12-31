# Phase 1 — Round 1 — software-engineer: WP 1.1a (`doc` + `filters`) + package skeleton

You are the persistent `software-engineer` for Heme Phase 1. This is your first Phase-1 round: **WP 1.1a only**. Work in `/home/sheppe/projects/Heme` (owner-approved Phase 1; Phase 2 not started).

## Read first (in this order)

1. `docs/phase1/PLAN.md` — Phase 1 scope, WP table, **rulings P1-R1..P1-R12** (they bind this round: skeleton manifest, module layout, fails-not-traps, fixtures out of scope, commit craft).
2. `PLAN.md` §3 (architecture), §4.1 Tier 1, §5 Phase 1.
3. `docs/plan/reports/round0-software-engineer.md` — §1 (verified manifest/tests/layout), §3 **Blood traps** (read every row), §4 P3/P4.
4. `docs/phase0/PHASE0_REPORT.md` §3 — the verified `svg` rasterizer primitives you will build on later.
5. The `blood` skill in your profile (`skill_view name="blood"`): skill content + `references/language.md`, `references/errors.md`, `references/packages.md`, `examples/*.blood`.
6. The `pdf` package API in the Blood store: use `blood show --docs <sym>` / `blood guide packages` / read the package sources under the Blood store (`~/.hermes/bot-desktop/xdg/.cache/blood/v1/pkgs/`, the `pdf` package) to learn what the `pdf` crate already gives you (xref tables/streams, object streams, page tree, filters Flate/ASCIIHex, stream decoding, object access).

## Task — WP 1.1a

**A. Package skeleton (P1-R1).** At the repo root create `package.blood` (`name: "heme"`, `entry: "heme.main"`, deps `pdf`, `svg`, `image`, `text.font`, `ui` with `allow_ffi: true` + `allow_callbacks: ["blood_ui_live_relayout_cb"]`, `ui.app` with `allow_ffi: true`, `caps: [.Fs, .Stdio]`), run `blood pkg lock` (commit `package.lock`), and a minimal `main.blood` (`pub fn main() -> u8` — prints usage and returns 2; the CLI is WP 1.8). No nested `package.blood`. `blood check`, `blood lint`, `blood test` must pass on the skeleton.

**B. `doc/` module (`namespace heme.doc`)** — Heme's document layer over `pdf`:
- xref tables and xref streams (follow `/Prev`), object streams; minimal object model helpers (deref, dict lookup, arrays, numbers, names, streams) sufficient for the WPs that follow.
- page tree walk: page count, per-page **inherited** MediaBox, CropBox (default = MediaBox), Rotate (inherited, default 0, normalized to 0/90/180/270), Resources (inherited).
- content-stream assembly for a page: `/Contents` single stream or array of streams concatenated in order (with a separator so tokens can't merge); decoded bytes.
- resource lookups the interpreter will need: Font, XObject, ExtGState, ColorSpace, Pattern, Shading by name (return `Option`/`fails`).
- page info: `pages()`, `page_box(i)`, `page_rotate(i)`, `page_content(i)`.

**C. `filters/` module (`namespace heme.filters`)** — decoders not already covered by `pdf` (delegate to `pdf` where it already decodes correctly; do not duplicate):
- ASCIIHexDecode, ASCII85Decode (with `~>` terminator), RunLengthDecode, LZWDecode (EarlyChange 1 and 0), DCTDecode bridge to `image.jpeg_decode` (check its real signature with `blood show --docs`), predictor hooks: PNG predictors 10–15 (None/Sub/Up/Average/Paeth) and TIFF predictor 2 — on top of decoded Flate bytes (and consistent with how `pdf` applies DecodeParms, if it does).
- inline-image byte scanner: given content bytes and the position after `ID`, find the end of the inline image payload robustly (whitespace-delimited `EI` boundary rules; payload may contain literal `EI` bytes inside binary data — the scanner must not stop inside the data) and return `(payload_range, next_pos)`.

**D. Tests (`doc/doc_tests.blood`, `filters/filters_tests.blood`)** — build tiny synthetic PDFs/streams inline as byte arrays (the committed fixture generator is WP 1.1c — do not create `tools/fixtures` or `tests/fixtures/` this round):
- doc: page count; inherited MediaBox/CropBox/Rotate through a 3-level page tree; Rotate normalization; content array concatenation; resource lookup; xref stream + object stream (can be hand-built minimal PDF bytes); compressed stream decode via Flate.
- filters: ASCIIHex (odd digit, whitespace), ASCII85 (with and without `z`, terminator), RunLength (literal + repeat, EOD 128), LZW with EarlyChange 1 and 0 on a known byte sequence, PNG predictors 10–15 vectors, TIFF predictor 2, DCT bridge on a tiny JPEG (or a bytes-level unit check if `image.jpeg_decode` needs a real JPEG — build the smallest valid one from a fixed byte array), inline image scanner (payload with embedded `EI` bytes, `BI … ID … EI` forms).
- Every failure path returns a `fails` value (assert with `try … catch`); no traps on truncated/garbage input. Include at least one truncated-stream and one malformed-xref test proving `fails`, not trap.

## Out of scope this round

Content tokenizer/operator table (1.1b), fixture generator + `tools/fixtures` + `tools/check_fixtures.py` + `tests/fixtures` (1.1c), interpreter/display list (1.2a/1.2b), rasterizer (1.3a+), CLI implementation (1.8), viewer (Phase 2). Do not add dependencies beyond the manifest.

## Rules of engagement

- **Standing orders:** Produce well-written, robust, and SECURE code (idiomatic Blood, validate every input, failures are `fails` values, no silent failures, tests that would fail if the change regressed). Treat PDF input as hostile bytes. **Iterate:** the first working version is a draft — review your own diff as a hostile reviewer, fix every weakness, re-run, repeat.
- **Blood traps** (round-0 report §3): no `let mut`; `get_view`/`get_cloned` not `v[i]`; `[u8]` for PDF bytes (never slice `str`); owned `Vec<u8>` at boundaries (no escaping views); full paths, no imports; `fails` with enum variants; clamp/checked arithmetic for untrusted sizes; loops `for i in 0..n`; no `String`/`as`/`::`/`/* */`; sentence test titles; `blood check`/`lint`/`test` green.
- **Commit incrementally** with explicit paths (skeleton first, then doc, then filters, then tests, then report); retry on `.git/index.lock`; never `git add -A`; never commit scratch/binaries/`out/`/`.corpus-cache`/`__pycache__`. An intervening coordinator docs commit on top of `6de46a7` is expected, not a conflict.
- **Write your report early and update it as things land:** `docs/phase1/reports/wp-1.1a-engineer.md` — `STATUS: DONE|PARTIAL|BLOCKED`, `SUMMARY`, `FILES`, `EVIDENCE` (commands run + quoted output), `QUESTIONS`, `NEXT`, plus a short **verifier notes** list (environment quirks, deliberate choices the tester must not re-derive). If you approach the turn budget: commit WIP, write the report, stop.
- **QUESTIONS:** ask rather than guess in the report; do not block the round on them — implement the conservative choice and flag it.
- The private corpus is off-limits (never open it). Do not edit `docs/phase1/PLAN.md`, `TEAM_LOG.md`, `ACCEPTANCE.md`, `VERIFICATION.md`, or `docs/phase0/*`.
