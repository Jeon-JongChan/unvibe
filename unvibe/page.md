# unvibe page contract

Keep this structure and class names. Sizes and colors below are default design values.

Use the available viewport width for `.layout`, `.summary-panel`, and the optional `.shallow-panel` (`width:100%; margin:0`), with `12px` horizontal padding and no centered maximum-width cap. Extra width expands the code and explanation columns instead of becoming outer margins.

Replace `path/File.ext` and `language-*` with the real project-relative path and code language. Split statements using that language's syntax rules.

## Skeleton

```html
<header>
  <div><h1>Title</h1><p>Timestamp. Numbers link the file tree and code steps.</p></div>
  <div class="header-actions">
    <button id="notes-btn" type="button" aria-pressed="false">Flow notes</button>
    <button id="toc-btn" type="button">Contents</button>
  </div>
</header>
<nav class="tabs" role="tablist">
  <!-- all scope: prepend #btn-shallow as the active tab; make #btn-flow inactive and #tab-flow hidden, as described below -->
  <button class="tab active" id="btn-flow" type="button" role="tab" aria-selected="true" aria-controls="tab-flow">Flow</button>
  <button class="tab" id="btn-summary" type="button" role="tab" aria-selected="false" aria-controls="tab-summary">Libraries &amp; Algorithms</button>
</nav>
<dialog id="toc">
  <h2>Contents</h2>
  <!-- one <a href="#pN"> per section, or <a href="#nN"> per step for short traces; clicking a link closes #toc and switches to #tab-flow -->
  <form method="dialog"><button type="submit">Close</button></form>
</dialog>
<!-- all scope: insert the initially visible #tab-shallow panel here -->
<div class="layout" id="tab-flow" role="tabpanel" aria-labelledby="btn-flow">
  <aside class="map" id="map"><ul class="ftree"><!-- full file tree, once; branch step anchors get class="branch" --></ul></aside>
  <main>
    <h2 id="p1">1. Section</h2>
    <article class="row" id="n1"> <!-- add class="branch" for branch steps -->
      <div class="meta">
        <span class="ord">1</span>
        <span class="brief">short result</span>
        <span class="call">caller path/File.ext · function</span>
      </div>
      <p class="summary">…</p>
      <div class="file">path/File.ext 61–83</div>
      <div class="code-frame"><div class="code-diagram"><pre class="src"><span class="lnums" aria-hidden="true">61&#10;…&#10;83</span><code class="language-text"><span class="chunk" tabindex="0" data-src="…" data-tip="…">…</span></code></pre></div></div>
    </article>
  </main>
</div>
<section class="summary-panel" id="tab-summary" role="tabpanel" aria-labelledby="btn-summary" hidden>
  <div class="summary-grid">
    <section class="summary-card">
      <h2>Libraries</h2>
      <ul class="summary-list">
        <li class="summary-item">
          <div class="summary-head"><strong>library-name</strong><span class="step-refs"><a class="step-ref" href="#n1">1</a></span></div>
          <p>Short role summary.</p>
        </li>
      </ul>
    </section>
    <section class="summary-card">
      <h2>Algorithms</h2>
      <ul class="summary-list">
        <li class="summary-item">
          <div class="summary-head"><strong>Algorithm name</strong><span class="step-refs"><a class="step-ref branch" href="#n2">2</a></span></div>
          <p>Plain explanation of what the algorithm is and how it works.</p>
          <p class="summary-why">Why this algorithm is used in the traced code.</p>
        </li>
      </ul>
    </section>
  </div>
</section>
<div id="tip" hidden></div>
```

Write visible UI labels (title, buttons, dialog text) in the page language. Include `<!doctype html>`, `lang`, UTF-8 charset, and viewport metadata.

## File tree

The tree shows where files live, not a call graph. Render one `aside.map#map`, sticky, with its own scrollbar (default width `400px`, `max-height: calc(100vh - 24px)`, `overflow: auto`). Below `900px`, stack it above `main` with a short sticky height. In `all` scope, list every analyzed project file; leave unconnected files without a step number. Collapse single-child directory chains that contain no sibling files or subdirectories onto one line joined with `/` (e.g., `src/main/java/com/example/` instead of nested one-child levels) to avoid wasted indentation.

