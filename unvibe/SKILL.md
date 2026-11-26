---
name: unvibe
description: >
  Generate one self-contained HTML walkthrough that follows a program's real
  call order: file tree with step numbers, popup table of contents, a summary
  above each code excerpt, and a hover tooltip per statement. Use when the
  user invokes unvibe (e.g. `unvibe`, `unvibe start`, `unvibe all`) or asks
  for a call-order HTML walkthrough.
license: MIT
---

# unvibe

Deliverable: one HTML page a developer reads from the entry point along the happy path. No markdown twin unless asked. No commit unless asked.

Use only the language, framework, and names found in the project being read.

## 1. Scope

Pick exactly one:

- **Named function**: start from the named function.
- **`start`**: find the entry function. Search in this order, stop at the first hit: the start declared by the build or package; else the function the runtime calls that no project code calls. If several qualify, take the one the project's run command launches. Never use a test. State the chosen function in one line before tracing.
- **`all`**: cover the entire project, including entry points, branch callees, and unconnected files.
- **Nothing specified**: ask once before tracing, even if the project has one start. Offer the start you found and "whole code", labeled in the user's language. If several starts run and none is the default, offer each. Do not write the page before the answer.

## 2. Trace

Build the step list before writing any HTML.

- Trace project-to-project calls depth-first. Work that runs before the main operation (loading config, rejecting bad input) comes before it.
- List each function at its first call site; do not create a duplicate step when it is called again.
- For **Named function** or **`start`**, follow the happy path as the spine; describe branches as a short note on the step that chooses them.
- For **`all`**, trace every project-to-project call relationship (including branch and alternate paths) after the main spine; list unconnected project files in the tree without inventing steps for them.
- For async callbacks, event handlers, or dynamic dispatch where static order is ambiguous, follow the registration or primary concrete target and note it briefly.
- Never open libraries, generated code, or tests.

Each step records: number, file, function, caller, and which later steps its calls become. One excerpt, one number: if a long function is split across multiple excerpts, each excerpt gets its own step number. The number belongs to the shown function, not its caller. If a step changes while writing, update the list first, then every tree anchor and arrow that cites it.

## 3. Write

Read [page.md](page.md) and [tone.md](tone.md) in this skill's directory first and follow them. Do not invent another layout.

- Location: the project's docs directory, else `.docs/`. Name: `YYYY-MM-DD-HHMM-<entry>-flow.html` using current local time (use `all` as `<entry>` for `all` scope, and sanitize `<entry>` to filename-safe characters `[A-Za-z0-9_-]`, replacing separators like `::`, `.`, or `/` with `-`). Single file, no CDN, no external assets.
- Prose: the user's language; clipped and formal, no chat.
- Copy excerpts verbatim from source. Re-verify the bytes against the cited range after any later edit.

## 4. Review prose

Check titles, summaries, and tooltips against [tone.md](tone.md) in this skill's directory, rewrite any failures in one pass, and report the generated file path.
