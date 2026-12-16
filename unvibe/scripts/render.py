#!/usr/bin/env python3
"""Render a self-contained unvibe HTML walkthrough from a JSON trace spec.

Uses Python 3 standard library only so it works identically across IDEs and OSes.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys


class _CitationParser(HTMLParser):
    """Parse generated HTML statically to verify IDs, links, and code citations."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.hrefs: list[str] = []
        self.excerpts: list[str] = []
        self._in_code = False
        self._skip_depth = 0
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        elem_id = attr_map.get("id")
        if elem_id:
            self.ids.append(elem_id)
        href = attr_map.get("href")
        if href and href.startswith("#"):
            self.hrefs.append(href[1:])
        if tag == "code" and (attr_map.get("class") or "").startswith("language-"):
            self._in_code = True
            self._buf = []
        elif self._in_code and tag == "a" and "step-link" in (attr_map.get("class") or "").split():
            self._skip_depth += 1
        elif self._skip_depth > 0:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if self._in_code and tag == "code":
            self.excerpts.append("".join(self._buf))
            self._in_code = False
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_code and self._skip_depth == 0:
            self._buf.append(data)


def sanitize_entry(entry: str) -> str:
    """Convert an entry name into a filename-safe ASCII slug."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", entry).strip("-")
    return cleaned or "entry"


def resolve_output_path(root: Path, out: str | None, out_dir: str | None, entry: str | None) -> Path:
    """Resolve the destination HTML path relative to project root with collision suffixing."""
    if out:
        raw = Path(out)
        base = raw if raw.is_absolute() else root / raw
    else:
        raw_dir = Path(out_dir or ".docs")
        target_dir = raw_dir if raw_dir.is_absolute() else root / raw_dir
        stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
        slug = sanitize_entry(entry or "entry")
        base = target_dir / f"{stamp}-{slug}-flow.html"
    base.parent.mkdir(parents=True, exist_ok=True)
    if not base.exists():
        return base
    stem, suffix = base.stem, base.suffix or ".html"
    index = 2
    while True:
        candidate = base.with_name(f"{stem}-{index}{suffix}")
        if not candidate.exists():
            return candidate
        index += 1


def read_source_lines(root: Path, rel_path: str, cache: dict[str, list[str]]) -> list[str]:
    """Read and cache UTF-8 LF-normalized lines from a file strictly inside project root."""
    key = rel_path.replace("\\", "/")
    if key not in cache:
        root_resolved = root.resolve()
        full_path = (root_resolved / Path(key)).resolve()
        if not full_path.is_relative_to(root_resolved):
            raise ValueError(f"source path escapes project root: {rel_path}")
        # Strict UTF-8 (with BOM stripping) avoids silent character corruption on non-UTF-8 files.
        text = full_path.read_text(encoding="utf-8-sig")
        cache[key] = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return cache[key]


def slice_lines(lines: list[str], start: int, end: int, label: str) -> str:
    """Return the exact 1-based inclusive line slice from cached source lines."""
    if start < 1 or end < start or end > len(lines):
        raise ValueError(f"{label}: line range {start}-{end} out of bounds (1-{len(lines)})")
    return "\n".join(lines[start - 1 : end])


def render_chunk_inner(text: str, links: list[dict], step_id: int, branch_ids: set[int]) -> str:
    """HTML-escape chunk text and insert .step-link anchors without extra whitespace."""
    if not links:
        return html.escape(text, quote=False)
    # Locate non-overlapping insertion points in order of appearance.
    insertions: list[tuple[int, int, bool]] = []
    search_from = 0
    for link in links:
        after = link["after"]
        target = int(link["target"])
        idx = text.find(after, search_from)
        if idx < 0:
            idx = text.find(after)
        if idx < 0:
            raise ValueError(f"step {step_id}: link anchor {after!r} not found in chunk")
        pos = idx + len(after)
        is_branch = bool(link.get("branch")) or target in branch_ids
        insertions.append((pos, target, is_branch))
        search_from = pos
    insertions.sort(key=lambda item: item[0])
    parts: list[str] = []
    cursor = 0
    for pos, target, is_branch in insertions:
        parts.append(html.escape(text[cursor:pos], quote=False))
        cls = "step-link branch" if is_branch else "step-link"
        parts.append(f'<a class="{cls}" href="#n{target}">→ {target}</a>')
        cursor = pos
    parts.append(html.escape(text[cursor:], quote=False))
    return "".join(parts)


def render_chunks(step: dict, lines: list[str], branch_ids: set[int]) -> tuple[str, str]:
    """Build all .chunk spans for a step and return (code_html, expected_source)."""
    step_id = int(step["id"])
    start, end = int(step["start"]), int(step["end"])
    expected = slice_lines(lines, start, end, f"step {step_id}")
    chunks = step.get("chunks") or []
    if not chunks:
        raise ValueError(f"step {step_id}: at least one chunk is required")

    spans: list[str] = []
    expected_cursor = start
    for idx, ch in enumerate(chunks):
        c_start, c_end = int(ch["start"]), int(ch["end"])
        if c_start < expected_cursor:
            raise ValueError(
                f"step {step_id} chunk {idx + 1}: overlapping start line {c_start} (cursor at {expected_cursor})"
            )
        if c_start > expected_cursor:
            gap = lines[expected_cursor - 1 : c_start - 1]
            if any(line.strip() for line in gap):
                raise ValueError(
                    f"step {step_id} chunk {idx + 1}: skipped non-blank lines {expected_cursor}-{c_start - 1}"
                )
            # Attach preceding blank lines to the following chunk per page.md.
            c_start = expected_cursor
        if idx == len(chunks) - 1 and c_end < end:
            tail = lines[c_end:end]
            if any(line.strip() for line in tail):
                raise ValueError(
                    f"step {step_id}: chunks end at line {c_end}, missing non-blank lines through {end}"
                )
            # Attach trailing blank lines at the end of the step to its last chunk.
            c_end = end
        chunk_text = slice_lines(lines, c_start, c_end, f"step {step_id} chunk {idx + 1}")
        if not chunk_text.strip():
            raise ValueError(f"step {step_id} chunk {idx + 1}: empty or whitespace-only chunk")
        # Include the newline separating this chunk from the next so textContent matches source.
        if c_end < end:
            chunk_text += "\n"
        tip_text = (ch.get("tip") or "").strip()
        if not tip_text:
            raise ValueError(f"step {step_id} chunk {idx + 1}: tip must not be empty")
        tip_attr = html.escape(tip_text, quote=True)
        src_val = ch.get("src")
        src_attr = f' data-src="{html.escape(src_val, quote=True)}"' if src_val else ""
        inner = render_chunk_inner(chunk_text, ch.get("links") or [], step_id, branch_ids)
        spans.append(f'<span class="chunk" tabindex="0"{src_attr} data-tip="{tip_attr}">{inner}</span>')
        expected_cursor = c_end + 1

    if expected_cursor - 1 != end:
        raise ValueError(
            f"step {step_id}: chunks end at line {expected_cursor - 1}, expected {end}"
        )
    return "".join(spans), expected


def build_file_tree(steps: list[dict], unconnected: list[str], branch_ids: set[int]) -> str:
    """Build nested <ul> HTML representing the project directory tree and step anchors."""
    tree: dict = {}

    def insert_file(rel_path: str) -> dict:
        node = tree
        parts = [p for p in rel_path.replace("\\", "/").split("/") if p]
        for part in parts[:-1]:
            node = node.setdefault(part + "/", {})
        return node.setdefault(parts[-1], {"__funcs__": {}})

    for step in steps:
        file_node = insert_file(step["file"])
        file_node["__funcs__"].setdefault(step["function"], []).append(int(step["id"]))
    for rel_path in unconnected:
        insert_file(rel_path)

    def render_node(node: dict) -> str:
        items: list[str] = []
        # Directories first, then files, preserving stable alphabetical order.
        dirs = sorted(k for k in node if k.endswith("/"))
        files = sorted(k for k in node if not k.endswith("/") and k != "__funcs__")
        for d in dirs:
            # Collapse single-child directory chains (e.g. src/main/java/com/example/) onto one line.
            label = d
            child = node[d]
            while True:
                sub_dirs = [k for k in child if k.endswith("/")]
                sub_files = [k for k in child if not k.endswith("/") and k != "__funcs__"]
                if len(sub_dirs) == 1 and not sub_files:
                    only_dir = sub_dirs[0]
                    label += only_dir
                    child = child[only_dir]
                else:
                    break
            items.append(f"<li>{html.escape(label)}<ul>{render_node(child)}</ul></li>")
        for f in files:
            funcs: dict[str, list[int]] = node[f]["__funcs__"]
            if not funcs:
                items.append(f"<li>{html.escape(f)}</li>")
            else:
                func_items = []
                for fn_name, ids in funcs.items():
                    anchors = "".join(
                        f'<a class="branch" href="#n{i}">{i}</a>'
                        if i in branch_ids
                        else f'<a href="#n{i}">{i}</a>'
                        for i in ids
                    )
                    func_items.append(f"<li>{html.escape(fn_name)}{anchors}</li>")
                items.append(f"<li>{html.escape(f)}<ul>{''.join(func_items)}</ul></li>")
        return "".join(items)

    return render_node(tree)


def render_summary_list(
    items: list[dict], desc_key: str, empty_label: str, branch_ids: set[int]
) -> str:
    """Render a summary list of libraries or algorithms with optional step references."""
    if not items:
        return f'<p class="summary-empty">{empty_label}</p>'
    rows: list[str] = []
    for item in items:
        name = html.escape(str(item["name"]))
        desc = html.escape(str(item.get(desc_key) or ""))
        why_raw = str(item.get("why") or "").strip()
        why_html = f'<p class="summary-why">{html.escape(why_raw)}</p>' if why_raw else ""
        step_ids = [int(s) for s in (item.get("steps") or [])]
        refs_html = ""
        if step_ids:
            anchors = "".join(
                f'<a class="{"step-ref branch" if sid in branch_ids else "step-ref"}" href="#n{sid}">{sid}</a>'
                for sid in step_ids
            )
            refs_html = f'<span class="step-refs">{anchors}</span>'
        rows.append(
            f'<li class="summary-item">'
            f'<div class="summary-head"><strong>{name}</strong>{refs_html}</div>'
            f'<p>{desc}</p>{why_html}</li>'
        )
    return f'<ul class="summary-list">{"".join(rows)}</ul>'


def render_shallow_flow(spec: dict, labels: dict, empty_label: str) -> str:
    """Show flow starts and direct callees, reusing detailed summaries without expanding grandchildren."""
    steps = spec.get("steps") or []
    nodes: dict[int, dict] = {}
    functions: dict[tuple[str, str], int] = {}
    canonical: dict[int, int] = {}
    for step in steps:
        sid = int(step["id"])
        key = (step["file"].replace("\\", "/"), step["function"])
        first = functions.setdefault(key, sid)
        canonical[sid] = first
        nodes.setdefault(first, step)
    edges: dict[int, dict[int, bool]] = {sid: {} for sid in nodes}
    for step in steps:
        source = canonical[int(step["id"])]
        for chunk in step.get("chunks") or []:
            for link in chunk.get("links") or []:
                target_id = int(link["target"])
                if target_id not in canonical:
                    raise ValueError(f"shallow flow: unknown target step {target_id}")
                target = canonical[target_id]
                branch = bool(link.get("branch") or nodes[target].get("branch"))
                edges[source][target] = edges[source].get(target, True) and branch

    roots: list[int] = []
    for entry in spec.get("entrySteps") or []:
        sid = int(entry)
        if sid not in canonical:
            raise ValueError(f"shallow flow: unknown entry step {sid}")
        if canonical[sid] not in roots:
            roots.append(canonical[sid])
    if not roots:
        incoming = {target for source, calls in edges.items() for target in calls if source != target}
        roots = [sid for sid in nodes if sid not in incoming]

    # Traverse only for component coverage; rendering below always stops after direct calls.
    covered: set[int] = set()

    def cover(start: int) -> None:
        """Mark reachable functions without recursing, including shared calls and cycles."""
        pending = [start]
        while pending:
            sid = pending.pop()
            if sid in covered:
                continue
            covered.add(sid)
            pending.extend(edges[sid])

    for root in roots:
        cover(root)
    for sid in nodes:
        if sid not in covered:
            roots.append(sid)
            cover(sid)

    def card(sid: int, branch: bool = False) -> str:
        """Link a compact role summary to its first detailed excerpt with escaped source metadata."""
        step = nodes[sid]
        cls = "shallow-node branch" if branch or step.get("branch") else "shallow-node"
        path = step["file"].replace("\\", "/")
        return (
            f'<div class="{cls}" data-step="{sid}">'
            f'<h3><a class="shallow-jump" href="#n{sid}"><span class="step-ref">{sid}</span> {html.escape(step["brief"])}</a></h3>'
            f'<p class="shallow-path"><code>{html.escape(path)} · {html.escape(step["function"])}</code></p>'
            f'<p>{html.escape(step["summary"])}</p></div>'
        )

    groups: list[str] = []
    for root in roots:
        children = "".join(
            f'<li><span class="shallow-arrow" aria-hidden="true">→</span>{card(target, branch)}</li>'
            for target, branch in edges[root].items()
        )
        cls = "shallow-group" if children else "shallow-group leaf"
        groups.append(
            f'<section class="{cls}" data-root="{root}">{card(root)}'
            + (f'<ol class="shallow-calls">{children}</ol>' if children else "")
            + '</section>'
        )
    body = "".join(groups) or f'<p class="summary-empty">{empty_label}</p>'
    files = spec.get("unconnected") or []
    if files:
        heading = html.escape(labels.get("unconnected", "Files without traced calls"))
        items = "".join(f'<li><code>{html.escape(path)}</code></li>' for path in files)
        body += f'<section class="shallow-files"><h2>{heading}</h2><ul>{items}</ul></section>'
    hint = html.escape(labels.get("shallowHint", "Flow starts and direct calls only. Open a step for details; static links do not guarantee runtime order."))
    return f'<p class="shallow-hint">{hint}</p>{body}'


def verify_html(html_text: str, expected_excerpts: list[str]) -> None:
    """Statically verify duplicate IDs, internal link targets, and verbatim citations."""
    parser = _CitationParser()
    parser.feed(html_text)

    seen: set[str] = set()
    dups = [i for i in parser.ids if i in seen or seen.add(i)]
    if dups:
        raise ValueError(f"duplicate HTML IDs found: {sorted(set(dups))}")

    missing_targets = [h for h in parser.hrefs if h not in seen]
    if missing_targets:
        raise ValueError(f"broken internal links: {sorted(set(missing_targets))}")

    if len(parser.excerpts) != len(expected_excerpts):
        raise ValueError(
            f"excerpt count mismatch: HTML has {len(parser.excerpts)}, expected {len(expected_excerpts)}"
        )
    for idx, (got, exp) in enumerate(zip(parser.excerpts, expected_excerpts), start=1):
        got_lf = got.replace("\r\n", "\n").replace("\r", "\n")
        if got_lf != exp:
            raise ValueError(f"citation mismatch in step {idx}")


CSS = """:root { --ink:#1c1917; --sub:#57534e; --line:#e7e5e4; --bg:#f5f5f4; --card:#fff; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
  font:15px/1.7 system-ui,-apple-system,"Segoe UI","Malgun Gothic","Apple SD Gothic Neo",sans-serif; }
