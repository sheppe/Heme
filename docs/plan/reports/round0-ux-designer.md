# Heme v0.1 viewer UX spec — round 0

**Author:** ux-designer · **Status:** planning draft for owner confirmation · **Feeds:** PLAN.md §4.2, Phase 2 WP 2.1–2.5
**Scope:** user-visible behaviour of the Linux v0.1 viewer. One document per window. Exact copy, keys, sizes and states below are normative; Phase 2 acceptance items are in §9.

**Conventions.** Copy is exact UTF-8: `…` U+2026, `—` U+2014, `·` U+00B7, button `−` U+2212, key `-` ASCII. `{name}` = file basename, `{n}`/`{N}` = page number/count. All Ctrl shortcuts bind to the `ui` `cmd` modifier on Linux (§7). Sizes are logical px at DPR 1; rendering uses DPR-scaled pixels.

## 1. Goal and feel

"Fast and convenient" means the document, not the app, is what the user notices:

- **Open → readable page.** `heme FILE` puts window, toolbar and page boxes on screen immediately; page 1 is sharp in ≤ 1 s on the reference machine (final number fixed by application-tester from Phase 1 timings).
- **Scrolling never blanks or janks.** Every visible page slot always shows one of: sharp render → scaled proxy → numbered placeholder. Background is never exposed inside a page slot. Rendering never blocks input.
- **Zoom stays crisp, never flashes.** The old raster is drawn scaled on the same frame; a sharp raster replaces it after settle. No blank page, no scroll jump, no tile seams.
- **No fuss.** No modals on open, no start/setup screen, no save prompts (nothing is editable), no spinners. One window, one document, obvious controls, plain-language errors with one next action.

Proposed feel targets (UX targets; application-tester sets final gate numbers):

| Moment | Target |
|---|---|
| Key/wheel to visible scroll movement | ≤ 1 frame (16.7 ms) at 60 fps |
| 100+ page continuous scroll | 60 fps sustained, zero blank frames (PLAN Phase 2 gate) |
| Window showing a document | visible area covered by render, proxy or placeholder within 100 ms |
| First page sharp (fit width, 1080p-class window) | ≤ 1 s proposed; calibrate from Phase 1 measurements |
| Zoom / rotate / jump | old view visible on same frame, no layout jump, sharp within render budget |
| Any UI action while rendering | responds within 1 frame; no blocked UI > 100 ms |

## 2. Layout and visual language

Default window **1100 × 900** (clamped to work area; placement is WM-controlled); minimum **800 × 560**. Dark theme only (no theme switch in v0.1).

- **Toolbar (36 px, top):** left `Open…`, then filename (basename, middle-ellipsized, shrinks to zero before any control clips). Right cluster in order: `−`, `+`, `Fit width`, `Fit page`, `Rotate`, `Full screen` / `Exit full screen`. `Fit width` / `Fit page` show active style only while that mode is active. The toolbar is present in every state.
- **Canvas:** continuous vertical stack of all pages, top-aligned, 16 px top/bottom padding and 16 px page gaps; pages horizontally centred. Page `#FFFFFF` with 1 px outside outline `#3C3C3C`; canvas `#1E1E1E`.
- **Status bar (24 px, bottom):** left page field `Page [ n ] of N`; centre skipped-content warning (amber, only while current page has skipped content); right zoom readout `Fit width · {N}%`, `Fit page · {N}%` or `{N}%` (whole percent, rounded). Without a valid document: left `No PDF open`, centre/right empty.
- **Colours:** toolbar `#2B2B2B`; status bar `#242424`; borders `#3C3C3C`; text `#EDEDED`; muted `#9E9E9E`; disabled `#6A6A6A`; button hover `#3A3A3A`, pressed `#474747`; primary `#3B6FD4` (hover `#3462BE`, pressed `#2C55A8`, text `#FFFFFF`); secondary button transparent with 1 px `#4A4A4A` border; placeholder page `#E9E9E9`, placeholder text `#666666`; warning `#F0B24A`; error text `#FF9E9E` on dark, `#9B2C2C` on placeholder; focus ring 2 px `#7FB0FF`; picker scrim black 55%, panel `#2B2B2B` with 1 px `#4A4A4A`; selected row `#2F4A78` with `#FFFFFF` text; row hover `#343434`.
- **Metrics:** toolbar buttons 26 px high, 8 px side padding, 4 px radius, 6 px gap, 12 px bar side padding; 13 px UI text, 12 px status text, 20 px error heading, 28 px empty title, default UI sans; picker 600 px wide, 20 px padding, rows 28 px, max height window − 64 px; vertical scrollbar 8 px overlay at right, thumb `#6A6A6A` (`#8A8A8A` hover), transparent track, visible whenever the document scrolls.

