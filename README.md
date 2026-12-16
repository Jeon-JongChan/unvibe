# unvibe skills

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Agent Skills](https://img.shields.io/badge/Agent_Skills-Cursor_%7C_Claude_Code_%7C_Codex_%7C_Antigravity-1c1917)

**English** | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md)

Turn any codebase into a readable, call-order HTML walkthrough—and optionally reorder source files to match it.

`unvibe` traces static call relationships from an entry point (or across a whole repository) and generates one self-contained HTML page with a sticky file tree, step summaries, statement-level tooltips, and IDE-like identifier highlighting. Static traversal order does not guarantee actual runtime execution order.

![unvibe HTML walkthrough example](assets/example-walkthrough.png)

> *Example output: sticky file tree synced with scroll position, step links (`→ N`), hover/click statement tooltips with origin labels, and double-click identifier highlighting (`config`).*

## Skills

| Skill | What it does |
|-------|--------------|
| [`unvibe`](unvibe/SKILL.md) | Generates one self-contained HTML walkthrough with a file tree, table of contents, step summaries, and statement-level explanations. |
| [`unvibe-reflow`](unvibe-reflow/SKILL.md) | Reorders function declarations to match a traced call order without changing behavior, then updates citations in a specified HTML page. |

Both skills are language- and framework-agnostic, and generate walkthrough prose in the user's language. `unvibe-reflow` skips any move that could affect declaration-order semantics or cannot be verified safe. Install both folders side by side so `unvibe-reflow` can build on `unvibe` traces.

## Features

- **Self-contained single HTML**: No CDN, no build step, no local server required—open directly in any browser.
- **Sticky file tree & TOC**: Highlights the active step as you scroll and jumps cleanly across sections.
- **Branch-step color distinction**: Colors step numbers, tree badges, and `→ N` links for conditional/alternate branches differently from the main flow.
- **Libraries & Algorithms tab**: Includes a second tab summarizing the libraries and core algorithms used across the traced code, with clickable step references.
- **Statement-level explanations**: Hover, click/tap, or use keyboard (`Enter`/`Space`, `Esc`) to inspect what each statement receives, produces, and why—plus whether it calls project code or a library.
- **Double-click identifier highlight**: Double-click any variable or function name to highlight all occurrences within the same step.
- **Fast deterministic renderer**: Includes a zero-dependency Python 3.9+ builder ([`unvibe/scripts/render.py`](unvibe/scripts/render.py)) that slices verbatim source lines, escapes HTML, and statically verifies citations, links, and IDs (falls back to direct HTML generation when Python is unavailable).
- **Safe reflow**: Moves functions one file at a time with pre/post checks, declaration-order safety guards, and automatic rollback on failure.

## Install

Copy both `unvibe` (including `page.md`, `tone.md`, and `scripts/render.py`) and `unvibe-reflow` into a skills directory your agent reads:

| Agent | Project path | User path |
|---|---|---|
| Cursor | `.agents/skills/` or `.cursor/skills/` | `~/.agents/skills/` or `~/.cursor/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| Antigravity | `.agents/skills/` | `~/.gemini/config/skills/` (legacy: `~/.gemini/antigravity/skills/`) |

For other IDEs, check their Agent Skills discovery paths.

To disable automatic invocation:
- **Cursor / Claude Code**: add `disable-model-invocation: true` to each `SKILL.md` frontmatter.
- **Codex**: set `policy.allow_implicit_invocation: false` in each skill's `agents/openai.yaml`.

## Usage

Examples below are natural-language prompts, not shell commands:

| Prompt | Scope |
|---------|-------|
| `unvibe <function>` | Trace reachable happy-path project calls depth-first from a named function. |
| `unvibe start` | Trace reachable happy-path project calls depth-first from the program's entry point. |
| `unvibe all` | Trace every project call relationship, including alternate branches and error paths. Start with a shallow view of entry points and direct calls, then open detailed steps as needed; unresolved dynamic calls stay marked. |
| `unvibe-reflow` | Reorder function declarations using an existing unvibe HTML page or call trace. |

For explicit skill invocation, use `$unvibe start` in Codex or `/unvibe start` in Cursor, Claude Code, and Antigravity (same pattern for `unvibe-reflow`).

With no scope given, `unvibe` asks once before tracing whether to trace the found entry point (`start`) or the whole codebase (`all`). It also asks when multiple entry points exist without a default. `unvibe-reflow` updates an HTML page only when one is specified and can also run from a plain call list.

Output is saved to `.docs/` by default (unless another directory is specified), as `YYYY-MM-DD-HHMM-<entry>-flow.html` (with sanitized `<entry>` and numeric suffixes on collision).

### Interactive controls

| Action | Behavior |
|---|---|
| Open a step in Shallow flow (`all`) | Switch to its Detailed flow code; the shallow view stops after direct calls |
| Hover statement | Show floating tooltip with origin label |
| Click / tap / `Enter` / `Space` | Pin or unpin tooltip on that statement |
| Double-click identifier | Highlight all matching identifiers in the current step |
| Hover `→ N`, tree/summary badge, or caller line | Preview target step code or calling statement (`render.py`) |
| Click caller line | Scroll to the calling statement (or pick from a menu if multiple callers) (`render.py`) |
| Click linked function name | Open definition popover with a jump button (`Ctrl`/`Cmd`-click jumps directly) (`render.py`) |
| Click `→ N` badge | Jump to the called step |
| `Esc` | Close pinned tooltip and clear identifier highlight |

## How it works

```mermaid
flowchart LR
  A[Pick scope] --> B[Trace call relationships]
  B --> C[Build HTML<br/>render.py or page.md + tone.md]
  C --> D[Check prose, citations & links]
  D -.optional.-> E[unvibe-reflow]
```

## Files

- `unvibe/SKILL.md`: scope selection, static call tracing, writing and final checks
- `unvibe/page.md`: HTML/CSS/JS contract, accessibility, and citation check rules
- `unvibe/tone.md`: prose rules for titles, summaries, and tooltips
- `unvibe/scripts/render.py`: zero-dependency Python 3.9+ HTML builder and static citation/link verifier
- `unvibe-reflow/SKILL.md`: safe function reordering and citation updates

## License

[MIT](LICENSE)
