# Phase 1 — Round 2 — application-tester: verify WP 1.1a on pin `9cf2624` + append WP-1.1b acceptance plan

Resume of your Phase 1 acceptance session. Two parts: (1) execute the WP-1.1a verification on the pristine archive; (2) append the WP-1.1b acceptance-plan section (the engineer is starting WP 1.1b in parallel).

## Setup facts

- **Pin to verify:** `9cf2624` (`9cf26242a8adb5b959eb3bde00458f815d9355e4`) — the coordinator-composed report commit on top of the engineer's four code commits (`a871226` skeleton, `2dba587` filters, `d853ba4` filter tests, `ff3ebdf` doc + tests). Archive with `mkdir -p out/archive/9cf2624 && git archive 9cf2624 | tar -x -C out/archive/9cf2624`; run everything from that archive root, never the live tree.
- **The report `docs/phase1/reports/wp-1.1a-engineer.md` was composed by the coordinator from the engineer's final summary** (the session hit its 80-turn cap after committing). Treat the code commits as authoritative; the report's claims are compared, never accepted.
- **Rulings P1-R13..P1-R18** (coordinator accepted the engineer's deliberate choices — record as expected behaviour, not defects):
  - R13: `blood-lint.json` allows **only** `unwired_export`; `blood lint` exit 0 with that config is the expected state.
  - R14: Rotate maps any integer to the nearest multiple of 90 — expected cases: 90→90, 450→90, 180→180, 0→0, −90→270, 360→0 (non-multiples like 45→90). Output must be one of 0/90/180/270.
  - R15: CropBox defaults to MediaBox; an explicit CropBox is returned as-is (no MediaBox intersection yet) — expected at this WP; note for later rendering WPs.
  - R16: `/Contents` array streams are joined with one `\n` between streams; cumulative limit 134,217,728 bytes → over-limit `fails`.
  - R17: missing MediaBox → `MissingMediaBox`; degenerate/reversed-normalizing boxes → `InvalidBox` (fails, not traps).
  - R18: inline scanner: `scan_inline_image` (heuristic: whitespace-delimited `EI` + token-continuation check) and `scan_inline_image_known_length` (whitespace then `EI`; for inline dicts carrying a length). The 1.1b tokenizer will use the known-length variant when a length is present.
- Coordinator pre-check on `ff3ebdf` (repeat it yourself): `blood check` → `ok: check`; `blood lint` → `ok: 0 lint findings`; `blood test` → `listed=0 picked=34 executed=34 passed=34 failed=0 skipped=0 refused=0`; `blood build heme.main -o out/heme` → `ok: built heme.main -> out/heme`; `./out/heme` prints `usage: heme <render|info> ... (CLI lands in WP 1.8)` and exits 2.
- Environment line: capture `tools/env_note.sh` output for the verification header (record commit `9cf2624`).

## Part 1 — verify WP-1.1a (do this first)

1. Execute **all 25 rows** of `docs/phase1/ACCEPTANCE.md` §`WP-1.1a acceptance plan` on the archive. Your own commands, own observations; map each row to quoted test titles/assertions in `doc/doc_tests.blood`, `filters/filters_tests.blood`, `main_tests.blood` and the source files.
2. Also judge the substance, not only greps: are the assertions real (not vacuous)? Do the LZW EC1/EC0 vectors actually distinguish the flags? Does the inline scanner test really embed `EI` bytes? Do the `fails` tests assert specific error variants? Is untrusted input never `v[i]`-indexed? Note any weakness as a finding with severity.
3. Write `docs/phase1/VERIFICATION.md` (create it): header + environment line + top status line (`Status: WP-1.1a <PASS|FAIL> @ 9cf2624`), then a section:

```
## WP-1.1a verification — commit 9cf2624 — verdict: PASS|FAIL
```
with a per-row table (check id | result | observed one-liner), quoted command output blocks for the headline gates, any `V-n` defects (numbering starts at V-1; id, check id, severity P0/P1/P2, evidence, what would close it), and a short `Substance review` paragraph.
4. Update `docs/phase1/ACCEPTANCE.md`: record the WP-1.1a per-row results at pin `9cf2624` (add a `Result at 9cf2624` column to that table, or an adjacent result table — keep the existing columns intact) and mark the section index row for WP-1.1a accordingly.
5. If verdict FAIL: list each defect precisely; do NOT propose code fixes — the coordinator routes them to the engineer.

## Part 2 — append `## WP-1.1b acceptance plan`

After Part 1, append the WP-1.1b section to `docs/phase1/ACCEPTANCE.md`: `content` tokenizer + operator table (`docs/phase1/PLAN.md` WP 1.1b, rulings P1-R2/P1-R8/P1-R11/R18). Rows should cover at least:

- module `content/content.blood` (`namespace heme.content`) + `content/content_tests.blood`; `blood check`/`lint`/`test` green with the new tests.
- tokenizer round-trips a synthetic stream containing every Tier-1 operator (list from PLAN §4.1: q Q cm m l c v y re h f F f* B B* b b* S s n W W*; g G rg RG k K cs CS sc scn SC SCN; gs; Do; sh; BT ET Tf Tm Td TD T* TL Tc Tw Tz Ts Tr Tj TJ ' "; d0 d1; BDC/EMC; BI/ID/EI) and all token kinds (int/real numbers incl. negative and leading `.5`; names incl. `#xx` escapes; literal strings with escapes `\n \r \t \b \f \( \) \\ \ddd` octal + line continuation + nested parens; hex strings odd-nibble/whitespace; `<<`/`>>` dicts; arrays; true/false; null; comments; operators).
- inline images: `BI … ID <payload> EI` parsed to a token carrying the inline dict params + payload bytes; payload containing literal `EI` bytes is not cut early; the known-length variant used when the inline dict has a length (P1-R18).
- unknown operators: yield a **recorded token** (not an error, not a trap) and the token stream continues; the operator table classifies the Tier-1 operators (there is a way for the interpreter/status warning to count unknown operators).
- malformed input: unterminated string, unterminated hex, garbage bytes → `fails` value, never a trap; large/over-long inputs bounded (no unbounded allocation/trap).
- byte positions/offsets are recorded on tokens (or an equivalent the interpreter can use), and the tokenizer is fenced out of WP 1.2a's interpreter work (no interp yet).
- baseline at `9cf2624`: `content/` absent → rows fail now (negative self-test).

Each row: check id (e.g. `W1.1b-01`…), observable truth, exact check command, expected, baseline. Keep the same table shape as WP-1.1a.

## Rules

- Read-only on code; no implementation, no commits. You own only `docs/phase1/ACCEPTANCE.md` and `docs/phase1/VERIFICATION.md`.
- Private corpus untouched; labels/numbers only; no private names/paths/hashes in committed files.
- Write files early and patch results in as probes finish (small edits), never one final write-up. Keep it efficient (~45 turns).
- Reply with `STATUS: DONE|PARTIAL|BLOCKED`, `SUMMARY`, `FILES`, `EVIDENCE`, `QUESTIONS`, `NEXT`.
