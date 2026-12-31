# WP 1.1b — software-engineer report (`content` tokenizer + operator table)

## STATUS

DONE — `heme.content` tokenizer, operator table, inline-image token parsing implemented and committed; 58/58 tests pass, `blood check` / `blood lint` clean. Also landed the P1-R19 addendum test in `doc/doc_tests.blood` (test-only; no `doc`/`filters` code changed).

## SUMMARY

- `content/content.blood` (`namespace heme.content`, ~1080 lines):
  - Owned token model: `Token { start, end, unknown, kind }` with `TokenKind::{Int, Real, Name, LiteralString, HexString, ArrayStart, ArrayEnd, DictStart, DictEnd, Bool, Null, Operator, InlineImage}`. Every token carries its raw content-stream byte span.
  - Numbers: optional sign, digits, optional single dot (`.5`, `3.`, `+.5`, `-0`, i64 min/max accepted); strict whole-token validation so `1.2.3`, `12a`, `--5`, `1-2`, `.`, `+` fail `BadNumber`; i64 overflow fails `NumberOverflow`; tokens longer than `MAX_NUMBER_CHARS=64` fail `NumberTooLong`; real parsing bounded to ±1e300.
  - Names: `/...` regular chars with `#xx` decoding (`/Foo#20Bar`, `/A#23B`, `/A#2F B`, `/X#FF`, empty `/`); malformed `#` fails `BadNameEscape`.
  - Literal strings: `\n \r \t \b \f \( \) \\`, 1–3 octals `\ddd` (value masked to low 8 bits), backslash CR/LF/CRLF continuation, raw CR/CRLF/LF normalized to LF, nested balanced parentheses (inner parens preserved), unknown `\x` emits `x`; unterminated fails.
  - Hex strings `<...>`: PDF whitespace ignored, odd trailing nibble padded with 0, empty `<>` allowed; bad digit/unterminated fail.
  - Containers/booleans/null: `<<`/`>>`, `[`/`]`, `true`, `false`, `null`; comments `%` to EOL.
  - Inline images: `BI` key/value pairs (names/ints/reals/names/strings/bools/null/nested arrays/dicts) until `ID`; `/L` or `/Length` (non-negative int) selects `heme.filters.scan_inline_image_known_length`, otherwise `heme.filters.scan_inline_image` (P1-R18); produces one `Token` with `kind = .InlineImage(InlineImage { params, payload, payload_start, payload_end, has_length })` owning payload bytes; missing ID/EI/negative or non-int length fails.
  - Unknown operators: `.Operator(.Unknown(Vec<u8>))` with `Token.unknown = true`, never an error; known operators use `.Operator(.Known(OperatorId))` with no allocation; `count_unknown_operators(tokens)` provided.
  - Operator table: 73 `OperatorId` variants covering all Tier-1 operators from PLAN §4.1 (`q Q cm m l c v y re h f F f* B B* b b* S s n W W*`, `g G rg RG k K cs CS sc scn SC SCN`, `gs Do sh`, `BT ET Tf Tm Td TD T* TL Tc Tw Tz Ts Tr Tj TJ ' "`, `d0 d1`, `BMC BDC EMC MP DP`, `BI ID EI`) plus known-skip ops (`d ri i w J j M BX EX`); `operator_id`, `operator_name`, `operator_class` (`OperatorClass::{Path, GraphicsState, Color, Text, Type3, XObject, Shading, MarkedContent, InlineImage, Skip, Unknown}`), `classify_operator`.
  - Streaming API: `Tokenizer.new()` / `Tokenizer.next_token(data) -> Option<Token> fails` / `Tokenizer.position()` plus `tokenize(data) -> Vec<Token> fails`.
  - Caps: `MAX_NUMBER_CHARS=64`, `MAX_NAME_BYTES=1_048_576`, `MAX_STRING_BYTES=16_777_216`, `MAX_INLINE_BYTES=134_217_728`, `MAX_INLINE_PARAMS=128`, `MAX_INLINE_ARRAY=65_536`, `MAX_INLINE_DEPTH=16`, `MAX_TOKENS=1_000_000`; checked arithmetic and bounds every allocation.
  - Typed `Error` enum (`UnterminatedString`, `UnterminatedHexString`, `UnterminatedComment`, `BadHexString`, `BadNameEscape`, `BadNumber`, `NumberOverflow`, `NumberTooLong`, `UnexpectedByte`, `UnexpectedDelimiter`, `TokenTooLarge`, `TooManyTokens`, `BadInlineImage`, `UnclosedArray`, `UnclosedDict`, `InlineNesting`, `Scan { err: filters.Error }`) with `format_error`.
- `content/content_tests.blood` (`namespace heme.content`): 23 tests covering all operator round-trip + classification, numeric edges/bounds, name escapes, all literal string escapes/octal/continuation/nesting/EOL normalization, hex strings, nested dict/array containers, booleans/null/comments, unknown operator recording + count, token offsets, inline images (known-length with embedded ` EI Q` payload, heuristic raw strip, 1-bit stencil with literal `EI` bytes, embedded whitespace-EI invalid continuation, dict param + zero length, iterator API), malformed/garbage fails variants, limits/nesting, error formatting.
- P1-R19 addendum: added `doc/doc_tests.blood` test `"doc normalizes reversed corner order rectangles"` (reversed MediaBox `[300 400 0 0]` → `Rect 0,0,300,400`; reversed CropBox `[200 150 100 50]` → `Rect 100,50,200,150`) with a small synthetic PDF builder. No `doc/doc.blood` or `filters/` change.

