---
name: unvibe-reflow
description: >
  Reorder functions so a file reads in the call order an unvibe page traced,
  without changing behavior, then fix that page's line citations. Use when
  the user invokes unvibe-reflow or asks to move functions to match a traced
  call order.
license: MIT
---

# unvibe-reflow

Reorder functions so a reader scrolling down from the entry meets each callee where its caller invokes it. Behavior must not change. No commit unless asked.

Use only the names, types, and call patterns from the files being read.

## Prerequisite

Requires an existing unvibe page or an already-traced call order. Move only the files that trace lists. With no traced order, run `unvibe` first and stop before moving code. Before editing, check `git status` if available so unrelated uncommitted changes are not mixed in.

## Order

Follow the actual call order inside each caller, not the page's step numbers; a reading outline may group a helper earlier than its invocation. On conflict, the source wins. Example: a function calls helper A, then calls helper B in its return. B goes after A, even if the page numbered B first.

Within a file:

1. The function the entry calls first.
2. Its helpers in invocation order, each helper's own helpers immediately after it.
3. The next function the entry calls, with its helpers.

A function that runs while settings are still being read goes above one that runs only after the work starts.

Leave alone: files already in this order, tests, generated code, and helpers the page did not trace. Do not split a nested type. If the runtime calls a type's functions in a fixed order (setup, per-item, teardown), keep that order inside the type.

Declaration-order safety: never reorder functions if declaration order affects compilation or runtime semantics — e.g., C/C++ without forward declarations, Lua `local function`, non-hoisted function expressions (`const fn = () => ...`), or module top-level initialization references. Skip those functions or files and note why.

## Move

- Re-read the file right before cutting. Slice exact inclusive ranges, including the function's comment and attributes. Never retype bodies.
- Drop only the blank lines between slices; join slices with one blank line. If the language closes the enclosing type, that closer stays last.

## Fix the page

- Excerpt text stays valid when the body is unchanged; `.file` ranges usually do not. Find each excerpt in the new source and rewrite `Name.ext start–end` to that span. Check: the cited lines byte-equal the excerpt with `.step-link` elements removed, remaining tags stripped, and HTML entities decoded.
- Keep step arrows on the same calls and keep origin labels. A changed line number is no reason to retarget them.
- If a single excerpt previously covered multiple adjacent functions that are no longer adjacent, rebuild it from the new contiguous source and drop any function that already has its own step. Never leave a range that skips lines.

## Check

Run the smallest check the project already uses for the language (compile, typecheck, or unit test covering the moved files) before moving when possible, and again after moving. Do not run the program. If a previously passing check fails after moving, inspect the error (dropped/duplicated line, scope, or declaration-order dependency) and restore only the affected moved file or functions from pre-move text, then re-check.
