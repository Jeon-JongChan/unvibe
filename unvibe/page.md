# unvibe page contract

Copy this structure. The class names are the contract; do not rename them.

`File.ext` and `language-*` are placeholders: use the real extension and the excerpt's language. Split statements by that language's rules, never by rules copied from another language.

## Skeleton

```html
<header>
  <div><h1>Title</h1><p>Date. The number points at the tree and the code.</p></div>
  <button id="toc-btn" type="button">Contents</button>
</header>
<dialog id="toc">
  <h2>Contents</h2>
  <!-- one <a href="#pN"> per section -->
  <form method="dialog"><button type="submit">Close</button></form>
</dialog>
<div class="layout">
  <aside class="map" id="map"><ul class="ftree"><!-- full tree, once --></ul></aside>
  <main>
    <h2 id="p1">1. Section</h2>
    <article class="row" id="n1">
      <div class="meta">
        <a class="ord" href="#map">1</a>
        <span class="call">caller path/File.ext · function</span>
        <span class="brief">short result</span>
      </div>
      <p class="summary">…</p>
      <div class="file">File.ext 61–83</div>
      <pre class="src"><code class="language-text"><span class="chunk" data-src="…" data-tip="…">…</span></code></pre>
    </article>
  </main>
</div>
<div id="tip" hidden></div>
```

Translate the button label, dialog title, and close label into the page language.

## Tree

The tree shows where files live, not a call graph. One tree per page: `aside.map#map`, sticky, with its own scrollbar (width 400px, `max-height: calc(100vh - 24px)`, `overflow: auto`). Below 900px it stacks above the article and keeps a short sticky height. `all` scope uses the same tree and lists every project file in the order list; an unconnected file is a leaf with no number.

Each function on the page is a leaf under its file, with one `<a href="#nN">` per excerpt (three excerpts, three anchors).

## Article

Order in every article: `.meta` (`.ord`, `.call`, `.brief`), then `p.summary`, then one or more `.file` + `pre.src` pairs. One summary covers every code block in the step. No bullet list under the code.

- `.brief` and `p.summary`: wording rules are in [tone.md](tone.md).
- `.call`: the caller, as `path/File.ext · function`. Step 1's caller is whatever launches the entry (a script, route, or command).
- `.file`: `Name.ext start–end` with an en dash. The range is inclusive, and the excerpt text equals that source slice.

## Chunks

Wrap each logical statement in `<span class="chunk" data-src="…" data-tip="…">`. HTML-escape source text (`&`, `<`, `>`) inside chunks so only `.chunk` spans and `.step-link` anchors are real HTML, and escape `data-src`/`data-tip` for HTML attributes.

- A multi-line call is one chunk; nested arguments are not separate chunks. `outer(inner(...))` is one chunk.
- A statement ends only at bracket depth 0, at the language's terminator or the end of a simple block. Characters inside strings, comments, and text literals never terminate.
- A short branch or loop (about 14 lines or fewer, body included) is one chunk. Split a longer body into its inner statements.
- The declaration through its opening delimiter is its own chunk. Append the matching closer to the last inner chunk; never leave it alone.
- Leading whitespace, and a comment explaining the next statement, stay with that statement.
- When a call is another numbered step, place an arrow link `<a class="step-link" href="#nN">→ N</a>` inside the chunk beside it. Never mark the function's own signature. If one name maps to several steps, the receiver or type picks the number. Syntax coloring walks only direct text nodes of `.chunk` so child links stay intact.

## Tooltips

`data-tip`: what the statement receives, produces, and why, in about two sentences. Prefer the comment directly above the statement, up to two or three sentences; do not cut at the first sentence end. A banner comment is a label, not an explanation; replace it with a real sentence.

The tip describes the outermost depth-0 call: `outer(inner(...))` is about `outer`; for chained calls like `a().b().c()`, describe the final step of the chain. A constructor or allocation used only to name a type is not that call, and neither is an error handler.

Never emit "this statement runs" on the main path. An early return states what it returns and why, not a generic "returns when the condition matches".

Origin line: put it in `data-src`, not in the code text, so syntax coloring cannot erase it. It says whether the callee is project code or a library and names the library, in the page language (e.g. `Project code` or `Library · {name}`). Render it as `#tip .tip-src` in `#a8a29e`, lighter than the explanation.

## Highlight and syntax color

Colors, on `.chunk` text only: comment `#6a9955`, string `#ce9178`, keyword `#569cd6`, number `#b5cea8`, annotation `#dcdcaa`, default `#d4d4d4`. Hover background is `rgba(250,204,21,.20)` plus an inset box-shadow. The floating tip is `#tip`: `position: fixed`, `max-width: 520px`, `pointer-events: none` (clamp coordinates inside the viewport on hover).

Keywords, comments, and string delimiters come from the language on that `code` element. A mixed-language page keeps one list per language.

`paint` runs only on direct text nodes of each `.chunk` and replaces only those text nodes. Never paint `code.textContent`, a whole chunk, or child elements like `.step-link`; that destroys chunk spans and step arrows.

Highlight the tree from a `window` `scroll` listener (`scroll` does not bubble). Do not use `IntersectionObserver`: it reports only entries that start or stop intersecting, so the next step lights up early and scrolling back does not restore the current one.

The reading line is 150px below the viewport top. The current article is the last one whose top has passed that line; if none has, the first article. `mark` adds `.here` to the anchor and its parent `li`, then scrolls the aside with `getBoundingClientRect` (`offsetTop` is wrong inside nested lists):

```js
const top = a.getBoundingClientRect().top - map.getBoundingClientRect().top
  + map.scrollTop - map.clientHeight / 2;
map.scrollTo({ top: Math.max(0, top) });
```

`.ftree a.here` is `#1d4ed8`. `.ftree li.here` is `#e8eef8`.

Prose uses a sans-serif covering the page language; code uses a monospace. The header is dark. Code blocks are dark (`#1e1e1e`).