Each shown function is a leaf under its file, with one `<a href="#nN">` per excerpt.

## Article

Every `article` follows this exact order: `.meta` (`.ord`, `.brief`, `.call`), `p.summary`, and one `.file` + `pre.src` pair. Inside `.meta`, place `.brief` (the bold title) immediately after `.ord` on the left, and place `.call` (the muted caller line) below it on its own row—never push `.brief` to the right of `.call`. Each step holds one contiguous source excerpt. Do not add a bullet list below the code.

- `.brief` and `p.summary`: follow [tone.md](tone.md).
- `.call`: caller as `path/File.ext · function`. For entry steps, name what launches the entry (script, route, command) or mark it unresolved.
- `.file`: `path/File.ext start–end` using an en dash. The range is inclusive, matches the excerpt, and uses a project-relative path that uniquely identifies the file.
- `pre.src .lnums`: render small muted source line numbers (`start` through `end`, one per line, `aria-hidden="true"`, `user-select: none`) in a left gutter inside `pre.src` right before `code`, using the same fixed line-height as `code` so rows stay aligned without altering `code`'s text content for citation checks.
- Wrap the `pre.src` of each pair in `.code-frame > .code-diagram` as in the skeleton; this wrapper hosts optional flow notes without changing article order or code text.

## Chunks

Wrap each logical statement in `<span class="chunk" tabindex="0" data-src="…" data-tip="…">`—never merge multiple sequential statements or a whole function body into one `.chunk`. HTML-escape `&`, `<`, and `>` in source text so source code is never parsed as HTML, and HTML-escape `data-src` and `data-tip` attribute values (`&`, quotes, `<`, `>`).

- Keep multi-line calls, nested arguments (e.g., `outer(inner(...))`), and multiple short statements on the same line in one chunk.
- Never split inside strings, comments, or nested expressions; split only at statement boundaries of that language.
- Source comments are context, not execution-flow statements. Never give a comment-only region its own explanation; attach leading comments to the following statement and leave standalone comments as plain source. Keep comment markers inside strings as code.
- Keep a short compound statement (branch or loop, about 10 lines or fewer, body included) in one chunk; split any longer body into its inner statements.
- Put a declaration or split block header through its opening delimiter in its own chunk, and attach each block's closing delimiter to its last inner chunk (or to the header chunk if the block has no inner statements)—never start the next chunk with a stray closing delimiter from the previous block, except on a line that closes one block and opens the next (e.g., `} else {`), which starts the new block's header chunk. Keep leading indentation, preceding blank lines, and a statement's leading comment with the following statement chunk (attach trailing blank lines or comments at the end of a block to its last chunk); never emit an empty or whitespace-only `.chunk`.
- Place `<a class="step-link" href="#nN">→ N</a>` beside a call that corresponds to another step. Do not insert extra whitespace outside `.step-link`; add spacing with CSS. Never mark a function's own declaration. Link repeated and recursive calls to the existing step, and link calls to split functions to their first excerpt. If a dynamic target cannot be resolved by receiver or type, do not render a resolved step link.

## Explanations and accessibility

Write `data-tip` prose following [tone.md](tone.md). Put origin metadata in `data-src`, not in code text: state whether the callee is project code or a library (with library name) in the page language, and omit `data-src` when a statement makes no call. Render `data-tip` and `data-src` with `textContent`, not `innerHTML` (style `#tip .tip-src` in `#a8a29e` by default).

After syntax highlighting, exclude `.tok-c` and `.step-link` text when determining whether a chunk contains code. If it contains only comments or whitespace, replace `.chunk` with `.source-comment` and remove `tabindex`, `data-tip`, and `data-src`, preserving all source text and comment colors. Such regions get no tooltip, flow-note card, arrow, or keyboard stop. In mixed comment/code chunks, keep the code explanation but suppress tooltip activation on `.tok-c` and ignore comments when finding the arrow's source endpoint. Use the same significant-source-node selection for both eligibility and anchoring. Recognize Lua/Luau `--` line comments and long-bracket comments (`--[[...]]`, `--[=[...]=]`, with matching equals counts), while preserving quoted and long-bracket strings as code.