## COMMITS

| Commit | Subject |
|---|---|
| `666e53f` | phase1(1.1b): content tokenizer, inline images, and operator table |
| `260b45d` | phase1(1.1b): content tokenizer and operator table tests |
| `2c71b5b` | phase1(1.1b): expand content tokenizer tests (inline round-trip, nesting, limits, offsets) |
| `182e7ce` | phase1(1.1a): pin reversed-order box normalization test (P1-R19) |

## FILES

- `content/content.blood` (new)
- `content/content_tests.blood` (new)
- `doc/doc_tests.blood` (test-only addendum for P1-R19, commit `182e7ce`)
- `docs/phase1/reports/wp-1.1b-engineer.md` (this report)

## EVIDENCE

```
$ blood check
ok: check
$ blood lint
ok: 0 lint findings
$ blood test
ok listed=0 picked=58 executed=58 passed=58 failed=0 skipped=0 refused=0
$ blood test --list | grep -c heme.content
23
$ blood build heme.main -o out/heme
ok: built heme.main -> out/heme
$ git ls-files '*.pdf' | wc -l
0
```

Grep checks from the WP-1.1b acceptance rows (all non-empty): `name` 25, `#4` present, `octal` 5, `escape` 6, `nested` 8, `dict` 10 / `array` 8, `operator` 26+45, `unknown` 27+18, `inline` 87+40, `EI` 11, `catch` 1 (helper `tokenize_err` captures `Option<Error>` to avoid silent-catch lint; tests assert specific variants), `unterminated` 5, `malformed` 2, `garbage` 1, `limit` 24+5, `depth` 10, `offset` 18+3, `pos` 30+6. Forbidden greps (`/\*`, `let mut`, `::`) print nothing. `find content -maxdepth 1 -type f` prints exactly the two files; `find . -name package.blood` prints only `./package.blood`.

## QUESTIONS (ruled conservatively; flag if different)

- **Comment at EOF**: per the brief's malformed list and robustness bullet, a `%` comment must reach CR/LF before EOF; `"1 % trailing"` fails `.UnterminatedComment`. (PDF 32000-1 allows EOF to end a comment; if the coordinator prefers tolerant EOF comments, it is a one-line change in `skip_ws_comments` plus updating one test.) Test titles: `content tokenizes dicts arrays booleans null and comments` asserts the fail variants.
- **Run-together tokens**: numeric tokens are strict whole-token (`1.2.3`, `12a` → `BadNumber`); run-together operator letters (`qQ`) are a single unknown operator token (recorded, not error, not split). `99 0 obj` works: two ints then unknown operator `obj`.
- **Inline length keys**: `/L` and `/Length` only (per P1-R18); `/L`/`/Length` must be a non-negative integer or the token fails `BadInlineImage`. `/DL` is not treated as a payload length.
- **Octal overflow**: `\ddd` values above 255 are masked to the low 8 bits (`\777` → `0xFF`).
- **Limits**: values listed above; `MAX_TOKENS` is enforced in `next_token` (not directly exercised by a 1M-token test for runtime cost; name-size, inline-param count, and inline-nesting limits are tested).
- **Inline heuristic ambiguity**: P1-R18 accepted; known-length path test deliberately embeds `" EI Q"` bytes inside the payload to prove it is not cut early; heuristic test proves non-boundary `EI` and ` EI ` + invalid continuation bytes are skipped.

## VERIFIER NOTES

- `Tokenizer` is `@derive(Copy)` (two `u64` fields) to satisfy `unmarked_copy` without widening `blood-lint.json` (still `allow: ["unwired_export"]` only, P1-R13). `next_token(mut t, data)` still threads state through the caller's `Tokenizer`; iterator test confirms `position()` advances and repeated `next_token` yields all 6 tokens then `.None`.
- `Token.unknown` is the uniform flag for unknown-operator tokens; `count_unknown_operators(tokens: [Token])` reads it.
- Token offset semantics: `start`/`end` are the raw content-stream span (inline image token spans `BI` through `EI`; its payload range is separately `payload_start`/`payload_end`). `Tokenizer.position()` returns the next unconsumed byte position and advances to `data.len()` when EOF is reached.
- `content/content_tests.blood` uses `tokenize_err` which catches into `Option<Error>` (no silent drop) and returns specific variants; tests avoid traps by asserting via `is .Some(.Variant { .. })`.
- P1-R19 addendum is deliberately a separate commit (`182e7ce`) touching only `doc/doc_tests.blood`; the WP-1.1a archive verification at `9cf2624` stays valid for production code, but a follow-up note should include `182e7ce` when the tester re-archives the current pin.
- `blood-lint.json` unchanged; `package.blood` unchanged (6 deps); `main.blood` stub unchanged; no out-of-scope directories.

## NEXT

WP 1.1c (synthetic fixture generator + committed fixtures + `tools/check_fixtures.py`) then WP 1.2a (`interp` + frozen `dl`).