## 3. Interaction model

**Current page** = page with the greatest visible height in the canvas viewport; ties → earlier page. Recomputed continuously; drives page field and skipped-content warning.

**Open.** `heme` → empty state (§5). `heme FILE` → open FILE, opening state (§5). Opening a file replaces the current document; a failure enters the error state and the previous document is not kept. All open failures from CLI, recents or picker land in the error state (§5). `Open…` / `Ctrl+O` opens the `Open PDF` overlay (§4); picker closes when a choice is made. Recents: last 6 successfully opened documents, newest first, canonical-path deduped, persisted across restarts; missing paths pruned at load; current document counts as most recent.

**Scroll.** The canvas viewport is the area between toolbar and status bar. Vertical continuous; scrollbar drag/click; wheel scrolls vertically (line delta ≈ 48 px/notch, pixel delta 1:1). `PageDown`/`PageUp` move viewport height − 48 px (48 px overlap). Arrows and paging animate ≈ 120 ms ease-out, retargeting from the current position on a new press; Home/End instant. Offset clamped to [0, contentHeight − viewportHeight]. No horizontal scrollbar.

**Zoom.** Modes: `Fit width` (default), `Fit page`, percent. Fit viewport width = canvas width − 8 px scrollbar gutter; viewport height = canvas height. Fit modes compute one global scale from the widest/tallest page (after rotation), clamped 10–400%: fit width = viewport width ÷ max page width; fit page = min(viewport width ÷ max page width, viewport height ÷ max page height). Scale stays fixed while scrolling; recomputed on window resize, rotation and fit-mode change. Percent ladder for `+`/`−`/buttons: `10, 25, 50, 75, 100, 125, 150, 200, 300, 400%`; from a fit mode, `+`/`−` go to the adjacent step above/below the effective percent and enter percent mode; bounds clamp. `Ctrl+0` resets to 100%. Buttons/keys anchor the document point at viewport centre; `Ctrl+wheel` (if `ui` exposes modifier+wheel) anchors at pointer and steps the ladder. 100% = 1 PDF pt → 1 logical px × DPR; re-render at scale × DPR so fit width and 100% are sharp once settled. Zoom layout never jumps; painted old raster is scaled in place immediately.
- **Zoomed past viewport width:** content clips horizontally; view holds a horizontal pan offset. Left-drag on a page pans 1:1 on both axes when a page overflows horizontally (grab cursor); `Left`/`Right` pan 64 px when overflowing, no-op otherwise. Pan clamps so no background gap shows beside the overflowing page. Fit width, fit page, or any percent ≤ fit width resets pan to 0 and centres pages. Fit modes never overflow horizontally.

**Rotate.** `R` / `Rotate` = clockwise 90°; `Shift+R` = counter-clockwise 90°. Applied document-wide on top of each page's intrinsic `/Rotate`; persists for the open document, resets to 0 on opening another. Layout reflows instantly, fit scale recomputes from rotated sizes, centre anchor preserved, old rasters painted rotated as proxy, current page unchanged.

**Page jump.** Click page field or `Ctrl+G`: digits only, value selected. `Enter` commits, instantly scrolling target page top to viewport top (clamped to scroll range); out-of-range clamps to 1..N. `Esc` or click elsewhere cancels and restores the live value. Unfocused field updates live while scrolling.

**Full screen.** `F11` or `Full screen` toggles; toolbar and status bar stay visible in v0.1. Button label becomes `Exit full screen` with active style while full screen. If the WM refuses, state unchanged. `Esc` exits when no picker and no page-field edit is active.