Support opening explanations via hover, click/tap, and keyboard (`tabindex="0"`, `aria-describedby`, `Enter`/`Space` to toggle, `Escape` to close). Clicking or activating `.step-link` must navigate only without toggling the tip. Highlight only the active chunk while its tip is open, and clear the highlight when hover, focus, or pinned selection ends. Optionally (built into `render.py`), render a lightweight hover preview (`#peek`, rendered via `textContent`) showing calling `.chunk` snippets with their file path when hovering `.call` and the target step's title, file path, and first 8 code lines when hovering `.step-link`, `.ftree a`, `.step-ref`, or a linked project-function identifier (`.tok-id.fn-link`), let clicking `.call` scroll directly to its calling `.chunk` (or open `#call-menu` to pick when multiple callers exist), and let clicking a `.tok-id.fn-link` open an interactive definition popover (`#def-pop`, rendered via `textContent`) with a jump button to `#nN` (or `Ctrl`/`Cmd`-click to jump directly) without toggling the chunk tip or interfering with double-click identifier highlighting.

## Flow notes option

Place `#notes-btn` beside Contents in `.header-actions`; localize its label with `labels.flowNotes` (default `Flow notes`). It starts off with `aria-pressed="false"`; mouse and keyboard activation toggle it and update `aria-pressed` (default active background `#fde047`). Keep option state, note mounting/removal, and geometry updates under one owner.

When enabled, show every code chunk's explanation in the selected flow article and its immediate preceding and following articles in document order, without hovering. Select the article using the active-tree reading line, or pointer/keyboard focus within an article. Keep this preview window under one owner, reusing mounted notes when an article remains in the window; mount only newly entering articles and remove only those leaving it. At the start or end, show whichever neighbors exist. Wrap each `pre.src` in `.code-frame > .code-diagram`. Add `.with-notes` to each mounted diagram and append an `aside.flow-notes` containing one `.flow-note` per chunk and an `svg.note-wires[aria-hidden="true"]`, outside `code`. Give notes unique IDs and associate chunks via `aria-describedby`; use `textContent` for explanation (`.note-text`) and optional origin (`.note-src`). Suppress the floating chunk tooltip and pinning in mounted diagrams; retain normal tooltips elsewhere and after disabling the option. Clean up associations, notes, `.has-cards`, and `--flow-code-width` for articles leaving the window, when the option is disabled, or when the summary tab opens; rebuild on returning to Flow.

Prefer `.flow-note.inline-note`: one gray (`#a8a29e`) line immediately after the code, with transparent background and no border. Prepend a decorative `<span class="note-arrow" aria-hidden="true">←</span>` in red (`#f87171`), bold, with an `8px` right margin to separate the explanation from code visually. Include its width when deciding whether the explanation fits. Hide `.note-arrow` in side cards; inline notes need no SVG connector. Normalize explanation whitespace for this display without truncating its text. Use `12.5px/20px` monospace. Align with the chunk's last nonblank code line; find free space after all rendered source on that line, including existing comments, call badges, and neighboring chunks, leaving `12px` separation. Reserve separate horizontal slots for multiple explanations on one line. Keep origin metadata visually hidden but available to assistive technology and provide full explanation and origin in the note's native `title`. Position these notes outside `code` over the code background; scroll them with code and clip them to its viewport so they cannot cover other panels. Never insert generated explanation text into source or alter citation text.

If every explanation fits in the entire diagram width, use `grid-template-columns:minmax(280px,1fr) 0; gap:0` and render no side cards or arrows. Otherwise add `.has-cards` and use `grid-template-columns:var(--flow-code-width) minmax(300px,1fr); gap:48px`. Cap the code column at the smaller of `900px`, `60%` of the diagram, and the width remaining after reserving `300px` for cards and `48px` for the gutter, with a `280px` minimum. Measure source text and explanation widths; size the code column tightly enough to hold source and any complete one-line explanations that fit within that cap. Give the remainder to cards without a maximum width cap. Re-evaluate each explanation in the resulting code width: keep those that fit inline and use a side card and arrow only for those that do not. The full explanation must fit; use a card rather than ellipsis when it cannot. Cards show the original explanation and origin, wrap long text, and preserve explicit newlines.

