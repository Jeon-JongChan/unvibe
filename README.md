# unvibe skills

Agent skills that turn a codebase into a readable, call-order walkthrough.

| Skill | What it does |
|-------|--------------|
| [`unvibe`](unvibe/SKILL.md) | Generates one self-contained HTML page that follows a program's real call order: file tree with step numbers, table of contents, a summary per step, and a hover tooltip per statement. |
| [`unvibe-reflow`](unvibe-reflow/SKILL.md) | Reorders functions in source files to match the traced call order, without changing behavior, then fixes the page's line citations. |

Both are language- and framework-agnostic. Page prose follows the user's language.

## Install

Copy the `unvibe` and `unvibe-reflow` folders into a skills directory your agent reads, for example:

- Generic Agent Skills: `.agents/skills/` (project)
- Cursor: `.cursor/skills/` (project) or `~/.cursor/skills/` (user)
- Claude Code: `.claude/skills/` (project) or `~/.claude/skills/` (user)
- Codex: `.agents/skills/` (project) or `~/.codex/skills/` (user)
- Antigravity: `.agent/skills/` (project) or `~/.gemini/antigravity/skills/` (user)

If you use Claude Code or Cursor and want manual-only invocation, you can add `disable-model-invocation: true` to each `SKILL.md` frontmatter.

## Usage

| Command | Scope |
|---------|-------|
| `unvibe <function>` | Trace reachable project calls depth-first from a named function. |
| `unvibe start` | Trace reachable project calls depth-first from the program's entry function. |
| `unvibe all` | Trace every call relationship across the project's own code. |
| `unvibe-reflow` | Reorder source to match an existing unvibe trace. |

With no scope given, `unvibe` asks once before tracing.

Output: the project's existing docs directory, else `.docs/`, as `YYYY-MM-DD-HHMM-<entry>-flow.html`. The output is a self-contained HTML file that opens directly in any browser.

## How it works

```mermaid
flowchart LR
  A[Pick scope] --> B[Trace call order]
  B --> C[Write page<br/>page.md + tone.md]
  C --> D[Review prose<br/>tone.md]
  D -.optional.-> E[unvibe-reflow]
```

## Files

- `unvibe/SKILL.md`: scope, call-order tracing, workflow
- `unvibe/page.md`: HTML/CSS/JS contract for the page
- `unvibe/tone.md`: prose rules for titles, summaries, and tooltips
- `unvibe-reflow/SKILL.md`: source reordering and citation fixes

## License

[MIT](LICENSE)
