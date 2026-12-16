---
name: unvibe
description: >
  Generate one self-contained HTML walkthrough that follows a program's static
  call order with statement-level explanations. Use when the user invokes unvibe
  (`unvibe`, `unvibe start`, `unvibe all`, `unvibe <function>`) or asks for a
  call-order code walkthrough.
license: MIT
---

# unvibe

Deliverable: one self-contained HTML page a developer reads along the source's static call relationships. Static traversal order does not guarantee actual runtime execution order. No markdown twin unless asked. No commit unless asked.

Use only the language, framework, and identifiers found in the project being read.

## 1. Scope

Pick one scope:

- **Named function**: start from the named function. If multiple functions match, list candidates by file or type and ask the user to pick.
- **`start`**: find the entry point referenced by the build or package run command; if none, find the project entry point invoked directly by the runtime. Never use a test. If no entry point exists (e.g., a library), ask the user for a function name; if there is no default and multiple candidates qualify, ask the user to pick. State the chosen entry point in one line before tracing.
- **`all`**: include every entry point, branch callee, and unconnected project file.
- **Nothing specified**: ask once in the user's language whether to trace the found entry point (`start`) or the whole codebase (`all`). If there is no default entry point, list the entry candidates alongside. Do not write the page before the answer.

## 2. Trace

Build the step list before writing any HTML.

- Trace reachable project-to-project calls depth-first through project code.
- Expand each function only on its first visit; link repeated calls and recursion back to the existing step.
- For **Named function** or **`start`**, follow the happy path as the spine; describe other branches as a short note on the step that chooses them.
- For **`all`**, trace alternate branches and error paths after the main spine. Visit remaining entry points in project run-config order, then by file path and declaration order. Do not invent steps for unconnected project files.
- Distinguish registration from execution for async callbacks and events. When a dynamic call target cannot be resolved statically, mark it as unresolved instead of guessing a representative implementation. In `all` scope, list statically visible candidates and label them as candidates.
- Exclude library internals, generated code, and tests.
- Treat source comments as context: do not assign flow explanations or steps to comment-only regions. Preserve their text; attach leading comments to the following code statement, and anchor explanations to actual code rather than comments.
- For `all`, record the first step ID of each actual entry point in `entrySteps`. The shallow view shows these starts and their directly called functions only; do not invent links for unresolved calls. The detailed trace remains complete.

Each step records: number, file, function, caller, target step numbers, and whether it is a branch step. Set `branch: true` only on steps belonging to an alternate, error, or fallback path off the main/happy path (not main-path steps that happen to sit inside a guard `if`); use the same rule on `links[].branch` when a shared step is called from an alternate/error branch. One excerpt gets one number. If a long function is split across multiple excerpts, each excerpt gets its own number and callers link to the first excerpt. The number belongs to the shown code, not its caller. Group consecutive steps into logical phase sections (`h2#pN`, e.g., setup, main flow, cleanup); for short single-phase traces, omit section headings and list steps directly in `#toc`. If a step changes while writing, update the list and every tree anchor and link that references it.

While tracing, also collect two concise summary lists for the second tab:
- **Libraries**: third-party and notable standard-library modules/packages actually used in the traced code, with each library's role and the step numbers where it is used (leave `[]` if none).
- **Algorithms**: only non-trivial algorithms or data structures clearly implemented in the traced code (do not invent entries for plain CRUD or ordinary loops), with a plain explanation of what it is and how it works (`summary`), why it is used in this code (`why`), and the step numbers where it appears; leave `[]` if none.

## 3. Write

- **Fast path (preferred)**: if Python 3.9+ is available (`python3` on macOS/Linux; `py -3` or `python` on Windows), read [tone.md](tone.md) and the `## Chunks` section of [page.md](page.md) in this skill's directory, write a temporary JSON spec, run `python3 <skill-dir>/scripts/render.py <spec.json> --root <project-root> --out-dir .docs --entry <entry>` (use `--entry all` for `all` scope), and delete the temporary JSON. `render.py` handles source slicing, HTML escaping, CSS/JS, output naming, and static verification automatically.
  ```json
  {
    "lang": "en", "title": "...", "subtitle": "...",
    "scope": "all", "entrySteps": [1],
    "labels": {"toc": "...", "close": "...", "tabFlow": "...", "tabShallow": "...", "shallowHint": "...", "tabSummary": "...", "libraries": "...", "algorithms": "...", "empty": "...", "flowNotes": "..."},
    "sections": [{"id": "p1", "title": "..."}],
    "unconnected": ["path/File.ext"],
    "libraries": [{"name": "...", "role": "...", "steps": [1]}],
    "algorithms": [{"name": "...", "summary": "...", "why": "...", "steps": [2]}],
    "steps": [{"id": 1, "section": "p1", "branch": false, "file": "path/File.ext", "function": "fn", "start": 10, "end": 25, "language": "py", "caller": "path/Caller.ext · main", "brief": "...", "summary": "...", "chunks": [{"start": 10, "end": 12, "tip": "...", "src": "...", "links": [{"after": "fn()", "target": 2, "branch": false}]}]}]
  }
  ```
  Localize all `labels` in the page language; omit optional keys (`section`, `branch`, `unconnected`, `steps` on summary items, `src`, `links`) when unused. Chunk `start`/`end` are 1-based file line numbers, `caller` is `"path/File.ext · function"` (or entry launcher/unresolved), `src` names project code or library, and `links[].after` is the substring immediately after which `→ N` is inserted.
  Set `scope: "all"` and `entrySteps` for whole-project traces; omit them for named-function or `start` traces. In `all`, localize `tabShallow` as Shallow flow and `tabFlow` as Detailed flow. The CLI also recognizes the existing `--entry all` convention when `scope` is omitted.
- **Fallback (no Python 3.9+, or non-UTF-8 source rejected by `render.py`)**: read [page.md](page.md) and [tone.md](tone.md) in this skill's directory and write the single HTML file directly (default `.docs/YYYY-MM-DD-HHMM-<entry>-flow.html` using current local time, `all` for `all` scope, sanitized `<entry>` in `[A-Za-z0-9_-]`, fallback `entry`, and `-2`/`-3` suffixes on collision).
- Single file, no CDN, no external assets. Write prose in the user's language using concise, formal style.
- For `all`, open on the Shallow flow tab using the same code/tree/notes layout as Detailed flow, filtered to entry points and their direct callees (`data-deep="1"` on deeper steps). Follow [page.md](page.md#shallow-flow-tab) without duplicating source excerpts or IDs.
- Include the top-level Flow notes toggle: when enabled, show the selected step and its immediate preceding/following steps, preferring gray single-line explanations with a red arrow pointing toward code. Use non-overlapping side cards and connectors only where there is insufficient space for the full explanation; wrap long cards to readable line lengths. Follow [page.md](page.md#flow-notes-option) for both rendering paths.

## 4. Final check

Review titles, summaries, tooltips, and summary tab entries against [tone.md](tone.md) in this skill's directory. Check for identical `data-tip` texts reused across distinct statements (ignoring identical source statements with the same role) and rewrite each duplicate to fit its statement. If the fallback path was used (or the HTML was edited after `render.py`), also verify verbatim citations using [page.md](page.md#citation-check), internal link targets, and duplicate IDs statically. Report the generated file path and any unresolved dynamic calls. Running a browser or local HTTP server is not required.
