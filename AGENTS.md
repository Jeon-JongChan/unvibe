# Project Rules (`unvibe`)

This repository publishes open-source, IDE-agnostic Agent Skills (`unvibe` and `unvibe-reflow`). Follow these project rules when editing repository files:

1. **Repository language**: Keep all public repository files (`README.md`, `LICENSE`, `unvibe/*`, `unvibe-reflow/*`) in **English**, even if the conversation or user-global rules use another language (such as Korean). Localized README translations (`README.ko.md`, `README.ja.md`, `README.zh-CN.md`) and local `.docs/` reports may use their respective target languages.
2. **IDE portability**: Keep `SKILL.md` frontmatter and instructions portable across Cursor, Claude Code, Codex, Antigravity, and generic Agent Skills tools.
   - Do not add IDE-specific frontmatter (e.g., `disable-model-invocation: true`) by default; document optional per-IDE overrides in `README.md` only.
   - Do not require browser automation or local HTTP servers to complete a skill.
3. **Contract consistency**:
   - Keep HTML skeleton examples in `unvibe/page.md` strictly aligned with the prose rules (class names, `.file` path format, `tabindex="0"`, `#tip`).
   - Keep `unvibe/scripts/render.py` strictly aligned with `unvibe/page.md` (HTML structure, CSS, JS interactions, escaping, and citation checks).
   - Use ASCII heading anchors (e.g., `#citation-check`) for cross-file markdown links.
   - Keep line endings consistent (`LF`) across all tracked files.
4. **Documentation hygiene**:
   - Do not hardcode volatile "as of YYYY-MM-DD" dates or unverified external documentation URLs in `README.md`.
5. **Safety guards**:
   - Preserve declaration-order safety, pre/post-move checks, and existing-edit protection in `unvibe-reflow/SKILL.md`.
   - Preserve HTML escaping, unresolved dynamic call labeling, and filename sanitization in `unvibe/SKILL.md` and `unvibe/page.md`.