**Focus and pointer.** Focus returns to the document after open completes, page-jump commit and toolbar activation; picker cancel returns focus to the document, or to `Open…` from empty state. Clicking canvas focuses the document. `Tab`/`Shift+Tab`: `Open…` → toolbar buttons in visual order → page field → document. `Enter` activates a focused button. While a document is displayed and no text field is focused, `Space` always pages the document — a clicked toolbar button never leaves `Space` activating it; in the empty/error states and inside the picker, `Space` activates the focused button instead. Focused control shows the 2 px ring. No text selection. While a text field is focused it consumes printable keys, arrows, Home/End and viewer letters/digits; only `Tab`, `Enter`, `Esc`, `Ctrl+O`, `Ctrl+Q` act as commands (`Esc` follows the priority order).

**Quit.** `Ctrl+Q`, window close or WM close: exit 0, no prompt. `Esc` priority: close picker → cancel page-field edit → exit full screen → no-op.

## 4. In-app file picker (`Open PDF`)

Overlay covering the whole window (scrim, centred panel 600 px wide, max height window − 64 px); focus is trapped in the picker while open. `Esc`, `Cancel` or a scrim click closes with viewer state unchanged. No subprocess, portal or native dialog.

- **Layout:** title `Open PDF`; if recents exist, `Recent` heading + up to 6 rows (basename left, directory muted right, middle-ellipsized; clicking a row closes the picker and attempts open); then `Location` field (current directory, editable) with `Up` button to its right; scrolling list; inline message line; footer right `Cancel` (secondary), `Open` (primary, enabled only when a `.pdf` row is selected). Keyboard `Tab` order: recent rows → Location → Up → list → Cancel → Open.
- **List:** only current directory entries: subdirectories shown `name/` first, then `.pdf` files (extension case-insensitive), each group case-insensitive alphabetical; dotfiles hidden. Empty list → muted `No PDFs here.`. Single click selects; double-click opens a directory or attempts a PDF open; `Enter` does the same on the selected row; `Backspace` (list focused) or `Up` goes to parent, disabled at `/`. Navigation clears selection, resets list scroll to top and keeps focus in the list (Location when empty).
- **Location navigation:** `Ctrl+L` or click focuses it and selects its text. `~` expands to `$HOME`; relative paths resolve against the current picker directory. `Enter`: existing folder navigates; existing `.pdf` file closes the picker and attempts open; existing non-PDF file shows `That's not a PDF file.`; missing path shows `That folder doesn't exist.`; unreadable folder shows `You don't have permission to open that folder.`. Inline messages are error-coloured, one line, cleared on next navigation.
- **Start directory:** directory of the open document, else directory of newest existing recent, else `$HOME`, else `/`. Initial focus: list when it has rows, else Location. Selecting or activating a PDF closes the picker and enters opening state. In the picker, `Space` activates a focused button.

## 5. Chrome, copy and states

**Window title.** `Heme` when no document; `{name} — Heme` while a document or its error is shown (em dash with spaces). Never a path.

**Empty state.** Toolbar: `Open…` enabled and focused, document controls disabled, filename empty. Canvas centred column: `Heme` (28 px), `Open a PDF to get started.` (muted), primary `Open…` button, then if recents exist `Recent` heading + up to 6 rows (basename, muted directory right, middle-ellipsized; full row clickable). Status bar: left `No PDF open`, centre/right empty.

**Opening state.** Canvas centred `Opening "{name}"…` on canvas colour until page tree is ready or open fails; then page boxes with placeholders appear. No spinner.

**Placeholder / proxy.** In-viewport page without a render: page-sized `#E9E9E9` box, 1 px `#3C3C3C` outline, centred `{n}` (24 px, `#666666`) with `Rendering…` (12 px, `#666666`) beneath. Every page entering the viewport starts as this placeholder until a render or proxy exists. A cached raster or lower-resolution proxy is drawn scaled in place whenever available; opening never shows bare canvas once page sizes are known.