header { background:#1c1917; color:#fafaf9; padding:18px 22px; display:flex; align-items:center; justify-content:space-between; gap:16px; }
header h1 { margin:0; font-size:20px; }
header p { margin:4px 0 0; color:#d6d3d1; font-size:13px; }
.header-actions { display:flex; flex-wrap:wrap; gap:8px; }
#toc-btn, #notes-btn { background:#fafaf9; color:#1c1917; border:0; padding:8px 14px; font-family:inherit; font-size:14px; line-height:1.3; cursor:pointer; }
#notes-btn[aria-pressed="true"] { background:#fde047; }
#notes-btn:focus-visible { outline:2px solid #fde047; outline-offset:3px; }
.tabs { display:flex; flex-wrap:wrap; gap:4px; background:#292524; padding:0 22px; border-top:1px solid #44403c; }
.tab { background:transparent; color:#d6d3d1; border:0; border-bottom:2px solid transparent; padding:10px 14px;
  font-family:inherit; font-size:14px; font-weight:600; cursor:pointer; }
.tab:hover { color:#fafaf9; }
.tab.active { color:#fafaf9; border-bottom-color:#fde047; }
.layout { display:flex; align-items:flex-start; gap:12px; width:100%; margin:0; padding:12px; }
.layout[hidden], .summary-panel[hidden], .shallow-panel[hidden] { display:none; }
main { flex:1; min-width:0; margin:0; padding:4px 4px 24px; }
h2 { margin:20px 0 10px; font-size:17px; border-bottom:2px solid var(--ink); padding-bottom:4px; }
.map { position:sticky; top:12px; width:400px; flex:none; max-height:calc(100vh - 24px);
  overflow:auto; background:var(--card); border:1px solid var(--line); padding:12px 14px 14px; margin:0; }
.ftree, .ftree ul { list-style:none; margin:0; padding:0; }
.ftree ul { margin-left:0.95em; padding-left:0.75em; border-left:1px solid var(--line); }
.ftree li { margin:3px 0; font:13px/1.45 ui-monospace,Consolas,"D2Coding",monospace; white-space:nowrap; }
.ftree a { display:inline-block; min-width:1.5em; margin-left:6px; padding:0 5px;
  background:#1c1917; color:#fafaf9; text-decoration:none; text-align:center; font-size:12px; }
.ftree a.branch { background:#b45309; color:#fafaf9; }
.ftree a:hover, .ftree a.here, .ftree a.branch:hover, .ftree a.branch.here { background:#1d4ed8; }
.ftree li.here { background:#e8eef8; }
.row { background:var(--card); border:1px solid var(--line); padding:12px 14px 14px; margin:0 0 10px; }
.meta { display:grid; grid-template-columns:auto 1fr; gap:4px 10px; align-items:baseline; margin:0 0 8px; }
.ord { font:700 22px/1 ui-monospace,Consolas,"D2Coding",monospace; }
.row.branch .ord { color:#b45309; }
.brief { margin:0; font-weight:700; font-size:15px; line-height:1.45; }
.call { grid-column:1 / -1; justify-self:start; color:var(--sub); font:13px/1.45 ui-monospace,Consolas,"D2Coding",monospace; overflow-wrap:anywhere; }
.call.has-callers { cursor:pointer; text-decoration:underline dotted #a8a29e; text-underline-offset:3px; }
.call.has-callers:hover { color:#1d4ed8; }
.call.has-callers:focus-visible { color:#1d4ed8; outline:2px solid #1d4ed8; outline-offset:2px; border-radius:2px; }
.file { font:12px/1.4 ui-monospace,Consolas,"D2Coding",monospace; color:var(--sub); margin:8px 0 4px; }
.summary { margin:2px 0 12px; font-size:14px; }
.chunk { border-radius:2px; cursor:help; }
.chunk.active, .chunk:focus-visible { background:rgba(250,204,21,.20); box-shadow:inset 0 0 0 1px rgba(250,204,21,.55); outline:none; }
.chunk.jump-hit { background:rgba(56,189,248,.28); box-shadow:inset 0 0 0 1px rgba(56,189,248,.75); }
pre.src a.step-link { color:#1c1917; background:#fde047; text-decoration:none; font-weight:700;
  font-size:11px; line-height:1.4; padding:0 4px; margin-left:4px; border-radius:2px; white-space:nowrap; }
pre.src a.step-link.branch { background:#fb923c; color:#1c1917; }
.summary-panel { width:100%; margin:0; padding:16px 12px 28px; }
.shallow-panel { width:100%; padding:12px; }
.shallow-hint { margin:0 0 12px; color:var(--sub); }
.shallow-group { display:grid; grid-template-columns:minmax(220px,1fr) minmax(0,2fr); align-items:start; gap:18px;
  border:1px solid var(--line); padding:14px; margin-bottom:12px; }
.shallow-group.leaf { grid-template-columns:1fr; }
.shallow-node { background:var(--card); border:1px solid var(--line); padding:12px; min-width:0; overflow-wrap:anywhere; }
.shallow-node h3 { margin:0 0 6px; font-size:15px; }
.shallow-node h3 a { color:var(--ink); text-decoration:none; }
.shallow-node h3 a:hover { color:#1d4ed8; }
.shallow-node h3 a:focus-visible { outline:2px solid #1d4ed8; outline-offset:3px; }
.shallow-node p { margin:6px 0 0; font-size:14px; }
.shallow-node .shallow-path { color:var(--sub); font:12px/1.5 ui-monospace,Consolas,monospace; }
.shallow-node.branch .step-ref { background:#b45309; }
.shallow-calls { list-style:none; padding:0; margin:0; display:grid; gap:10px; }
.shallow-calls li { display:grid; grid-template-columns:20px minmax(0,1fr); gap:8px; align-items:start; }
.shallow-arrow { padding-top:12px; color:var(--sub); }
.shallow-files { padding:12px; background:var(--card); border:1px solid var(--line); overflow-wrap:anywhere; }
@media (max-width:700px) { .shallow-group { grid-template-columns:1fr; } }
.summary-grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:12px; align-items:start; }
.summary-card { background:var(--card); border:1px solid var(--line); padding:14px 16px 16px; }
.summary-card h2 { margin:0 0 12px; font-size:17px; border-bottom:2px solid var(--ink); padding-bottom:4px; }
.summary-list { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:10px; }
.summary-item { border-bottom:1px solid var(--line); padding-bottom:10px; }
.summary-item:last-child { border-bottom:0; padding-bottom:0; }
.summary-head { display:flex; align-items:center; flex-wrap:wrap; gap:6px 8px; margin:0 0 4px; }
.summary-head strong { font:700 14px/1.4 ui-monospace,Consolas,"D2Coding",monospace; }
.summary-item p, .summary-empty { margin:0; font-size:14px; color:var(--sub); }
.summary-item p.summary-why { margin-top:6px; padding-left:8px; border-left:2px solid #d6d3d1; color:var(--ink); }
.step-refs { display:inline-flex; gap:4px; flex-wrap:wrap; }
.step-ref { display:inline-block; min-width:1.5em; padding:0 5px; background:#1c1917; color:#fafaf9;
  text-decoration:none; text-align:center; font:12px/1.45 ui-monospace,Consolas,"D2Coding",monospace; }
.step-ref.branch { background:#b45309; }
.step-ref:hover { background:#1d4ed8; }
#tip { position:fixed; z-index:30; max-width:520px; padding:8px 12px;
  background:#fff; color:#1c1917; border:1px solid var(--line); font-family:inherit; font-size:13px; line-height:1.45;
  box-shadow:0 6px 18px rgba(0,0,0,.12); pointer-events:none; }
#tip .tip-src { display:block; margin-top:6px; color:#a8a29e; font-size:12px; }
#peek { position:fixed; z-index:31; max-width:560px; padding:8px 10px;
  background:#1c1917; color:#fafaf9; border:1px solid #44403c; border-radius:4px;
  box-shadow:0 8px 22px rgba(0,0,0,.28); pointer-events:none; }
#peek .peek-item + .peek-item { margin-top:8px; padding-top:8px; border-top:1px solid #44403c; }
#peek .peek-head { font-size:12px; font-weight:700; color:#fde047; margin:0 0 2px; }
#peek .peek-file { font:11px/1.35 ui-monospace,Consolas,"D2Coding",monospace; color:#a8a29e; margin:0 0 4px; overflow-wrap:anywhere; }
#peek pre { margin:0; font:12px/1.45 ui-monospace,Consolas,"D2Coding",monospace; color:#e7e5e4; white-space:pre-wrap; overflow-wrap:anywhere; }
#peek .peek-more { margin-top:6px; font-size:11px; color:#a8a29e; }
#call-menu { position:fixed; z-index:32; max-width:460px; max-height:280px; overflow:auto; padding:4px;
  background:#fff; color:var(--ink); border:1px solid var(--line); border-radius:4px;
  box-shadow:0 8px 22px rgba(0,0,0,.16); }
#call-menu button { display:block; width:100%; text-align:left; background:transparent; border:0;
  padding:6px 8px; cursor:pointer; font-family:inherit; border-radius:3px; }
#call-menu button:hover, #call-menu button:focus-visible { background:#e8eef8; outline:none; }
#call-menu .cm-head { display:block; font-size:13px; font-weight:700; color:var(--ink); }
#call-menu .cm-file { display:block; font:11px/1.35 ui-monospace,Consolas,"D2Coding",monospace; color:var(--sub); overflow-wrap:anywhere; }
#call-menu .cm-code { display:block; margin-top:2px; font:11.5px/1.35 ui-monospace,Consolas,"D2Coding",monospace; color:#44403c; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
#def-pop { position:fixed; z-index:33; max-width:600px; max-height:380px; display:flex; flex-direction:column;
  background:#1c1917; color:#fafaf9; border:1px solid #44403c; border-radius:4px;
  box-shadow:0 10px 26px rgba(0,0,0,.35); }
#def-pop[hidden] { display:none; }
#def-pop .def-bar { display:flex; align-items:flex-start; justify-content:space-between; gap:10px;
  padding:8px 10px; border-bottom:1px solid #44403c; }
#def-pop .def-meta { min-width:0; }
#def-pop .def-head { font-size:12px; font-weight:700; color:#fde047; }
#def-pop .def-file { font:11px/1.35 ui-monospace,Consolas,"D2Coding",monospace; color:#a8a29e; overflow-wrap:anywhere; }
#def-pop .def-jump { flex:none; border:0; border-radius:2px; padding:2px 7px; cursor:pointer;
  background:#fde047; color:#1c1917; font:700 11px/1.5 ui-monospace,Consolas,"D2Coding",monospace; white-space:nowrap; }
#def-pop .def-jump.branch { background:#fb923c; }
#def-pop .def-jump:hover, #def-pop .def-jump:focus-visible { background:#1d4ed8; color:#fafaf9; outline:none; }
#def-pop pre { margin:0; padding:8px 10px; overflow:auto; font:12px/1.45 ui-monospace,Consolas,"D2Coding",monospace;
  color:#e7e5e4; white-space:pre-wrap; overflow-wrap:anywhere; }
pre.src { display:flex; align-items:flex-start; margin:0; background:#1e1e1e; color:#d4d4d4; padding:12px 14px; overflow:auto;
  font:12.5px/20px ui-monospace,Consolas,"D2Coding",monospace; }
pre.src .lnums { flex:none; text-align:right; color:#78716c; font-size:11px; line-height:20px;
  padding-right:12px; margin-right:12px; border-right:1px solid #333; user-select:none; }
pre.src code { flex:1; min-width:0; font:inherit; color:inherit; background:transparent; }
.code-frame { overflow:auto; }
.code-diagram { position:relative; }
/* Reserve a side column only when an explanation cannot fit beside its source. */
.code-diagram.with-notes { display:grid; grid-template-columns:minmax(280px,1fr) 0; gap:0; min-width:660px; align-items:center; }
.code-diagram.with-notes.has-cards { grid-template-columns:var(--flow-code-width) minmax(300px,1fr); gap:48px; }
.code-diagram.with-notes pre.src { min-width:280px; }
.flow-notes { position:relative; min-width:0; }
.flow-note { position:absolute; left:0; right:0; z-index:2; padding:8px 10px; border:1px solid #a8a29e;
  background:#fffbeb; color:var(--ink); font:13px/1.6 system-ui,sans-serif; white-space:pre-wrap; overflow-wrap:anywhere; }
.flow-note:not(.inline-note) { max-width:80ch; text-wrap:pretty; }
.note-arrow { display:none; }
.flow-note .note-src { display:block; margin-top:6px; color:var(--sub); font-size:12px; }
.flow-note.inline-note { right:auto; width:max-content; padding:0; border:0; background:transparent;
  color:#a8a29e; font:12.5px/20px ui-monospace,Consolas,"D2Coding",monospace; white-space:nowrap; overflow-wrap:normal; }
.flow-note.inline-note .note-arrow { display:inline-block; margin-right:8px; color:#f87171; font-weight:700; }
.flow-note.inline-note .note-src { position:absolute; width:1px; height:1px; margin:0; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }
.note-wires { position:absolute; inset:0; width:100%; height:100%; pointer-events:none; z-index:1; overflow:visible; }
.note-wires path { fill:none; stroke:#b45309; stroke-width:1.5; }
.note-wires marker path { fill:#b45309; stroke:none; }
.tok-c { color:#6a9955; }
.tok-s { color:#ce9178; }
.tok-k { color:#569cd6; }
.tok-n { color:#b5cea8; }
.tok-a { color:#dcdcaa; }
.tok-id { border-radius:2px; }
.tok-id.fn-link { cursor:pointer; text-decoration:underline dotted rgba(253,224,71,.7); text-underline-offset:2px; }
.tok-id.fn-link.branch { text-decoration-color:rgba(251,146,60,.8); }
.tok-id.fn-link:hover, .tok-id.fn-link.def-open, .tok-id.fn-link:focus-visible { background:rgba(253,224,71,.16); outline:none; }
.tok-id.id-hit { background:rgba(56,189,248,.32); box-shadow:0 0 0 1px rgba(56,189,248,.7); }
dialog { border:1px solid var(--line); padding:16px 18px 18px; max-width:360px; }
dialog h2 { margin:0 0 8px; border:0; padding:0; font-size:16px; }
dialog a { display:block; color:var(--ink); text-decoration:none; padding:3px 0; }
dialog a:hover { color:#1d4ed8; }
dialog form { margin:10px 0 0; }
dialog button { font-family:inherit; font-size:14px; line-height:1; padding:6px 12px; cursor:pointer; }
@media (max-width:900px) {
  .layout { flex-direction:column; }
  main { width:100%; }
  .map { position:sticky; top:0; width:auto; max-height:38vh; z-index:2; }
}"""

JS = r"""const LANGS = {
  java: { kw:"abstract assert boolean break byte case catch char class const continue default do double else enum extends final finally float for if implements import instanceof int interface long native new package private protected public return short static strictfp super switch synchronized this throw throws transient try void volatile while var record yield true false null", c:/\/\*[\s\S]*?\*\/|\/\/.*/ },
  js: { kw:"async await break case catch class const continue debugger default delete do else export extends finally for from function if import in instanceof let new of return static super switch this throw try typeof var void while with yield true false null undefined", c:/\/\*[\s\S]*?\*\/|\/\/.*/ },
  ts: { kw:"abstract as async await break case catch class const continue debugger default delete do else enum export extends finally for from function if implements import in instanceof interface keyof let new of private protected public readonly return static super switch this throw try type typeof var void while with yield true false null undefined", c:/\/\*[\s\S]*?\*\/|\/\/.*/ },
  python: { kw:"False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield match case", c:/#.*/ },
  go: { kw:"break case chan const continue default defer else fallthrough for func go goto if import interface map package range return select struct switch type var true false nil iota", c:/\/\*[\s\S]*?\*\/|\/\/.*/ },
  rust: { kw:"as async await break const continue crate dyn else enum extern false fn for if impl in let loop match mod move mut pub ref return self Self static struct super trait true type unsafe use where while", c:/\/\*[\s\S]*?\*\/|\/\/.*/ },
  c: { kw:"auto break case char const continue default do double else enum extern float for goto if inline int long register restrict return short signed sizeof static struct switch typedef union unsigned void volatile while true false NULL nullptr class namespace template typename public private protected virtual override new delete", c:/\/\*[\s\S]*?\*\/|\/\/.*/ },
  kotlin: { kw:"as break class continue do else false for fun if in interface is null object package return super this throw true try typealias val var when while by data enum sealed suspend override private protected public internal open companion", c:/\/\*[\s\S]*?\*\/|\/\/.*/ },
  lua: { kw:"and break do else elseif end false for function if in local nil not or repeat return then true until while continue export type typeof", c:/--\[(?<commentEquals>=*)\[[\s\S]*?\]\k<commentEquals>\]|--[^\n]*/ }
};
LANGS.javascript = LANGS.js; LANGS.typescript = LANGS.ts; LANGS.py = LANGS.python;
LANGS.rs = LANGS.rust; LANGS.cpp = LANGS.c; LANGS.csharp = LANGS.c; LANGS.cs = LANGS.c; LANGS.kt = LANGS.kotlin;
LANGS.luau = LANGS.lua;
// Escape highlighted source without allowing source text to become HTML.
function esc(s){return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}
// Classify comments and strings together so comment markers inside strings remain code.
function paint(src, lang){
  const spec = LANGS[lang];
  const kw = spec ? new Set(spec.kw.split(" ")) : null;
  const cSrc = spec ? spec.c.source : "(?!)";
  const comment = new RegExp("^(?:" + cSrc + ")$", "u");
  const lua = lang === "lua" || lang === "luau";
  const longString = lua ? '\\[(?<stringEquals>=*)\\[[\\s\\S]*?\\]\\k<stringEquals>\\]|' : '';
  const re = new RegExp(cSrc + '|' + longString + '"{3}[\\s\\S]*?"{3}|\'{3}[\\s\\S]*?\'{3}|"(?:\\\\.|[^"\\\\\\n])*"|\'(?:\\\\.|[^\'\\\\\\n])*\'|`(?:\\\\.|[^`\\\\])*`|@[A-Za-z_][\\w]*|\\b\\d[\\d_.]*[fFdDlL]?\\b|(?<![\\p{L}\\p{N}_$])[\\p{L}_$][\\p{L}\\p{N}_$]*(?![\\p{L}\\p{N}_$])', "gu");
  let out = "", i = 0, m;
  while ((m = re.exec(src))) {
    out += esc(src.slice(i, m.index));
    const t = m[0];
    let cls = "";
    if (comment.test(t)) cls = "tok-c";
    else if (t.startsWith('"') || t.startsWith("'") || t.startsWith("`") || (lua && t.startsWith("["))) cls = "tok-s";
    else if (t.startsWith("@")) cls = "tok-a";
    else if (kw && kw.has(t)) cls = "tok-k";
    else if (/^\d/.test(t)) cls = "tok-n";
    else if (/^[\p{L}_$]/u.test(t)) {
      out += '<span class="tok-id" data-id="' + esc(t) + '">' + esc(t) + "</span>";
      i = m.index + t.length;
      continue;
    }
    out += cls ? '<span class="' + cls + '">' + esc(t) + "</span>" : esc(t);
    i = m.index + t.length;
  }
  return out + esc(src.slice(i));
}
// Share significant source nodes between explanation eligibility and arrow anchoring.
function sourceTextNodes(ch) {
  const walker = document.createTreeWalker(ch, NodeFilter.SHOW_TEXT);
  const nodes = [];
  let node;
  while ((node = walker.nextNode())) {
    if (node.textContent.trim() && !node.parentElement.closest(".tok-c, .step-link")) nodes.push(node);
  }
  return nodes;
}
document.querySelectorAll("pre.src code").forEach(code => {
  const m = (code.className || "").match(/language-([A-Za-z0-9_+-]+)/);
  const lang = m ? m[1].toLowerCase() : "text";
  code.querySelectorAll(".chunk").forEach(ch => {
    [...ch.childNodes].forEach(node => {
      if (node.nodeType !== 3) return;
      const span = document.createElement("span");
      span.innerHTML = paint(node.textContent, lang);
      node.replaceWith(span);
    });
    // Keep comment text and coloring, but remove flow interaction from comment-only chunks.
    if (!sourceTextNodes(ch).length) {
      ch.classList.replace("chunk", "source-comment");
      ["tabindex", "data-tip", "data-src"].forEach(attr => ch.removeAttribute(attr));
    }
  });
});
const tip = document.getElementById("tip");
let pinned = null;
// Clear transient highlighting while retaining persistent note associations.
function clearActive() {
  document.querySelectorAll(".chunk.active").forEach(el => {
    el.classList.remove("active");
    if (!el.closest(".with-notes")) el.removeAttribute("aria-describedby");
  });
}
// Show a floating explanation only when no persistent note or interactive popup owns it.
function showTip(ch, clientX, clientY) {
  if (callMenuAnchor || defPopAnchor || ch.closest(".with-notes")) return;
  tip.replaceChildren();
  tip.appendChild(document.createTextNode(ch.dataset.tip || ""));
  if (ch.dataset.src) {
    const s = document.createElement("span");
    s.className = "tip-src";
    s.textContent = ch.dataset.src;
    tip.appendChild(s);
  }
  tip.hidden = false;
  clearActive();
  ch.classList.add("active");
  ch.setAttribute("aria-describedby", "tip");
  tip.style.left = "0px";
  tip.style.top = "0px";
  let x = clientX + 14, y = clientY + 18;
  const r = tip.getBoundingClientRect();
  if (x + r.width > innerWidth - 8) x = Math.max(8, clientX - r.width - 14);
  if (y + r.height > innerHeight - 8) y = Math.max(8, clientY - r.height - 12);
  tip.style.left = x + "px";
  tip.style.top = y + "px";
}
function hideTip() {
  if (pinned) return;
  tip.hidden = true;
  tip.replaceChildren();
  clearActive();
}
function closePinned() {
  pinned = null;
  tip.hidden = true;
  tip.replaceChildren();
  clearActive();
}
document.querySelectorAll("pre.src .chunk").forEach(ch => {
  ch.addEventListener("mouseenter", e => {
    if (e.target.closest(".step-link, .fn-link, .tok-c")) return;
    if (!pinned) showTip(ch, e.clientX, e.clientY);
  });
  ch.addEventListener("mousemove", e => {
    if (e.target.closest(".step-link, .fn-link, .tok-c")) { hideTip(); return; }
    if (!pinned) showTip(ch, e.clientX, e.clientY);
  });
  ch.addEventListener("mouseleave", hideTip);
  ch.addEventListener("focus", () => {
    if (!pinned) {
      const r = ch.getBoundingClientRect();
      showTip(ch, r.left + 8, r.bottom);
    }
  });
  ch.addEventListener("blur", hideTip);
  ch.addEventListener("click", e => {
    if (e.target.closest(".step-link, .fn-link, .tok-c")) return;
    if (ch.closest(".with-notes")) return;
    if (e.detail > 1) { closePinned(); return; }
    e.preventDefault();
    if (pinned === ch) { closePinned(); return; }
    pinned = ch;
    showTip(ch, e.clientX, e.clientY);
  });
  ch.addEventListener("keydown", e => {
    if (e.target.closest(".step-link, .fn-link")) return;
    if (ch.closest(".with-notes")) return;
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      if (pinned === ch) { closePinned(); return; }
      pinned = ch;
      const r = ch.getBoundingClientRect();
      showTip(ch, r.left + 8, r.bottom);
    }
  });
});
let activeId = null;
function clearIdHits() {
  document.querySelectorAll(".tok-id.id-hit").forEach(el => el.classList.remove("id-hit"));
  activeId = null;
}
document.addEventListener("dblclick", e => {
  const tok = e.target.closest(".tok-id");
  if (!tok) return;
  const row = tok.closest("article.row");
  const name = tok.dataset.id;
  if (!row || !name) return;
  const key = row.id + ":" + name;
  if (activeId === key) { clearIdHits(); return; }
  clearIdHits();
  activeId = key;
  row.querySelectorAll(".tok-id").forEach(el => {
    if (el.dataset.id === name) el.classList.add("id-hit");
  });
});
document.addEventListener("click", e => {
  if (activeId && !e.target.closest(".tok-id")) clearIdHits();
  if (callMenuAnchor && !e.target.closest("#call-menu")) closeCallMenu();
  if (defPopAnchor && !e.target.closest("#def-pop") && !e.target.closest(".fn-link")) closeDefPop();
});
document.addEventListener("keydown", e => {
  if (e.key === "Escape") {
    if (pinned) closePinned();
    if (activeId) clearIdHits();
    hidePeek();
    if (callMenuAnchor) closeCallMenu(true);
    if (defPopAnchor) closeDefPop(true);
  }
});
const peek = document.getElementById("peek");
let peekTimer = 0;
function cleanCodeText(el, maxLines) {
  const clone = el.cloneNode(true);
  clone.querySelectorAll(".step-link").forEach(a => a.remove());
  const lines = clone.textContent.replace(/\r\n?/g, "\n").split("\n");
  while (lines.length && !lines[0].trim()) lines.shift();
  while (lines.length && !lines[lines.length - 1].trim()) lines.pop();
  const indents = lines.filter(l => l.trim()).map(l => l.match(/^\s*/)[0].length);
  const pad = indents.length ? Math.min(...indents) : 0;
  const dedented = lines.map(l => l.slice(pad));
  return (dedented.length > maxLines ? dedented.slice(0, maxLines).concat("…") : dedented).join("\n");
}
function hidePeek() {
  clearTimeout(peekTimer);
  peekTimer = 0;
  peek.hidden = true;
  peek.replaceChildren();
}
function showPeek(data, clientX, clientY) {
  if (callMenuAnchor || defPopAnchor || !data || !data.items.length) return;
  peek.replaceChildren();
  data.items.forEach(it => {
    const block = document.createElement("div");
    block.className = "peek-item";
    const head = document.createElement("div");
    head.className = "peek-head";
    head.textContent = it.head;
    block.appendChild(head);
    if (it.file) {
      const file = document.createElement("div");
      file.className = "peek-file";
      file.textContent = it.file;
      block.appendChild(file);
    }
    const pre = document.createElement("pre");
    pre.textContent = it.code;
    block.appendChild(pre);
    peek.appendChild(block);
  });
  if (data.extra > 0) {
    const more = document.createElement("div");
    more.className = "peek-more";
    more.textContent = "+" + data.extra;
    peek.appendChild(more);
  }
  peek.hidden = false;
  peek.style.left = "0px";
  peek.style.top = "0px";
  let x = clientX + 14, y = clientY + 18;
  const r = peek.getBoundingClientRect();
  if (x + r.width > innerWidth - 8) x = Math.max(8, clientX - r.width - 14);
  if (y + r.height > innerHeight - 8) y = Math.max(8, clientY - r.height - 12);
  peek.style.left = x + "px";
  peek.style.top = y + "px";
}
function bindPeek(el, getData) {
  let px = 0, py = 0;
  el.addEventListener("mouseenter", e => {
    clearTimeout(peekTimer);
    px = e.clientX; py = e.clientY;
    peekTimer = setTimeout(() => showPeek(getData(), px, py), 160);
  });
  el.addEventListener("mousemove", e => { px = e.clientX; py = e.clientY; });
  el.addEventListener("mouseleave", hidePeek);
  el.addEventListener("click", hidePeek);
}
const callMenu = document.getElementById("call-menu");
let callMenuAnchor = null;
let jumpTimer = 0;
function closeCallMenu(restoreFocus) {
  const prev = callMenuAnchor;
  callMenuAnchor = null;
  callMenu.hidden = true;
  callMenu.replaceChildren();
  if (restoreFocus && prev) prev.focus({ preventScroll: true });
}
function jumpToChunk(ch) {
  showTab("tab-flow");
  ch.scrollIntoView({ behavior: "smooth", block: "center" });
  ch.focus({ preventScroll: true });
  hideTip();
  document.querySelectorAll(".chunk.jump-hit").forEach(el => el.classList.remove("jump-hit"));
  ch.classList.add("jump-hit");
  clearTimeout(jumpTimer);
  jumpTimer = setTimeout(() => ch.classList.remove("jump-hit"), 1400);
}
function callLineLabel(row, a, fallbackFile) {
  const code = row.querySelector("pre.src code");
  const startLine = parseInt(row.querySelector(".lnums")?.textContent || "", 10);
  if (!code || Number.isNaN(startLine)) return fallbackFile;
  const r = document.createRange();
  r.setStart(code, 0);
  r.setEndBefore(a);
  const lineNum = startLine + (r.toString().match(/\n/g) || []).length;
  const base = fallbackFile.replace(/\s+\d+–\d+$/, "");
  return (base || fallbackFile) + ":" + lineNum;
}
function callLineText(ch, a) {
  const r = document.createRange();
  r.setStart(ch, 0);
  r.setEndBefore(a);
  const off = (r.toString().match(/\n/g) || []).length;
  const clone = ch.cloneNode(true);
  clone.querySelectorAll(".step-link").forEach(el => el.remove());
  const lines = clone.textContent.replace(/\r\n?/g, "\n").split("\n");
  return (lines[off] || "").trim() || cleanCodeText(ch, 1).split("\n")[0] || "";
}
callMenu.addEventListener("focusout", e => {
  if (callMenuAnchor && e.relatedTarget && !callMenu.contains(e.relatedTarget) && e.relatedTarget !== callMenuAnchor) closeCallMenu();
});
function openCallMenu(anchor, all) {
  if (callMenuAnchor === anchor) { closeCallMenu(); return; }
  hidePeek();
  closeDefPop();
  callMenuAnchor = anchor;
  callMenu.replaceChildren();
  all.forEach(it => {
    const btn = document.createElement("button");
    btn.type = "button";
    const head = document.createElement("span");
    head.className = "cm-head";
    head.textContent = it.head;
    btn.appendChild(head);
    if (it.file) {
      const file = document.createElement("span");
      file.className = "cm-file";
      file.textContent = it.file;
      btn.appendChild(file);
    }
    const line = callLineText(it.ch, it.link);
    if (line) {
      const code = document.createElement("span");
      code.className = "cm-code";
      code.textContent = line;
      btn.appendChild(code);
    }
    btn.addEventListener("click", () => jumpToChunk(it.ch));
    callMenu.appendChild(btn);
  });
  callMenu.hidden = false;
  callMenu.style.left = "0px";
  callMenu.style.top = "0px";
  const ar = anchor.getBoundingClientRect();
  const mr = callMenu.getBoundingClientRect();
  let x = ar.left, y = ar.bottom + 4;
  if (x + mr.width > innerWidth - 8) x = Math.max(8, innerWidth - mr.width - 8);
  if (y + mr.height > innerHeight - 8) y = Math.max(8, ar.top - mr.height - 4);
  callMenu.style.left = x + "px";
  callMenu.style.top = y + "px";
  callMenu.querySelector("button")?.focus({ preventScroll: true });
}
function rowMeta(row) {
  const ord = row.querySelector(".ord")?.textContent || "";
  const brief = row.querySelector(".brief")?.textContent || "";
  const file = row.querySelector(".file")?.textContent || "";
  return { head: "#" + ord + " · " + brief, file };
}
const callersByTarget = new Map();
document.querySelectorAll('pre.src a.step-link[href^="#n"]').forEach(a => {
  const tid = a.getAttribute("href").slice(1);
  const row = a.closest("article.row");
  const ch = a.closest(".chunk");
  if (!row || !ch) return;
  let entry = callersByTarget.get(tid);
  if (!entry) { entry = { items: [], all: [], seen: new Set(), extra: 0 }; callersByTarget.set(tid, entry); }
  if (entry.seen.has(ch)) return;
  entry.seen.add(ch);
  const meta = rowMeta(row);
  const file = callLineLabel(row, a, meta.file);
  entry.all.push({ head: meta.head, file, ch, link: a });
  if (entry.items.length < 3) {
    entry.items.push({ head: meta.head, file, code: cleanCodeText(ch, 6) });
  } else {
    entry.extra += 1;
  }
});
document.querySelectorAll("article.row").forEach(row => {
  const callers = callersByTarget.get(row.id);
  const callEl = row.querySelector(".call");
  if (!callers || !callEl) return;
  callEl.classList.add("has-callers");
  callEl.tabIndex = 0;
  callEl.setAttribute("role", "button");
  bindPeek(callEl, () => callers);
  const activateCall = e => {
    e.stopPropagation();
    if (callers.all.length === 1) jumpToChunk(callers.all[0].ch);
    else openCallMenu(callEl, callers.all);
  };
  callEl.addEventListener("click", activateCall);
  callEl.addEventListener("keydown", e => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); activateCall(e); }
  });
});
// Build hover peek payload for a target step row.
function stepPeekData(tid) {
  const row = document.getElementById(tid);
  const code = row?.querySelector("pre.src code");
  return code ? { items: [{ ...rowMeta(row), code: cleanCodeText(code, 8) }], extra: 0 } : null;
}
const defPop = document.getElementById("def-pop");
let defPopAnchor = null;
// Close the interactive definition popover and optionally restore focus.
function closeDefPop(restoreFocus) {
  const prev = defPopAnchor;
  if (prev) prev.classList.remove("def-open");
  defPopAnchor = null;
  defPop.hidden = true;
  defPop.replaceChildren();
  if (restoreFocus && prev) prev.focus({ preventScroll: true });
}
// Scroll to a target step and briefly highlight its first chunk.
function jumpToStep(tid) {
  closeDefPop();
  hidePeek();
  closePinned();
  showTab("tab-flow");
  const row = document.getElementById(tid);
  if (!row) return;
  row.scrollIntoView({ behavior: "smooth", block: "start" });
  const firstChunk = row.querySelector(".chunk");
  if (firstChunk) {
    firstChunk.focus({ preventScroll: true });
    hideTip();
    document.querySelectorAll(".chunk.jump-hit").forEach(el => el.classList.remove("jump-hit"));
    firstChunk.classList.add("jump-hit");
    clearTimeout(jumpTimer);
    jumpTimer = setTimeout(() => firstChunk.classList.remove("jump-hit"), 1400);
  }
}
defPop.addEventListener("focusout", e => {
  if (defPopAnchor && e.relatedTarget && !defPop.contains(e.relatedTarget) && e.relatedTarget !== defPopAnchor) closeDefPop();
});
// Open a definition popover anchored to a clicked project-function identifier.
function openDefPop(anchor, tid, isBranch) {
  if (defPopAnchor === anchor) { closeDefPop(); return; }
  const row = document.getElementById(tid);
  const code = row?.querySelector("pre.src code");
  if (!row || !code) return;
  hidePeek();
  closePinned();
  closeCallMenu();
  closeDefPop();
  defPopAnchor = anchor;
  anchor.classList.add("def-open");
  defPop.replaceChildren();
  const meta = rowMeta(row);
  const bar = document.createElement("div");
  bar.className = "def-bar";
  const metaBox = document.createElement("div");
  metaBox.className = "def-meta";
  const head = document.createElement("div");
  head.className = "def-head";
  head.textContent = meta.head;
  metaBox.appendChild(head);
  if (meta.file) {
    const file = document.createElement("div");
    file.className = "def-file";
    file.textContent = meta.file;
    metaBox.appendChild(file);
  }
  bar.appendChild(metaBox);
  const jump = document.createElement("button");
  jump.type = "button";
  jump.className = isBranch ? "def-jump branch" : "def-jump";
  jump.textContent = "\u2192 " + (row.querySelector(".ord")?.textContent || tid.slice(1));
  jump.addEventListener("click", () => jumpToStep(tid));
  bar.appendChild(jump);
  defPop.appendChild(bar);
  const pre = document.createElement("pre");
  pre.textContent = cleanCodeText(code, 40);
  defPop.appendChild(pre);
  defPop.hidden = false;
  defPop.style.left = "0px";
  defPop.style.top = "0px";
  const ar = anchor.getBoundingClientRect();
  const pr = defPop.getBoundingClientRect();
  let x = ar.left, y = ar.bottom + 6;
  if (x + pr.width > innerWidth - 8) x = Math.max(8, innerWidth - pr.width - 8);
  if (y + pr.height > innerHeight - 8) y = Math.max(8, ar.top - pr.height - 6);
  defPop.style.left = x + "px";
  defPop.style.top = y + "px";
  jump.focus({ preventScroll: true });
}
// Extract candidate bare identifier names from a file-tree function label.
function fnCandidates(raw) {
  const clean = (raw || "").trim().replace(/\([^)]*\)$/, "").replace(/<[^>]*>/g, "");
  const parts = clean.split(/(?:\.|::|->|#|\s)+/).filter(Boolean);
  const out = [];
  if (parts.length) out.push(parts[parts.length - 1]);
  if (parts.length >= 2 && /^(?:__init__|constructor|new)$/i.test(parts[parts.length - 1])) {
    out.push(parts[parts.length - 2]);
  }
  return out;
}
// Find the closest unbound .tok-id before a .step-link matching the target function name.
function findCallToken(ch, a, candidates) {
  const toks = [...ch.querySelectorAll(".tok-id")].filter(
    t => !t.dataset.target && (t.compareDocumentPosition(a) & Node.DOCUMENT_POSITION_FOLLOWING)
  );
  if (candidates.length) {
    const want = new Set(candidates);
    for (let i = toks.length - 1; i >= 0; i--) {
      if (want.has(toks[i].dataset.id)) return toks[i];
    }
  }
  const prev = a.previousSibling;
  if (prev && prev.nodeType === 1) {
    const last = prev.lastElementChild;
    if (last && last.classList.contains("tok-id") && !last.dataset.target) {
      const tail = prev.textContent.slice(prev.textContent.lastIndexOf(last.textContent) + last.textContent.length);
      if (/^(?:\s*\(\s*\))?\s*$/.test(tail)) return last;
    }
  }
  return null;
}
const fnByStepId = new Map();
document.querySelectorAll('.ftree a[href^="#n"]').forEach(a => {
  const tid = a.getAttribute("href").slice(1);
  const label = a.parentElement?.firstChild?.textContent || "";
  if (tid && label && !fnByStepId.has(tid)) fnByStepId.set(tid, label);
});
document.querySelectorAll('pre.src a.step-link[href^="#n"]').forEach(a => {
  const tid = a.getAttribute("href").slice(1);
  const ch = a.closest(".chunk");
  if (!ch || !document.getElementById(tid)) return;
  const tok = findCallToken(ch, a, fnCandidates(fnByStepId.get(tid)));
  if (!tok) return;
  const isBranch = a.classList.contains("branch");
  tok.classList.add("fn-link");
  if (isBranch) tok.classList.add("branch");
  tok.dataset.target = tid;
  tok.tabIndex = 0;
  tok.setAttribute("role", "button");
  bindPeek(tok, () => stepPeekData(tid));
  tok.addEventListener("click", e => {
    e.stopPropagation();
    if (e.detail > 1) { closeDefPop(); return; }
    e.preventDefault();
    if (e.ctrlKey || e.metaKey) { jumpToStep(tid); return; }
    openDefPop(tok, tid, isBranch);
  });
  tok.addEventListener("keydown", e => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      e.stopPropagation();
      openDefPop(tok, tid, isBranch);
    }
  });
});
document.querySelectorAll('a.step-link[href^="#n"], .ftree a[href^="#n"], a.step-ref[href^="#n"]').forEach(a => {
  bindPeek(a, () => stepPeekData(a.getAttribute("href").slice(1)));
});
const toc = document.getElementById("toc");
// Own the option and the shared note lifecycle for the selected flow and its neighbors.
const flowNotes = {
  enabled: false,
  row: null,
  articles: [...document.querySelectorAll("article.row")],
  rows: new Set(),
  frame: 0,
  observer: null,
  // Coalesce scrolling, resizing, and font changes into one geometry update.
  schedule() {
    if (this.frame) return;
    this.frame = requestAnimationFrame(() => { this.frame = 0; this.layout(); });
  },
  // Keep the selected article and its immediate neighbors mounted without recreating retained notes.
  sync(row = this.row) {
    this.row = row;
    const index = this.articles.indexOf(row);
    const wanted = new Set(this.enabled && index >= 0 && !document.getElementById("tab-flow").hidden
      ? this.articles.slice(Math.max(0, index - 1), index + 2) : []);
    if (wanted.size === this.rows.size && [...wanted].every(article => this.rows.has(article))) {
      this.schedule();
      return;
    }
    closePinned();
    this.observer?.disconnect();
    this.rows.forEach(article => { if (!wanted.has(article)) this.unmount(article); });
    wanted.forEach(article => { if (!this.rows.has(article)) this.mount(article); });
    this.rows = wanted;
    if (wanted.size && typeof ResizeObserver !== "undefined") {
      this.observer ||= new ResizeObserver(() => this.schedule());
      wanted.forEach(article => this.observer.observe(article.querySelector(".code-diagram")));
    }
    this.schedule();
  },
  // Remove only notes leaving the preview window, preserving source and keyboard targets.
  unmount(row) {
    row.querySelectorAll(".chunk").forEach(ch => ch.removeAttribute("aria-describedby"));
    row.querySelector(".flow-notes")?.remove();
    row.querySelector(".note-wires")?.remove();
    const diagram = row.querySelector(".code-diagram");
    diagram.classList.remove("with-notes", "has-cards");
    diagram.style.removeProperty("--flow-code-width");
  },
  // Build each article's explanations outside code to preserve citations and unique associations.
  mount(row) {
    const diagram = row.querySelector(".code-diagram");
    const notes = document.createElement("aside");
    notes.className = "flow-notes";
    row.querySelectorAll("pre.src .chunk").forEach((ch, i) => {
      const note = document.createElement("div");
      note.className = "flow-note";
      note.id = row.id + "-note-" + i;
      const arrow = document.createElement("span");
      arrow.className = "note-arrow";
      arrow.textContent = "←";
      arrow.setAttribute("aria-hidden", "true");
      note.appendChild(arrow);
      const text = document.createElement("span");
      text.className = "note-text";
      text.textContent = ch.dataset.tip || "";
      note.appendChild(text);
      note.title = [ch.dataset.tip, ch.dataset.src].filter(Boolean).join("\n");
      if (ch.dataset.src) {
        const src = document.createElement("span");
        src.className = "note-src";
        src.textContent = ch.dataset.src;
        note.appendChild(src);
      }
      ch.setAttribute("aria-describedby", note.id);
      notes.appendChild(note);
    });
    diagram.classList.add("with-notes");
    diagram.appendChild(notes);
    const wires = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    wires.classList.add("note-wires");
    wires.setAttribute("aria-hidden", "true");
    diagram.appendChild(wires);
  },
  // Fit complete one-line explanations after visible source, sharing slots on the same line.
  inlinePositions(items, width) {
    const positions = new Map(), ends = new Map();
    items.forEach(item => {
      const line = Math.round(item.sy);
      const left = Math.max(item.lineRight + 12, (ends.get(line) || 0) + 12);
      if (left + item.width > width - 14) return;
      positions.set(item, left);
      ends.set(line, left + item.width);
    });
    return positions;
  },
  // Update the same layout policy for every mounted article after shared geometry changes.
  layout() {
    this.rows.forEach(row => this.layoutRow(row));
  },
  // Prefer gray inline notes, reserving centered cards and arrows only for overflow.
  layoutRow(row) {
    const diagram = row.querySelector(".with-notes");
    if (!diagram || document.getElementById("tab-flow").hidden) return;
    const preElement = diagram.querySelector("pre.src");
    let pre = preElement.getBoundingClientRect();
    const notes = diagram.querySelector(".flow-notes");
    const wires = diagram.querySelector(".note-wires");
    const markerId = row.id + "-note-arrow";
    // Only fixed markup enters innerHTML; all explanation text uses textContent.
    wires.innerHTML = '<defs><marker id="' + markerId + '" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6 Z"/></marker></defs>';
    const sourceRange = document.createRange();
    sourceRange.selectNodeContents(preElement.querySelector("code"));
    const sourceRects = [...sourceRange.getClientRects()].filter(rect => rect.width > 0);
    const scrollLeft = preElement.scrollLeft;
    const items = [...row.querySelectorAll("pre.src .chunk")].map((ch, i) => {
      let anchor = ch.getBoundingClientRect();
      for (const text of sourceTextNodes(ch)) {
        const offset = text.textContent.search(/\S\s*$/);
        if (offset < 0) continue;
        const range = document.createRange();
        range.setStart(text, offset);
        range.setEnd(text, offset + 1);
        anchor = range.getBoundingClientRect();
      }
      const note = notes.children[i];
      note.classList.add("inline-note");
      note.querySelector(".note-text").textContent = (ch.dataset.tip || "").replace(/\s+/g, " ").trim();
      const center = anchor.top + anchor.height / 2;
      // Include trailing source comments, call badges, and other chunks when locating free space.
      const lineRight = Math.max(anchor.right, ...sourceRects.filter(rect => rect.top <= center && rect.bottom >= center).map(rect => rect.right));
      return { ch, note, width: note.getBoundingClientRect().width,
        sourceEnd: anchor.right - pre.left + scrollLeft,
        lineRight: lineRight - pre.left + scrollLeft, sy: center - pre.top };
    });
    const fullWidth = diagram.clientWidth;
    const hasCards = this.inlinePositions(items, fullWidth).size < items.length;
    diagram.classList.toggle("has-cards", hasCards);
    if (hasCards) {
      const cap = Math.max(280, Math.min(900, fullWidth * 0.6, fullWidth - 348));
      const inline = this.inlinePositions(items, cap);
      // Grow a tight code column only as far as the source and eligible inline notes need.
      const sourceWidth = Math.max(280, ...sourceRects.map(rect => rect.right - pre.left + scrollLeft + 14));
      const width = Math.max(Math.min(cap, sourceWidth), ...[...inline].map(([item, left]) => left + item.width + 14));
      diagram.style.setProperty("--flow-code-width", width + "px");
    } else diagram.style.removeProperty("--flow-code-width");
    pre = preElement.getBoundingClientRect();
    const box = diagram.getBoundingClientRect();
    const notesLeft = notes.getBoundingClientRect().left;
    const nx = notesLeft - box.left;
    const inline = this.inlinePositions(items, pre.width);
    const cards = items.filter(item => !inline.has(item));
    cards.forEach(item => {
      item.note.classList.remove("inline-note");
      item.note.style.left = "0px";
      item.note.style.clipPath = "";
      item.note.querySelector(".note-text").textContent = item.ch.dataset.tip || "";
      item.height = item.note.getBoundingClientRect().height;
    });
    let remaining = cards.reduce((sum, item) => sum + item.height, 0) + Math.max(0, cards.length - 1) * 10;
    const height = Math.max(pre.height, remaining);
    const codeOffset = (height - pre.height) / 2;
    notes.style.height = height + "px";
    let bottom = 0;
    inline.forEach((left, item) => {
      const x = pre.left + left - preElement.scrollLeft;
      item.note.style.left = x - notesLeft + "px";
      item.note.style.top = item.sy + codeOffset - 10 + "px";
      // Inline explanations scroll with code and are clipped to its viewport without changing citations.
      const clipLeft = Math.max(0, pre.left + 14 - x);
      const clipRight = Math.max(0, x + item.width - pre.right + 14);
      item.note.style.clipPath = `inset(0px ${clipRight}px 0px ${clipLeft}px)`;
    });
    cards.forEach((item, i) => {
      const { note, height: noteHeight } = item;
      const end = pre.left + item.sourceEnd - preElement.scrollLeft;
      // Hidden source ends attach to the right viewport edge, never across visible code.
      const sx = (end < pre.left || end >= pre.right - 12 ? pre.right - 4 : end + 8) - box.left;
      const sy = item.sy + codeOffset;
      // Reserve space for later cards so centering cannot push them out of the column.
      const top = Math.min(Math.max(0, sy - noteHeight / 2, bottom), height - remaining);
      note.style.top = top + "px";
      bottom = top + noteHeight + 10;
      remaining -= noteHeight + 10;
      const ny = top + noteHeight / 2;
      const path = document.createElementNS(wires.namespaceURI, "path");
      // Route through the gutter so displaced notes still point back to their source.
      const lane = nx - 12 - 24 * (i + 1) / (cards.length + 1);
      path.setAttribute("d", `M${nx},${ny} H${lane} V${sy} H${sx}`);
      path.setAttribute("marker-end", "url(#" + markerId + ")");
      wires.appendChild(path);
    });
  },
  // Keep the accessible button state and the mounted diagram in one write path.
  toggle() {
    this.enabled = !this.enabled;
    document.getElementById("notes-btn").setAttribute("aria-pressed", String(this.enabled));
    this.sync(this.row || document.getElementById(current));
  }
};
document.getElementById("notes-btn").addEventListener("click", () => flowNotes.toggle());
document.querySelectorAll("article.row").forEach(row => {
  row.addEventListener("pointerdown", () => mark(row.id));
  row.addEventListener("focusin", () => mark(row.id));
  row.querySelector("pre.src").addEventListener("scroll", () => flowNotes.schedule(), { passive: true });
});
document.fonts?.ready.then(() => flowNotes.schedule());
document.getElementById("toc-btn").addEventListener("click", () => toc.showModal());
const tabs = [...document.querySelectorAll(".tabs .tab")];
const tabScroll = new Map();
// Switch panels and synchronize transient popups and persistent flow notes.
function showTab(panelId) {
  const previous = tabs.find(btn => btn.getAttribute("aria-selected") === "true")?.getAttribute("aria-controls");
  if (previous !== panelId) tabScroll.set(previous, scrollY);
  closePinned();
  hidePeek();
  closeCallMenu();
  closeDefPop();
  tabs.forEach(btn => {
    const active = btn.getAttribute("aria-controls") === panelId;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-selected", active ? "true" : "false");
    const panel = document.getElementById(btn.getAttribute("aria-controls"));
    if (panel) panel.hidden = !active;
  });
  // Restore the reading position when moving between the overview and detailed code.
  if (previous !== panelId) window.scrollTo(0, tabScroll.get(panelId) || 0);
  if (panelId === "tab-flow") pick();
  else flowNotes.sync(null);
}
tabs.forEach(btn => btn.addEventListener("click", () => showTab(btn.getAttribute("aria-controls"))));
document.querySelectorAll("#toc a").forEach(a => a.addEventListener("click", () => {
  toc.close();
  showTab("tab-flow");
}));
document.querySelectorAll(".step-ref").forEach(a => a.addEventListener("click", () => showTab("tab-flow")));
document.querySelectorAll(".shallow-jump").forEach(a => a.addEventListener("click", e => {
  e.preventDefault();
  jumpToStep(a.getAttribute("href").slice(1));
}));
const byId = new Map();
document.querySelectorAll(".ftree a").forEach(a => {
  const id = a.getAttribute("href").slice(1);
  if (!byId.has(id)) byId.set(id, []);
  byId.get(id).push(a);
});
let current = "";
// Share the selected article between the file tree and the flow-note owner.
function mark(id) {
  if (!id) return;
  flowNotes.sync(document.getElementById(id));
  if (id === current) return;
  current = id;
  document.querySelectorAll(".ftree a.here, .ftree li.here").forEach(el => el.classList.remove("here"));
  const map = document.getElementById("map");
  (byId.get(id) || []).forEach(a => {
    a.classList.add("here");
    a.parentElement.classList.add("here");
    const top = a.getBoundingClientRect().top - map.getBoundingClientRect().top + map.scrollTop - map.clientHeight / 2;
    map.scrollTo({ top: Math.max(0, top) });
  });
}
// Select the reading-line article while preserving a visible keyboard target.
function pick() {
  if (document.getElementById("tab-flow").hidden) return;
  const articles = document.querySelectorAll("article.row");
  let best = articles[0];
  articles.forEach(el => { if (el.getBoundingClientRect().top <= 150) best = el; });
  // Keep a visible keyboard target selected while note expansion triggers scrolling.
  const focused = document.activeElement.closest("article.row");
  if (flowNotes.enabled && focused) {
    const rect = document.activeElement.getBoundingClientRect();
    if (rect.bottom > 0 && rect.top < innerHeight) best = focused;
  }
  if (best) mark(best.id);
}
let ticking = false;
window.addEventListener("scroll", () => {
  hidePeek();
  closeCallMenu();
  closeDefPop();
  if (ticking) return;
  ticking = true;
  requestAnimationFrame(() => { pick(); ticking = false; });
}, { passive: true });
window.addEventListener("resize", pick);
pick();"""


def render_page(spec: dict, root: Path) -> tuple[str, list[str]]:
    """Assemble the complete standalone HTML document from a trace spec."""
    lang = html.escape(spec.get("lang", "en"), quote=True)
    title = html.escape(spec["title"])
    subtitle = html.escape(spec.get("subtitle", ""))
    labels = spec.get("labels") or {}
    shallow = spec.get("scope") == "all"
    toc_label = html.escape(labels.get("toc", "Contents"))
    close_label = html.escape(labels.get("close", "Close"))
    tab_flow_label = html.escape(labels.get("tabFlow", "Detailed flow" if shallow else "Flow"))
    tab_shallow_label = html.escape(labels.get("tabShallow", "Shallow flow"))
    tab_summary_label = html.escape(labels.get("tabSummary", "Libraries & Algorithms"))
    libraries_label = html.escape(labels.get("libraries", "Libraries"))
    algorithms_label = html.escape(labels.get("algorithms", "Algorithms"))
    empty_label = html.escape(labels.get("empty", "None"))
    notes_label = html.escape(labels.get("flowNotes", "Flow notes"))

    sections = spec.get("sections") or []
    section_titles = {s["id"]: s["title"] for s in sections}
    steps = spec.get("steps") or []
    unconnected = spec.get("unconnected") or []
    if not steps and not unconnected:
        raise ValueError("spec must include at least one step or unconnected file")

    branch_ids = {int(st["id"]) for st in steps if st.get("branch")}

    if sections:
        toc_links = "".join(
            f'<a href="#{html.escape(s["id"], quote=True)}">{html.escape(s["title"])}</a>'
            for s in sections
        )
    else:
        toc_links = "".join(
            f'<a href="#n{int(st["id"])}">{int(st["id"])}. {html.escape(st["function"])}</a>'
            for st in steps
        )

    tree_html = build_file_tree(steps, unconnected, branch_ids)
    line_cache: dict[str, list[str]] = {}
    main_parts: list[str] = []
    expected_excerpts: list[str] = []
    emitted_sections: set[str] = set()

    for step in steps:
        sec_id = step.get("section")
        if sec_id and sec_id in section_titles and sec_id not in emitted_sections:
            emitted_sections.add(sec_id)
            main_parts.append(
                f'<h2 id="{html.escape(sec_id, quote=True)}">{html.escape(section_titles[sec_id])}</h2>'
            )
        lines = read_source_lines(root, step["file"], line_cache)
        chunks_html, expected = render_chunks(step, lines, branch_ids)
        expected_excerpts.append(expected)
        sid = int(step["id"])
        row_cls = "row branch" if sid in branch_ids else "row"
        file_rel = step["file"].replace("\\", "/")
        code_lang = re.sub(r"[^A-Za-z0-9_+-]", "", step.get("language", "text")) or "text"
        lnums = "\n".join(str(n) for n in range(int(step["start"]), int(step["end"]) + 1))
        main_parts.append(
            f'<article class="{row_cls}" id="n{sid}">'
            f'<div class="meta">'
            f'<span class="ord">{sid}</span>'
            f'<span class="brief">{html.escape(step["brief"])}</span>'
            f'<span class="call">{html.escape(step["caller"])}</span>'
            f'</div>'
            f'<p class="summary">{html.escape(step["summary"])}</p>'
            f'<div class="file">{html.escape(file_rel)} {int(step["start"])}–{int(step["end"])}</div>'
            f'<div class="code-frame"><div class="code-diagram">'
            f'<pre class="src"><span class="lnums" aria-hidden="true">{lnums}</span>'
            f'<code class="language-{code_lang}">{chunks_html}</code></pre></div></div>'
            f'</article>'
        )

    libraries_html = render_summary_list(spec.get("libraries") or [], "role", empty_label, branch_ids)
    algorithms_html = render_summary_list(spec.get("algorithms") or [], "summary", empty_label, branch_ids)
    shallow_html = render_shallow_flow(spec, labels, empty_label) if shallow else ""
    shallow_tab = (
        f'<button class="tab active" id="btn-shallow" type="button" role="tab" aria-selected="true" aria-controls="tab-shallow">{tab_shallow_label}</button>'
        if shallow else ""
    )
    shallow_panel = (
        f'<section class="shallow-panel" id="tab-shallow" role="tabpanel" aria-labelledby="btn-shallow">{shallow_html}</section>'
        if shallow else ""
    )
    flow_active = "" if shallow else " active"
    flow_selected = "false" if shallow else "true"
    flow_hidden = " hidden" if shallow else ""

    doc = (
        f'<!DOCTYPE html>\n<html lang="{lang}">\n<head>\n'
        f'<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>{title}</title>\n<style>\n{CSS}\n</style>\n</head>\n<body>\n'
        f'<header><div><h1>{title}</h1><p>{subtitle}</p></div>'
        f'<div class="header-actions"><button id="notes-btn" type="button" aria-pressed="false">{notes_label}</button>'
        f'<button id="toc-btn" type="button">{toc_label}</button></div></header>\n'
        f'<nav class="tabs" role="tablist">'
        f'{shallow_tab}'
        f'<button class="tab{flow_active}" id="btn-flow" type="button" role="tab" aria-selected="{flow_selected}" aria-controls="tab-flow">{tab_flow_label}</button>'
        f'<button class="tab" id="btn-summary" type="button" role="tab" aria-selected="false" aria-controls="tab-summary">{tab_summary_label}</button>'
        f'</nav>\n'
        f'<dialog id="toc"><h2>{toc_label}</h2>{toc_links}'
        f'<form method="dialog"><button type="submit">{close_label}</button></form></dialog>\n'
        f'{shallow_panel}'
        f'<div class="layout" id="tab-flow" role="tabpanel" aria-labelledby="btn-flow"{flow_hidden}>'
        f'<aside class="map" id="map"><ul class="ftree">{tree_html}</ul></aside>'
        f'<main>{"".join(main_parts)}</main></div>\n'
        f'<section class="summary-panel" id="tab-summary" role="tabpanel" aria-labelledby="btn-summary" hidden>'
        f'<div class="summary-grid">'
        f'<section class="summary-card"><h2>{libraries_label}</h2>{libraries_html}</section>'
        f'<section class="summary-card"><h2>{algorithms_label}</h2>{algorithms_html}</section>'
        f'</div></section>\n'
        f'<div id="tip" hidden></div>\n'
        f'<div id="peek" hidden></div>\n'
        f'<div id="call-menu" hidden></div>\n'
        f'<div id="def-pop" hidden></div>\n'
        f'<script>\n{JS}\n</script>\n</body>\n</html>\n'
    )
    return doc, expected_excerpts


def main() -> int:
    """CLI entrypoint: read JSON spec, render HTML, verify citations, and write output."""
    ap = argparse.ArgumentParser(description="Render an unvibe HTML walkthrough from a JSON spec.")
    ap.add_argument("spec", help="Path to the JSON trace spec file")
    ap.add_argument("--root", default=".", help="Project root directory for resolving source files")
    ap.add_argument("--out", help="Exact output HTML file path")
    ap.add_argument("--out-dir", default=".docs", help="Output directory when --out is omitted")
    ap.add_argument("--entry", default="entry", help="Entry label used in the default filename")
    args = ap.parse_args()

    root_path = Path(args.root)
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8-sig"))
    if args.entry == "all":
        spec.setdefault("scope", "all")
    html_doc, expected = render_page(spec, root_path)
    verify_html(html_doc, expected)
    out_path = resolve_output_path(root_path, args.out, args.out_dir, args.entry)
    with out_path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(html_doc)
    print(out_path.as_posix())
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