Keep a `660px` diagram minimum width, `align-items:center`, and `.code-frame { overflow:auto; }` for narrow screens. Keep code independently horizontally scrollable and preserve its line-number alignment. Set the notes column height to the larger of the code height and the total side-card heights plus `10px` gaps, centering the code vertically within it. Position each side card's center as close as possible to its source anchor, reserving room for subsequent cards to prevent overlap or clipping. Draw SVG connectors only for side cards, from their centers through separate gutter lanes to `8px` beyond the chunk's last nonblank source character on the final nonblank code line. Skip comments and `.step-link` text when finding the source anchor. Point arrowheads toward code without covering text. If the source end is horizontally offscreen or within `12px` of the code viewport's right edge, connect `4px` inside that right edge instead. Recompute note mode and geometry after article changes, resizing, and font loading; update scrolling positions without changing source text. Mark connectors decorative and keep existing call navigation, definition popovers, and identifier highlighting operational.

Below `900px`, set `main { width:100%; }` so the diagram scrolls within its frame rather than widening the page. Keep a visible keyboard-focused article selected during layout-triggered scrolling; otherwise use the active-tree reading line. Give connectors separate lanes within the gutter to keep displaced cards traceable.

Limit side cards to `max-width:80ch` and use `text-wrap:pretty` so long prose wraps into readable lines instead of stretching across the page. Preserve the full explanation and measure its wrapped height before stacking cards. Apply each article's inline/card layout independently, and update all mounted articles after geometry changes. Follow [tone.md](tone.md) when creating explanations: summarize a long call or settings literal by role rather than repeating its full source expression.

## Highlight and syntax color

Default colors on `.chunk` text: comment `#6a9955`, string `#ce9178`, keyword `#569cd6`, number `#b5cea8`, annotation `#dcdcaa`, default `#d4d4d4`. Active background: `rgba(250,204,21,.20)` with an inset box-shadow. `#tip`: `position: fixed`, `max-width: 520px`, `pointer-events: none`, clamped inside the viewport near the pointer or active chunk.

Use keyword, comment, and string rules for the `code` element's language; keep separate tables on mixed-language pages.

Syntax highlighting replaces only direct text nodes of each `.chunk`. Never overwrite `code.textContent`, a whole chunk, or child elements such as `.step-link`. During client-side syntax highlighting, wrap non-keyword identifiers in `<span class="tok-id" data-id="…">`. Double-clicking a `.tok-id` toggles a distinct highlight (e.g., `rgba(56,189,248,.32)`) on every matching identifier within the same `article`; double-clicking the same identifier again, clicking outside `.tok-id`, or pressing `Escape` clears it.

Update the active tree item on initial load, `scroll`, and `resize`. Default reading line: `150px` below the viewport top. Pick the last `article` whose top has passed that line, or the first `article` if none has.

Apply `.here` only to the active tree link and its parent `li`. Scroll the tree container only when needed without moving the main document. Compute relative offset for nested lists:

```js
// Center the active item inside the tree container even in nested lists.
const top = a.getBoundingClientRect().top - map.getBoundingClientRect().top
  + map.scrollTop - map.clientHeight / 2;
map.scrollTo({ top: Math.max(0, top) });
```

Default active colors: `.ftree a.here` `#1d4ed8`, `.ftree li.here` background `#e8eef8`.

Use a sans-serif font covering the page language for prose and monospace for code. Keep header and code blocks dark (default code background `#1e1e1e`).

## Branch steps and summary tab

Mark steps belonging to an alternate, error, or fallback path off the main/happy path with `.branch`: add `branch` to `article.row`, its `.ftree a` anchor, `.step-ref` badges, and any `.step-link` pointing to that step (or calling a shared step from an alternate/error branch). Default branch colors: `.row.branch .ord` `#b45309`, `.ftree a.branch` and `.step-ref.branch` background `#b45309` with `#fafaf9` text (still `#1d4ed8` on hover or `.here`), and `pre.src a.step-link.branch` background `#fb923c` with `#1c1917` text.