**Skipped content warning.** If the current page recorded unsupported operators/features, status bar centre shows `Unsupported content skipped on this page.` in `#F0B24A`; the page renders best-effort. Non-fatal, never a dialog.

**Page failure.** A page that cannot be rasterized keeps its box and shows centred `Page {n} couldn't be displayed.` (error text `#9B2C2C` on `#E9E9E9`); other pages and scrolling unaffected.

**Error state** (unreadable / unsupported document). Toolbar: `Open…` enabled, document controls disabled, filename shown. Canvas centred: heading `Couldn't open "{name}"` (20 px; basename middle-ellipsized past 48 chars), reason (muted, from table), primary `Choose another file…` (initial focus; opens picker over this state). Status bar left `No PDF open`, centre/right empty. Nothing else.

| Condition | Reason copy |
|---|---|
| File missing | `The file doesn't exist.` |
| No read permission | `You don't have permission to read this file.` |
| Not a PDF | `This file isn't a PDF.` |
| Bad/corrupt structure | `This PDF is damaged and can't be read.` |
| No pages | `This PDF has no pages.` |
| Encrypted | `This PDF is password-protected, which isn't supported yet.` |
| Other unsupported document feature | `This PDF uses features that aren't supported yet.` |

**Exact copy index.** `Open…` · `−` · `+` · `Fit width` · `Fit page` · `Rotate` · `Full screen` · `Exit full screen` · `Choose another file…` · `Open PDF` · `Recent` · `Location` · `Up` · `Cancel` · `Open` · `Page` · `of` · `No PDF open` · `Heme` · `Open a PDF to get started.` · `Opening "{name}"…` · `Rendering…` · `No PDFs here.` · `Unsupported content skipped on this page.` · `Page {n} couldn't be displayed.` · `Couldn't open "{name}"`, plus the reason and picker-message tables.

## 6. Keyboard map

Linux: bind every `Ctrl+…` below to `ui`'s `cmd` modifier; UI copy and docs always say Ctrl.

| Key | Action |
|---|---|
| `Space` | Scroll down one page-step (viewport − 48 px); types a space in a focused text field |
| `Shift+Space` | Scroll up one page-step |
| `PageDown` / `PageUp` | Same as `Space` / `Shift+Space` |
| `Down` / `Up` | Scroll 64 px down / up |
| `Left` / `Right` | Pan 64 px left / right when a page overflows viewport width; otherwise no-op |
| `Home` / `End` | Top of document / bottom of last page (instant) |
| `Ctrl+G` | Focus page field, select value |
| `Enter` / `Esc` (page field) | Commit jump / cancel edit |
| `+` or `=` / `-` | Zoom in / out one ladder step (keypad `+`/`-` too) |
| `Ctrl+0` | Zoom reset to 100% |
| `1` / `2` | Fit width / Fit page |
| `R` / `Shift+R` | Rotate clockwise / counter-clockwise 90° |
| `F11` | Toggle full screen |
| `Ctrl+O` | Open picker (no-op if already open) |
| `Ctrl+Q` | Quit |
| `Tab` / `Shift+Tab` | Focus: `Open…` → toolbar buttons → page field → document |
| `Enter` (focused button) | Activate a focused button; in the empty/error states and picker, `Space` also activates |
| `Ctrl+wheel` | Zoom ladder step anchored at pointer — only if `ui` exposes modifier+wheel |
| Wheel | Vertical scroll |

## 7. Linux constraints and workarounds

