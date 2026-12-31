# Phase 1 — Round 2 — software-engineer: WP 1.1b (`content` tokenizer + operator table)

Resume of your Phase 1 engineer session. WP 1.1a is landed and committed (`a871226`, `2dba587`, `d853ba4`, `ff3ebdf`; report `9cf2624`); the tester is verifying it in parallel on an archive — **do not touch WP 1.1a files this round** unless a defect comes back later. Your WP for this round: **WP 1.1b only**.

## Read first

1. `docs/phase1/PLAN.md` — WP table row 2, rulings **P1-R2, P1-R4, P1-R8, P1-R11, P1-R12, P1-R18** (add your new rulings context: R13 lint config stays narrow; R18 inline scanner heuristic + known-length variant).
2. `docs/phase1/reports/wp-1.1a-engineer.md` — what 1.1a shipped (use its `heme.doc` + `heme.filters` APIs; `scan_inline_image` / `scan_inline_image_known_length`; `decode_stream_dict`).
3. `docs/phase1/ACCEPTANCE.md` §`WP-1.1a acceptance plan` as the style of contract the tester will apply; your WP 1.1b acceptance section is being appended by the tester in parallel — implement the DoD below and the PLAN §4.1 operator list.
4. `blood` skill (`skill_view name="blood"`) — language + traps (round-0 report §3).

## Task — WP 1.1b: `content` tokenizer + operator table

Create `content/content.blood` (`namespace heme.content`) and `content/content_tests.blood` (sibling, same namespace, sentence-style test titles). One package; no nested `package.blood`.

**A. Tokenizer** over content-stream bytes (`[u8]`, owned input — no `str` slicing):
- Token kinds: integer / real numbers (signs, leading `.5`, trailing `3.`, huge values bounded; reject malformed like `1.2.3` as `fails` or run-together operator per PDF syntax — document your choice), names with `#xx` escape decoding (`/Foo#20Bar`, `/A#23B`), literal strings `(...)` with escapes `\n \r \t \b \f \( \) \\ \ddd` octal (1–3 digits) and backslash line continuation, balanced nested parens, hex strings `<...>` (whitespace ignored, odd nibble padded with 0), `<<` / `>>` dict delimiters (brackets as tokens; the interpreter builds dicts), arrays `[` `]`, booleans `true`/`false`, `null`, operators (bare keyword tokens), comments `%` to end-of-line, whitespace `\0 \t \n \f \r space`.
- **Inline images:** `BI` keyword → parse key/value pairs until the `ID` keyword → one whitespace delimiter → payload → `EI`. Use `heme.filters.scan_inline_image_known_length` when the inline dict carries a length (`/L`, `/Length`, or `/DL`? — check the corpus shapes in PLAN §2/§4.1: Flate strips with `/L`; handle `/L` and `/Length` at minimum) and `heme.filters.scan_inline_image` otherwise (P1-R18). Produce a token that carries the parsed inline dict params and the payload byte range/owned bytes so WP 1.4 can decode it. A payload containing literal `EI` bytes must not be cut early (test it).
- **Unknown operators** yield a recorded token (e.g. `.Operator { name, known: false }` — design the enum), never an error/trap; tokenization continues.
- **Operator table:** classify the Tier-1 operator set from PLAN §4.1 — path construction/paint/clip: `q Q cm m l c v y re h f F f* B B* b b* S s n W W*`; graphics state: `gs`; colour: `g G rg RG k K cs CS sc scn SC SCN`; text: `BT ET Tf Tm Td TD T* TL Tc Tw Tz Ts Tr Tj TJ ' "`; Type 3: `d0 d1`; XObjects: `Do`; shading: `sh`; marked content: `BMC BDC EMC` (+ property names inside BDC); inline: `BI ID EI`; plus any operator that must be recognised-and-skipped (`d` dashes, `ri`, `i`, `w`, `J`, `j`, `M`, `ri`, `BX`/`EX` compatibility) classified as known-skip or unknown — your table, but the interpreter must be able to (a) dispatch by operator id and (b) count unknown operators. A simple enum + classification function is fine; no dynamic strings in hot loops.
- Token stream representation suitable for WP 1.2a (`interp`): owned token enum with byte offsets (position/length) on tokens so the interpreter can report/skip precisely; iterator/next-token API over `[u8]` that returns `fails` on malformed input, never traps; bounded (limits on token/string/array sizes, no unbounded allocation).
- **Robustness:** unterminated string/hex/comment-at-EOF edge cases, garbage bytes → `fails`; unknown operators are NOT failures; empty stream → empty token list; inline image missing `EI` → `fails`.

**B. Tests** (must be substantive, not just existence):
- round-trip a synthetic stream containing every Tier-1 operator once (from the list above) and assert the operator sequence + classification;
- every token kind incl. numeric edge cases, name escapes, string escapes (all of `\n \r \t \b \f \( \) \\` + octal + continuation + nested parens), hex strings (odd nibble, embedded whitespace), dicts/arrays/booleans/null, comments;
- inline image: Flate strip with `/L`, raw strip, 1-bit stencil, payload containing literal `EI` bytes (assert payload length/bytes and next token after `EI`), known-length vs heuristic path;
- unknown operator recorded + stream continues (e.g. `99 0 obj` style garbage operator `zz` between tokens);
- malformed inputs (`(unterminated`, `<abc`, `BI /W 1 ID` with no EI, `%` comment at EOF, huge numbers) → `fails`, asserted via `try … catch` (no trap aborts `blood test`);
- offsets: assert byte offsets/positions for a small stream.

## Out of scope this round

Interpreter / graphics state / display list (1.2a/1.2b), fixtures generator + `tests/fixtures` + `tools/fixtures` (1.1c), rasterizer (1.3a+), CLI (1.8). Do not edit `doc/` or `filters/` unless you find a real bug in the API you consume — if you do, fix minimally in a separate commit and note it in the report (the tester is verifying 1.1a at pin `9cf2624`; a doc/filters change after that pin will need a follow-up verification note — prefer not to touch them).

## Rules of engagement

- Standing orders: well-written, robust, SECURE code; hostile PDF bytes; `fails` values not traps; tests that fail on regressions; **iterate** — review your diff as a hostile reviewer, fix weaknesses, re-run, repeat.
- Blood traps (round-0 report §3): no `let mut`; `get_view`/`get_cloned`; `[u8]`; owned data; full paths; typed `fails`; checked arithmetic; `for i in 0..n`; no `String`/`as`/`::`/`/* */`; sentence test titles; `blood check`/`lint`/`test` green (keep `blood-lint.json` narrow — only `unwired_export`).
- Commit incrementally with explicit paths (`content/content.blood`, `content/content_tests.blood`, report); retry on `.git/index.lock`; never `git add -A`; never commit `out/`, scratch, `__pycache__`, `.corpus-cache`.
- **Report:** write `docs/phase1/reports/wp-1.1b-engineer.md` early and update as things land — `STATUS: DONE|PARTIAL|BLOCKED`, `SUMMARY`, `COMMITS`, `FILES`, `EVIDENCE` (commands + quoted output), `QUESTIONS`, `VERIFIER NOTES`, `NEXT`. If you approach the turn budget: commit WIP + report, stop.
- Private corpus off-limits; do not edit `PLAN.md`, `docs/phase1/PLAN.md`, `TEAM_LOG.md`, `ACCEPTANCE.md`, `VERIFICATION.md`, `docs/phase0/*`.
- An intervening coordinator/tester docs commit on top of `9cf2624` is expected, not a conflict.
- QUESTIONS: rule conservatively in code, flag in report; don't block.
