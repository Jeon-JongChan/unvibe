# unvibe page contract

Keep this structure and class names. Sizes and colors below are default design values.

Replace `path/File.ext` and `language-*` with the real project-relative path and code language. Split statements using that language's syntax rules.

## Skeleton

```html
<header>
  <div><h1>Title</h1><p>Timestamp. Numbers link the file tree and code steps.</p></div>
  <button id="toc-btn" type="button">Contents</button>
</header>
<dialog id="toc">
  <h2>Contents</h2>
  <!-- one <a href="#pN"> per section, or <a href="#nN"> per step for short traces; clicking a link closes #toc -->
  <form method="dialog"><button type="submit">Close</button></form>
</dialog>
<div class="layout">
  <aside class="map" id="map"><ul class="ftree"><!-- full file tree, once --></ul></aside>
  <main>
    <h2 id="p1">1. Section</h2>
    <article class="row" id="n1">
      <div class="meta">
        <span class="ord">1</span>
        <span class="call">caller path/File.ext · function</span>
        <span class="brief">short result</span>
      </div>
      <p class="summary">…</p>
      <div class="file">path/File.ext 61–83</div>
      <pre class="src"><code class="language-text"><span class="chunk" tabindex="0" data-src="…" data-tip="…">…</span></code></pre>
    </article>
  </main>
</div>
<div id="tip" hidden></div>
```

Write visible UI labels (title, buttons, dialog text) in the page language. Include `<!doctype html>`, `lang`, UTF-8 charset, and viewport metadata.

## File tree

The tree shows where files live, not a call graph. Render one `aside.map#map`, sticky, with its own scrollbar (default width `400px`, `max-height: calc(100vh - 24px)`, `overflow: auto`). Below `900px`, stack it above `main` with a short sticky height. In `all` scope, list every analyzed project file; leave unconnected files without a step number.

Each shown function is a leaf under its file, with one `<a href="#nN">` per excerpt.

## Article

Every `article` follows this exact order: `.meta` (`.ord`, `.call`, `.brief`), `p.summary`, and one `.file` + `pre.src` pair. Each step holds one contiguous source excerpt. Do not add a bullet list below the code.

- `.brief` and `p.summary`: follow [tone.md](tone.md).
- `.call`: caller as `path/File.ext · function`. For entry steps, name what launches the entry (script, route, command) or mark it unresolved.
- `.file`: `path/File.ext start–end` using an en dash. The range is inclusive, matches the excerpt, and uses a project-relative path that uniquely identifies the file.

## Chunks

Wrap each logical statement in `<span class="chunk" tabindex="0" data-src="…" data-tip="…">`—never merge multiple sequential statements or a whole function body into one `.chunk`. HTML-escape `&`, `<`, and `>` in source text so source code is never parsed as HTML, and HTML-escape `data-src` and `data-tip` attribute values (`&`, quotes, `<`, `>`).

- Keep multi-line calls, nested arguments (e.g., `outer(inner(...))`), and multiple short statements on the same line in one chunk.
- Never split inside strings, comments, or nested expressions; split only at statement boundaries of that language.
- Keep a short compound statement (branch or loop, about 10 lines or fewer, body included) in one chunk; split any longer body into its inner statements.
- Put a declaration or split block header through its opening delimiter in its own chunk, and attach each block's closing delimiter to its last inner chunk (or to the header chunk if the block has no inner statements)—never start the next chunk with a stray closing delimiter from the previous block, except on a line that closes one block and opens the next (e.g., `} else {`), which starts the new block's header chunk. Keep leading indentation, preceding blank lines, and a statement's leading comment with the following statement chunk (attach trailing blank lines or comments at the end of a block to its last chunk); never emit an empty or whitespace-only `.chunk`.
- Place `<a class="step-link" href="#nN">→ N</a>` beside a call that corresponds to another step. Do not insert extra whitespace outside `.step-link`; add spacing with CSS. Never mark a function's own declaration. Link repeated and recursive calls to the existing step, and link calls to split functions to their first excerpt. If a dynamic target cannot be resolved by receiver or type, do not render a resolved step link.

## Explanations and accessibility

Write `data-tip` prose following [tone.md](tone.md). Put origin metadata in `data-src`, not in code text: state whether the callee is project code or a library (with library name) in the page language, and omit `data-src` when a statement makes no call. Render `data-tip` and `data-src` with `textContent`, not `innerHTML` (style `#tip .tip-src` in `#a8a29e` by default).

Close `#toc` whenever a link inside it is clicked. Support opening explanations via hover, click/tap, and keyboard (`tabindex="0"`, `aria-describedby`, `Enter`/`Space` to toggle, `Escape` to close). Clicking or activating `.step-link` must navigate only without toggling the tip. Highlight only the active chunk while its tip is open, and clear the highlight when hover, focus, or pinned selection ends.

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

## Citation check

Clone each `code` element (via a DOM parser without executing scripts, or equivalent static HTML parsing), remove `.step-link` elements, and extract text. Rely on HTML parsing once for entity decoding—never double-decode. Normalize only line endings to LF before comparing against the cited source range, preserving all indentation and spaces.