- **No native file dialog** (`ui.desktop` → `Unsupported`): §4 in-app picker is the only open UI; browse by list/keys or type/paste a path. No portal, `zenity`/`kdialog`, or subprocess (PLAN §1.1).
- **No horizontal scrolling in `ui`:** fit-width/fit-page never overflow; zoom past fit-width uses clamped grab-drag and `Left`/`Right` pan, with no horizontal scrollbar; narrower pages sit centred with background gutters; fit width resets pan.
- **No IME on Wayland:** text entry is direct keys and paste only. Page field is digits only. Path entry supports ASCII paths; non-ASCII paths stay reachable by clicking directory rows (no typing) or paste if clipboard text is supported. No feature requires typing non-ASCII.
- **No screen reader / a11y tree on Linux:** every control has a visible text label (no icon-only controls; `−`/`+` are text glyphs next to the visible `Fit width`/`Fit page` buttons and the zoom readout); visible focus ring; full keyboard path; text contrast ≥ 4.5:1 (`#EDEDED` on `#2B2B2B` ≈ 12.1:1; `#9E9E9E` on `#2B2B2B` ≈ 5.3:1; `#666666` on `#E9E9E9` ≈ 4.7:1; `#FFFFFF` on `#3B6FD4` ≈ 4.8:1; `#9B2C2C` on `#E9E9E9` ≈ 6.2:1). No ARIA equivalents are claimed.
- **No notifications:** all feedback in-window (§5). **WM:** system decorations; placement and full screen are WM-controlled; if the WM grabs `F11`, the `Full screen` button remains. No native menu bar; toolbar + keys are the command surface.
- **Phase 0 assumptions to confirm in the `ui` seam:** runtime window-title update after startup; wheel delta + modifier state for `Ctrl+wheel`; `ui.Cmds.fullscreen` toggle and state reflection; paste into `ui` text fields on Wayland; key routing for focus/`Space`/`Esc`; grab cursor shape (nice-to-have, not acceptance). If runtime title update is unavailable, report it and treat the toolbar filename as authoritative.

## 8. Out of scope for v0.1 (viewer)

Annotations, editing, forms, signing, printing; text selection/copy; search; outline/bookmark panel, thumbnails, links; tabs, multiple documents per window, drag-and-drop open; password entry/unlock; native file dialog; light theme/theme switch; custom keybindings; session restore (zoom, scroll, rotation, page) — every open starts at page 1, fit width, rotation 0; in-picker filename filter; horizontal scrollbar; a11y tree/screen-reader output; desktop notifications; plus all PLAN.md §4.3 non-goals.

## 9. UX acceptance checklist (Phase 2)

Reviewer scores each item Pass/Fail with evidence (screenshot, capture, headless Scene test or frame timing). "Viewer state unchanged" = page, scroll, zoom, rotation unchanged.