Render `<nav class="tabs" role="tablist">` directly under `header` with two tabs for named-function and `start` scopes: Flow (`#btn-flow` → `#tab-flow`) and Libraries & Algorithms (`#btn-summary` → `#tab-summary`, initially `hidden`). For `all`, prepend the Shallow flow tab described below and label `#btn-flow` Detailed flow. Ensure `.layout[hidden], .summary-panel[hidden], .shallow-panel[hidden] { display:none; }` so explicit display styles do not override `hidden`. Switching tabs updates `.active`, `aria-selected`, and `hidden`, closes transient popups, saves/restores each panel's document scroll position, and re-runs active-step scroll sync when returning to `#tab-flow`. Do not pick an active detailed step while `#tab-flow` is hidden. Clicking any `#toc a` closes `#toc` and switches back to `#tab-flow`; clicking any `.step-ref` also switches back to `#tab-flow` before jumping to the target anchor. For each algorithm entry, render what it is (`p`) and why it is used in the traced code (`p.summary-why`, when provided). When either summary list is empty, render `<p class="summary-empty">` in the page language.

## Shallow flow tab

Only for `scope: "all"` (also inferred by `render.py` from `--entry all` when scope is absent), add the first tab `<button class="tab active" id="btn-shallow" type="button" role="tab" aria-selected="true" aria-controls="tab-shallow">Shallow flow</button>`. Start with `#btn-flow` inactive, `aria-selected="false"`, and `<div class="layout" id="tab-flow" role="tabpanel" aria-labelledby="btn-flow" hidden>`. Insert `<section class="shallow-panel" id="tab-shallow" role="tabpanel" aria-labelledby="btn-shallow">` before `#tab-flow`; it starts visible. Localize `labels.tabShallow`, `labels.tabFlow`, `labels.shallowHint`, and `labels.unconnected` in the page language.

Build this view from the detailed trace's actual `chunks[].links`, not a second analysis or guessed relationships. Group split excerpts by project-relative file and exact function label; the first step is the canonical target, and calls from all excerpts contribute to that function's direct calls. Use `entrySteps` as starts. When omitted for older specs, use functions without incoming calls; include any uncovered components, including cycles, as additional flow starts in trace order. Component traversal is only for coverage: render starts and their direct callees, never grandchildren. Collapse repeated calls to the same target; mark a shared direct edge as a branch only when all its occurrences are branches. Keep unresolved dynamic targets unresolved, without invented links. List `unconnected` files separately without fabricating flow steps.

For each start, render `section.shallow-group[data-root="N"]` with a `.shallow-node[data-step="N"]` and one `ol.shallow-calls` containing its direct callees. Use `.shallow-group.leaf` without a child list when there are no direct calls. Each node contains a heading linking through `a.shallow-jump[href="#nN"]`, a numbered `.step-ref` badge, the existing `brief`, escaped file/function metadata in `p.shallow-path > code` (without a `language-*` class), and the existing `summary`. Apply `.branch` to the node when appropriate. Add a decorative `→` beside each direct callee. Do not duplicate source code, `.chunk` elements, detailed IDs, or explanations. Use a two-column start/callees layout on desktop and stack it below `700px`; allow tabs to wrap on narrow screens.

Activating `.shallow-jump` switches to the existing detailed panel, scrolls to its canonical step, focuses its first code chunk, and applies the existing jump highlight. Retain the normal three-step notes preview in the detailed panel; clear it on returning to shallow or summary. The shallow hint must state the depth limit and invite opening a step for details; do not imply actual runtime execution order. Keep this view self-contained without external diagram libraries, assets, or a required local server.

## Citation check

Clone each `code` element (via a DOM parser without executing scripts, or equivalent static HTML parsing), remove `.step-link` elements, and extract text. Rely on HTML parsing once for entity decoding—never double-decode. Normalize only line endings to LF before comparing against the cited source range, preserving all indentation and spaces.
