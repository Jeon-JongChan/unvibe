---
name: unvibe-reflow
description: >
  Reorder function declarations to match an unvibe call-order trace without
  changing behavior, then update citations in a specified unvibe HTML page.
  Use when the user invokes unvibe-reflow or asks to reorder functions to
  match a traced call order.
license: MIT
---

# unvibe-reflow

Reorder function declarations so a reader scrolling down from the entry meets each callee after its caller. Behavior must not change. No commit unless asked.

Use only the identifiers, types, and call relationships in the target files.

## Input

Requires an existing unvibe HTML page or an already-traced call list. Move only files listed in that trace. Without a trace, run `unvibe` if installed and stop before moving code; otherwise ask the user for a trace. Before editing, check `git status` when available and preserve pre-move source text.

Update an HTML page only when one is explicitly provided. Skip page updates if given only a call list. If multiple HTML pages exist and the target is ambiguous, ask the user; never create a new page.

## Order

Follow the call order in the source over page step numbers. Never infer order from unresolved dynamic calls.

Within a file:

1. Start with the trace's entry function if it lives in this file.
2. Place callees in invocation order, with each callee's own callees depth-first.
3. Do not move shared or recursive functions again once placed; place any remaining traced functions in trace-list order.

Leave untouched: files already in order, tests, generated code, and untraced functions. Preserve original scopes and never split nested types. Keep fixed runtime lifecycle ordering (e.g., setup, per-item, teardown).

Declaration-order safety: skip any move where declaration order affects compilation or runtime behavior, and report why. Examples include C/C++ without forward declarations, Lua `local function`, non-hoisted function expressions (`const fn = () => ...`), top-level initialization references, and order-sensitive decorators or registrations. Also skip any move whose safety cannot be confirmed.

## Move and check

Work one file at a time:

- Run the smallest existing check for the language (compile, typecheck, or relevant unit tests) once before editing to establish a baseline. Do not run the application.
- Re-read the target file right before cutting. Slice exact inclusive ranges including comments, attributes, and decorators. Never retype function bodies.
- Preserve internal whitespace and line breaks. Clean only blank lines between slices, and leave closing delimiters of enclosing types in place.
- Re-run the check right after moving that file—before touching any HTML page. If a previously passing check fails, or a pre-existing failure gains any new error, diagnose the cause, restore only that file from its preserved pre-move text, and re-check. Never overwrite pre-existing user changes.

## Update specified page

Only for files whose moves remain applied after checking:

- Locate every excerpt from modified files in the updated source (including unmoved functions whose line numbers shifted) and rewrite `.file` line ranges (`path/File.ext start–end`) and `.lnums` line numbers if present. Verify exact matches using the citation check in `unvibe/page.md` (remove `.step-link`, decode entities once, normalize line endings to LF, preserve indentation/spaces).
- Keep step arrows and origin labels unchanged when the excerpt body is unchanged; a line-number change alone is no reason to retarget them.
- If an excerpt is no longer contiguous, rebuild it from contiguous source without duplicating functions that already have their own step. When excerpt content changes, update its summary, tooltips, and arrows; if step numbers change, update the tree, summary tab refs (`.step-ref`), and internal links.
- Statically check citation matches, internal link targets, and duplicate IDs.

## Report

Report pre-existing failures or missing check commands separately, and never claim behavior preservation was verified when no check ran. Summarize modified files/pages, skipped moves with reasons, and check results.