| Id | Pass criterion |
|---|---|
| U1 | `heme` opens 1100×900 (clamped), title `Heme`, empty-state copy exact, `Open…` enabled/focused, document controls visibly disabled, status bar `No PDF open`. |
| U2 | `heme FILE` opens titled `{name} — Heme`, fit width, page 1 top-aligned 16 px below toolbar, page field `Page [ 1 ] of N`, focus on document. |
| U3 | Window enforces 800×560 minimum; at 800 px every toolbar control is visible and unclipped; filename shrinks/ellipsizes first. |
| U4 | Canvas shows all pages in order with 16 px gaps, `#1E1E1E` background, 1 px page outline, visible draggable scrollbar; scroll clamps at top/bottom. |
| U5 | During a 100+ page scroll every visible slot shows render, proxy or numbered placeholder with `Rendering…`; canvas background never inside a page slot; 60 fps sustained (PLAN gate). |
| U6 | `Down`/`Up` scroll 64 px; `PageDown`/`PageUp`/`Space`/`Shift+Space` scroll viewport − 48 px; holding repeats; Home/End reach true top/bottom; input never sticks. |
| U7 | Current page = greatest visible height, ties earlier; page field tracks at page boundaries and document bottom. |
| U8 | Default zoom fit width, readout `Fit width · {N}%`; window resize re-fits live without horizontal overflow; percent mode resize keeps percent. |
| U9 | `Fit page` fits page in both dimensions, readout `Fit page · {N}%`; active styling tracks mode; fit scale from widest/tallest page and constant while scrolling. |
| U10 | `+`/`−`/buttons step the ladder `10,25,50,75,100,125,150,200,300,400%`; from fit mode go to adjacent step and enter percent mode; bounds clamp; `Ctrl+0` = 100%; 100% on a 612×792 pt page = 612×792 logical px. |
| U11 | Zoom keeps centre document point fixed, no layout jump; old raster scaled same frame; sharp replacement in ≤ 1 s, no blank flash, no tile seams. |
| U12 | At 200% (wider than viewport): no horizontal scrollbar; Left-drag pans 1:1 clamped with no background gap; `Left`/`Right` pan 64 px; fit width resets pan and centres; arrows no-op without overflow. |
| U13 | `R`/`Rotate` clockwise, `Shift+R` counter-clockwise; fit recomputes from rotated size; centre anchor kept; old raster shown rotated; current page unchanged; new document resets rotation to 0. |
| U14 | Click or `Ctrl+G` selects page value; digits only; `Enter` puts target page top at viewport top (clamped) instantly; out-of-range clamps; `Esc`/click-away restores live value; unfocused field tracks scroll; label `Page [ n ] of N`. |
| U15 | `F11` and button toggle full screen; label switches `Full screen` / `Exit full screen`; `Esc` exits only when picker closed and page field not editing; chrome stays visible. |
| U16 | Title `{name} — Heme` (or `Heme`), never a path; long filename middle-ellipsized in toolbar; readout exact `Fit width · {N}%` / `Fit page · {N}%` / `{N}%`. |
| U17 | Focus returns to the document after open, jump and toolbar activation; picker cancel returns to the document, or `Open…` from empty state; Tab order `Open…` → toolbar → page field → document; focus ring visible; `Enter` activates; toolbar click then `Space` scrolls. |
| U18 | With page field focused, digits/`+`/`-`/`R`/`1`/`2`/`0`/`Space` edit the field only; `Ctrl+O`, `Ctrl+Q` still act; `Enter` commits; `Esc` priority holds. |
| U19 | Opening state shows `Opening "{name}"…`; placeholders follow; no spinner; first page sharp in ≤ 1 s (or tester's gate number) on the reference machine. |
| U20 | Error state for missing, permission-denied, non-PDF, damaged, no-pages and encrypted fixtures shows exact heading, reason and `Choose another file…` (initially focused); window responsive; doc controls disabled; button opens picker. |
| U21 | A fixture page that fails rasterization shows `Page {n} couldn't be displayed.` in its box; other pages render and scroll; no crash. |
| U22 | A page with skipped unsupported operators still renders; amber warning appears only while that page is current and clears elsewhere. |
| U23 | `Open…`/`Ctrl+O` opens `Open PDF` overlay with scrim, recents (if any), Location/Up/list; folders first then PDFs, case-insensitive, dotfiles hidden; empty folder `No PDFs here.`. |
| U24 | Picker: click selects, double-click opens/navigates, Enter opens/navigates, Backspace goes up (not at `/`), Up disabled at `/`, `Ctrl+L` focuses Location, `~`/relative paths resolve, `Open` enabled only on a PDF row, Cancel/Esc leaves viewer state unchanged. |
| U25 | Picker inline messages exact for missing folder, non-PDF path, unreadable folder; cleared on next navigation; choosing a PDF closes picker and enters opening state. |
| U26 | Start directory rule holds; recents max 6, newest first, deduped, persisted across restart, missing paths pruned at load, successful open adds top entry, failed open adds none. |
| U27 | Empty state recents rows show basename + directory and open on click; vanishing recent yields error state `The file doesn't exist.`; status bar page field is replaced by `No PDF open` in empty/error states. |
| U28 | `Ctrl+Q` and WM close exit 0 in ≤ 1 s, no prompt; source inspection shows no process spawn or native dialog on the open path. |
| U29 | Non-ASCII directory names display and open by click; Location accepts ASCII paths; no typed non-ASCII requirement. |
| U30 | No icon-only controls; all copy matches the exact copy index; text contrast meets §7; dark-theme hex values match §2 (screenshot pixel probe). |

## 10. Open questions for the owner

1. Recents limit of 6 and the 16 px page gap are my defaults; say now if you want a different cap/gap.
2. Fit-mode rule (scale from the widest/tallest page in the document, so mixed-size pages never jump while scrolling) — confirm you prefer stable zoom over per-page best fit.
3. Full screen keeps the toolbar/status bar in v0.1; hiding chrome on pointer-idle is deferred. Confirm.
