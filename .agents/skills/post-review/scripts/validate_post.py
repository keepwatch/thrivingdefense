#!/usr/bin/env python3
"""
Validate a Thriving Defense Markdown post before publication:
  - Resolve bare filename or path inside the vault
  - Inspect frontmatter (title, description length, draft, promoted, tags, template vars)
  - Detect placeholder elements (<...>, XXX/YYYY/ZZZZ/AAAA, TODO/TBD/FIXME, {{...}}, empty footnotes)
  - Validate internal links (Obsidian wikilinks, embeds, Markdown relative links, #anchors, draft targets)
  - Validate footnote references and definitions
  - Validate external HTTP(S) URLs concurrently (distinguishing broken vs bot-blocked)
  - Optionally list all vault pages (filename, path, aliases, draft/stub status) for link suggestions
"""

from __future__ import annotations

import argparse
import concurrent.futures
import difflib
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

IGNORED_DIRS = {
    "templates",
    ".codex",
    ".claude",
    ".agents",
    ".agent",
    ".gemini",
    ".obsidian",
    "private",
    ".trash",
    "node_modules",
    ".git",
}

IGNORED_MD_NAMES = {"AGENTS.md", "CLAUDE.md", "GEMINI.md"}

HTML_TAGS = {
    "a", "abbr", "article", "aside", "audio", "b", "blockquote", "br", "button",
    "caption", "cite", "code", "col", "colgroup", "dd", "del", "details", "dfn",
    "div", "dl", "dt", "em", "figcaption", "figure", "footer", "h1", "h2", "h3",
    "h4", "h5", "h6", "header", "hr", "i", "iframe", "img", "input", "ins",
    "kbd", "label", "li", "main", "mark", "nav", "ol", "p", "path", "picture",
    "pre", "q", "rp", "rt", "ruby", "s", "samp", "script", "section", "small",
    "source", "span", "strong", "style", "sub", "summary", "sup", "svg",
    "table", "tbody", "td", "tfoot", "th", "thead", "time", "tr", "u", "ul",
    "var", "video", "wbr",
}

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


def sluggify(value: str) -> str:
    """Match Quartz quartz/util/path.ts sluggify()."""
    parts = value.split("/")
    out = []
    for seg in parts:
        seg = re.sub(r"\s", "-", seg)
        seg = seg.replace("&", "-and-")
        seg = seg.replace("%", "-percent")
        seg = seg.replace("?", "")
        seg = seg.replace("#", "")
        out.append(seg)
    return "/".join(out).rstrip("/")


def github_slug_anchor(heading: str) -> str:
    """Approximate github-slugger anchor generation used by Quartz."""
    text = heading.strip()
    # Strip inline markdown formatting/links in headings
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[\[(?:[^|\]]+\|)?([^\]]+)\]\]", r"\1", text)
    text = re.sub(r"[`*_~==]", "", text)
    text = text.lower()
    # Keep word chars, spaces, and hyphens; drop punctuation
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"\s", "-", text)
    return text


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str, int]:
    """
    Parse YAML frontmatter without external dependencies.
    Returns (frontmatter_dict, body_text, body_start_line_1based).
    """
    m = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.DOTALL)
    if not m:
        return {}, text, 1

    raw_fm = m.group(1)
    body = text[m.end():]
    body_start_line = text[: m.end()].count("\n") + 1

    data: dict[str, Any] = {}
    current_key: str | None = None

    for line in raw_fm.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        # YAML list item under current_key
        list_m = re.match(r"^\s*-\s+(.*)$", line)
        if list_m and current_key is not None:
            item = _unquote(list_m.group(1).strip())
            if not isinstance(data.get(current_key), list):
                data[current_key] = []
            data[current_key].append(item)
            continue

        kv_m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if kv_m:
            key = kv_m.group(1).strip()
            val = kv_m.group(2).strip()
            current_key = key

            if val == "":
                data[key] = None
            elif val.startswith("[") and val.endswith("]"):
                inner = val[1:-1].strip()
                if not inner:
                    data[key] = []
                else:
                    data[key] = [_unquote(x.strip()) for x in inner.split(",") if x.strip()]
            elif val.lower() == "true":
                data[key] = True
            elif val.lower() == "false":
                data[key] = False
            else:
                data[key] = _unquote(val)

    return data, body, body_start_line


def _unquote(val: str) -> str:
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        return val[1:-1]
    return val


def extract_headings(body: str) -> tuple[list[str], set[str]]:
    """Return (raw_headings, set_of_slug_anchors) ignoring fenced code blocks."""
    raw_headings: list[str] = []
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    in_fence = False
    fence_char = ""

    for line in body.splitlines():
        fence_m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence_m:
            ch = fence_m.group(1)[0]
            if not in_fence:
                in_fence = True
                fence_char = ch
            elif ch == fence_char:
                in_fence = False
            continue
        if in_fence:
            continue

        h_m = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        if h_m:
            heading = h_m.group(1).strip()
            raw_headings.append(heading)
            base = github_slug_anchor(heading)
            idx = counts.get(base, 0)
            counts[base] = idx + 1
            slug = base if idx == 0 else f"{base}-{idx}"
            anchors.add(slug)
            anchors.add(heading.lower())

    return raw_headings, anchors


@dataclass
class VaultPage:
    abs_path: Path
    rel_path: str  # POSIX relative to content/
    stem: str
    slug: str
    stem_slug: str
    title: str
    aliases: list[str] = field(default_factory=list)
    draft: bool = False
    is_stub: bool = False
    tags: list[str] = field(default_factory=list)
    headings_raw: list[str] = field(default_factory=list)
    anchors: set[str] = field(default_factory=set)


@dataclass
class VaultIndex:
    content_root: Path
    pages: list[VaultPage] = field(default_factory=list)
    assets: dict[str, list[str]] = field(default_factory=dict)  # lower basename -> [rel_path]
    asset_rels: set[str] = field(default_factory=set)


def build_vault_index(content_root: Path) -> VaultIndex:
    index = VaultIndex(content_root=content_root)

    for root, dirs, files in os.walk(content_root):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS and not d.startswith(".")]
        root_path = Path(root)

        for fname in sorted(files):
            fpath = root_path / fname
            rel_posix = fpath.relative_to(content_root).as_posix()

            if fname.endswith(".md"):
                if fname in IGNORED_MD_NAMES:
                    continue
                try:
                    raw = fpath.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue

                fm, body, _ = parse_frontmatter(raw)
                stem = fpath.stem
                rel_no_ext = rel_posix[:-3]
                tags_val = fm.get("tags") or []
                if isinstance(tags_val, str):
                    tags_val = [tags_val]
                aliases_val = fm.get("aliases") or []
                if isinstance(aliases_val, str):
                    aliases_val = [aliases_val]

                headings_raw, anchors = extract_headings(body)
                page = VaultPage(
                    abs_path=fpath,
                    rel_path=rel_posix,
                    stem=stem,
                    slug=sluggify(rel_no_ext),
                    stem_slug=sluggify(stem),
                    title=str(fm.get("title") or stem),
                    aliases=[str(a) for a in aliases_val if a],
                    draft=fm.get("draft") is True,
                    is_stub="type/stub" in tags_val,
                    tags=[str(t) for t in tags_val],
                    headings_raw=headings_raw,
                    anchors=anchors,
                )
                index.pages.append(page)
            else:
                index.asset_rels.add(rel_posix)
                index.assets.setdefault(fname.lower(), []).append(rel_posix)

    return index


def resolve_post_argument(arg: str, repo_root: Path, content_root: Path) -> tuple[Path | None, list[Path]]:
    candidate = Path(arg)
    if candidate.is_file():
        return candidate.resolve(), []

    rel_from_repo = repo_root / arg
    if rel_from_repo.is_file():
        return rel_from_repo.resolve(), []

    rel_from_content = content_root / arg
    if rel_from_content.is_file():
        return rel_from_content.resolve(), []

    if not arg.lower().endswith(".md"):
        for base in (repo_root, content_root):
            with_ext = base / f"{arg}.md"
            if with_ext.is_file():
                return with_ext.resolve(), []

    # Search by bare filename under content/
    target_name = arg if arg.lower().endswith(".md") else f"{arg}.md"
    target_lower = target_name.lower()
    matches: list[Path] = []
    for root, dirs, files in os.walk(content_root):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS and not d.startswith(".")]
        for fname in files:
            if fname.lower() == target_lower:
                matches.append((Path(root) / fname).resolve())

    if len(matches) == 1:
        return matches[0], []
    return None, matches


def strip_inline_code(line: str) -> str:
    """Replace inline code spans with spaces of equal length to preserve indices."""
    def _blank(m: re.Match[str]) -> str:
        return " " * len(m.group(0))

    return re.sub(r"(`+)(?:(?!\1).)*?\1", _blank, line)


def iter_non_code_lines(body: str, start_line: int):
    """Yield (line_number, original_line, code_stripped_line) skipping fenced code blocks."""
    in_fence = False
    fence_char = ""
    for offset, line in enumerate(body.splitlines()):
        lineno = start_line + offset
        fence_m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence_m:
            ch = fence_m.group(1)[0]
            if not in_fence:
                in_fence = True
                fence_char = ch
            elif ch == fence_char:
                in_fence = False
            continue
        if in_fence:
            continue
        yield lineno, line, strip_inline_code(line)


def is_html_or_autolink(angle_expr: str) -> bool:
    inner = angle_expr[1:-1].strip()
    if not inner:
        return False
    # HTML comment
    if inner.startswith("!--") and inner.endswith("--"):
        return True
    # Autolink URL or email
    if re.match(r"^(?:https?|mailto|ftp)://\S+$", inner, re.IGNORECASE):
        return True
    if re.match(r"^mailto:\S+$", inner, re.IGNORECASE):
        return True
    if re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", inner):
        return True
    # Standard HTML/SVG tag
    tag_m = re.match(r"^/?([A-Za-z][A-Za-z0-9]*)(?:\s[^<>]*)?/?$", inner)
    if tag_m and tag_m.group(1).lower() in HTML_TAGS:
        return True
    return False


def snippet_around(line: str, needle: str, radius: int = 60) -> str:
    stripped = line.strip()
    if len(stripped) <= radius * 2 + len(needle):
        return stripped
    idx = stripped.find(needle)
    if idx == -1:
        return stripped[: radius * 2] + "..."
    start = max(0, idx - radius)
    end = min(len(stripped), idx + len(needle) + radius)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(stripped) else ""
    return f"{prefix}{stripped[start:end]}{suffix}"


def detect_placeholders(raw_text: str, fm: dict[str, Any], body: str, body_start_line: int) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    seen: set[tuple[int, str]] = set()

    def add(lineno: int, kind: str, match_text: str, line_context: str) -> None:
        key = (lineno, match_text)
        if key in seen:
            return
        seen.add(key)
        findings.append({
            "line": lineno,
            "kind": kind,
            "match": match_text,
            "context": snippet_around(line_context, match_text),
        })

    # 1. Check frontmatter for unexpanded Obsidian template variables or placeholder values
    fm_lines = raw_text.splitlines()[: max(0, body_start_line - 1)]
    for idx, line in enumerate(fm_lines, start=1):
        for m in re.finditer(r"\{\{[^}]+\}\}", line):
            add(idx, "template_variable", m.group(0), line)
        for m in re.finditer(r"\b(?:XXX+|TBD|TODO|FIXME)\b", line):
            add(idx, "frontmatter_placeholder", m.group(0), line)

    # 2. Scan body outside code blocks & inline code
    body_lines = body.splitlines()
    for lineno, orig_line, clean_line in iter_non_code_lines(body, body_start_line):
        # Template vars {{...}}
        for m in re.finditer(r"\{\{[^}]+\}\}", clean_line):
            add(lineno, "template_variable", m.group(0), orig_line)

        # Closed angle-bracket placeholders <...>
        consumed_ranges: list[tuple[int, int]] = []
        for m in re.finditer(r"<(?![\s=0-9])[^<>\n]+>", clean_line):
            expr = m.group(0)
            if is_html_or_autolink(expr):
                continue
            consumed_ranges.append((m.start(), m.end()))
            add(lineno, "angle_bracket", expr, orig_line)

        # Unclosed angle-bracket placeholders like (<link to scenarios in platform overview>
        masked = list(clean_line)
        for start, end in consumed_ranges:
            for i in range(start, end):
                masked[i] = " "
        masked_line = "".join(masked)
        for m in re.finditer(r"<([A-Za-z][A-Za-z0-9 _'\"/?:.\-]{2,})(?=\)|$)", masked_line):
            expr = m.group(0)
            # Ignore if clearly a valid HTML tag fragment or comparison
            if not re.match(r"^</?[A-Za-z]+\s*$", expr):
                add(lineno, "unclosed_angle_bracket", expr, orig_line)

        # Repeated placeholder letters: XXX+, YYYY+, ZZZZ+, AAAA+
        for m in re.finditer(r"\b(?:[Xx]{3,}|Y{4,}|Z{4,}|A{4,})\b", clean_line):
            add(lineno, "repeated_chars", m.group(0), orig_line)

        # Repeated question marks ???
        for m in re.finditer(r"\?{3,}", clean_line):
            add(lineno, "question_marks", m.group(0), orig_line)

        # Explicit draft markers
        for m in re.finditer(
            r"\[(?:TODO|TBD|FIXME|PLACEHOLDER|LINK|INSERT[^\]]*)\]",
            clean_line,
            re.IGNORECASE,
        ):
            add(lineno, "bracket_marker", m.group(0), orig_line)

        for m in re.finditer(r"\b(?:TODO|TBD|FIXME|TK)\b", clean_line):
            add(lineno, "draft_marker", m.group(0), orig_line)

        # Empty footnote definitions (accounting for multi-line indented footnotes)
        fn_m = re.match(r"^\[\^([^\]]+)\]:\s*(.*)$", clean_line)
        if fn_m:
            fn_body = fn_m.group(2).strip()
            if not fn_body:
                next_idx = (lineno - body_start_line) + 1
                has_indented_body = (
                    next_idx < len(body_lines)
                    and bool(re.match(r"^(?: {2,}|\t)\S", body_lines[next_idx]))
                )
                if not has_indented_body:
                    add(lineno, "empty_footnote", fn_m.group(0), orig_line)

    findings.sort(key=lambda item: (item["line"], item["match"]))
    return findings


def check_footnotes(body: str, body_start_line: int) -> dict[str, Any]:
    refs: dict[str, list[int]] = {}
    defs: dict[str, int] = {}

    for lineno, _, clean_line in iter_non_code_lines(body, body_start_line):
        def_m = re.match(r"^\[\^([^\]]+)\]:", clean_line)
        if def_m:
            defs[def_m.group(1)] = lineno
            # Still check rest of definition line for nested refs, skipping leading def token
            search_line = clean_line[def_m.end():]
        else:
            search_line = clean_line

        for m in re.finditer(r"\[\^([^\]]+)\](?!:)", search_line):
            refs.setdefault(m.group(1), []).append(lineno)

    undefined = [
        {"id": fn_id, "lines": lines}
        for fn_id, lines in sorted(refs.items())
        if fn_id not in defs
    ]
    unused = [
        {"id": fn_id, "line": lineno}
        for fn_id, lineno in sorted(defs.items())
        if fn_id not in refs
    ]
    return {"undefined_refs": undefined, "unused_defs": unused}


def resolve_internal_target(
    raw_target: str,
    current_page: VaultPage | None,
    current_anchors: set[str],
    index: VaultIndex,
) -> dict[str, Any]:
    """Resolve an Obsidian wikilink or relative internal link against the vault."""
    target = urllib.parse.unquote(raw_target.strip())
    anchor = ""
    if "#" in target:
        target, anchor = target.split("#", 1)
        target = target.strip()
        anchor = anchor.strip()

    # Same-page heading anchor
    if target == "":
        if not anchor:
            return {"status": "BROKEN", "reason": "Empty internal link target"}
        anchor_slug = github_slug_anchor(anchor)
        if anchor_slug in current_anchors or anchor.lower() in current_anchors:
            return {"status": "OK", "resolved_to": f"(current page)#{anchor}"}
        return {
            "status": "WARN_ANCHOR",
            "reason": f"Heading '#{anchor}' not found in current post",
        }

    # Strip optional .md extension for page matching
    target_no_md = target[:-3] if target.lower().endswith(".md") else target
    target_clean = target_no_md.lstrip("/")
    if target_clean.startswith("./") or target_clean.startswith("../"):
        if current_page is not None:
            joined = (current_page.abs_path.parent / target_no_md).resolve()
            try:
                target_clean = joined.relative_to(index.content_root).as_posix()
            except ValueError:
                pass

    target_slug = sluggify(target_clean)
    target_slug_lower = target_slug.lower()
    target_lower = target_clean.lower()

    # Check non-markdown assets first if target has a non-.md extension
    if "." in Path(target).name and not target.lower().endswith(".md"):
        if target_clean in index.asset_rels:
            return {"status": "OK", "resolved_to": target_clean}
        base_matches = index.assets.get(Path(target).name.lower(), [])
        if len(base_matches) == 1:
            return {"status": "OK", "resolved_to": base_matches[0]}
        if len(base_matches) > 1:
            return {
                "status": "WARN_AMBIGUOUS",
                "reason": f"Multiple assets match '{target}': {', '.join(base_matches)}",
            }
        return {"status": "BROKEN", "reason": f"Asset '{target}' not found under content/"}

    # 1. Exact path slug match (e.g. methodology/Agentic-IR...)
    exact_path_matches = [p for p in index.pages if p.slug == target_slug]
    # 2. Exact Quartz shortest filename slug match
    exact_stem_matches = [p for p in index.pages if p.stem_slug == target_slug]
    # 3. Exact frontmatter alias match
    exact_alias_matches = [
        p for p in index.pages
        if any(sluggify(a) == target_slug or a == target_clean for a in p.aliases)
    ]

    case_mismatch = False
    matched_pages = exact_path_matches or exact_stem_matches or exact_alias_matches

    # 4. Case-insensitive fallback (flag as WARN_CASE because Quartz shortest matching is case-sensitive)
    if not matched_pages:
        ci_matches = [
            p for p in index.pages
            if p.slug.lower() == target_slug_lower
            or p.stem_slug.lower() == target_slug_lower
            or p.stem.lower() == target_lower
            or any(a.lower() == target_lower or sluggify(a).lower() == target_slug_lower for a in p.aliases)
        ]
        if ci_matches:
            matched_pages = ci_matches
            case_mismatch = True

    if not matched_pages:
        candidates = [p.stem for p in index.pages]
        suggestions = difflib.get_close_matches(target_clean, candidates, n=3, cutoff=0.55)
        result: dict[str, Any] = {
            "status": "BROKEN",
            "reason": f"No page or alias matching '{target}' in content/",
        }
        if suggestions:
            result["suggestions"] = suggestions
        return result

    if len(matched_pages) > 1:
        return {
            "status": "WARN_AMBIGUOUS",
            "reason": "Matches multiple pages: " + ", ".join(p.rel_path for p in matched_pages),
        }

    page = matched_pages[0]
    notes: list[str] = []
    status = "OK"

    if case_mismatch:
        status = "WARN_CASE"
        notes.append(f"Case mismatch (Quartz shortest resolution is case-sensitive; actual filename is '{page.stem}')")

    if page.draft:
        status = "WARN_DRAFT"
        notes.append(f"Target '{page.rel_path}' has draft: true and will be excluded from the published site")

    if anchor:
        anchor_slug = github_slug_anchor(anchor)
        if anchor_slug not in page.anchors and anchor.lower() not in page.anchors:
            if status == "OK":
                status = "WARN_ANCHOR"
            notes.append(f"Heading '#{anchor}' not found in '{page.rel_path}'")

    res: dict[str, Any] = {
        "status": status,
        "resolved_to": page.rel_path + (f"#{anchor}" if anchor else ""),
    }
    if page.is_stub:
        res["stub"] = True
    if notes:
        res["reason"] = "; ".join(notes)
    return res


def extract_and_validate_links(
    body: str,
    body_start_line: int,
    current_page: VaultPage | None,
    current_anchors: set[str],
    index: VaultIndex,
) -> tuple[list[dict[str, Any]], dict[str, list[int]], list[dict[str, Any]]]:
    """
    Returns:
      - internal_results: list of validated internal links
      - external_urls: mapping url -> [line numbers]
      - syntax_issues: empty links or missing reference definitions
    """
    internal_results: list[dict[str, Any]] = []
    external_urls: dict[str, list[int]] = {}
    syntax_issues: list[dict[str, Any]] = []

    # First pass: collect reference-style definitions [ref]: url
    ref_defs: dict[str, tuple[str, int]] = {}
    for lineno, _, clean_line in iter_non_code_lines(body, body_start_line):
        ref_m = re.match(r"^\s*\[([^\^\]]+)\]:\s*<?(\S+?)>?(?:\s+[\"'(].*)?$", clean_line)
        if ref_m:
            ref_id = ref_m.group(1).strip().lower()
            ref_url = ref_m.group(2).strip()
            ref_defs[ref_id] = (ref_url, lineno)
            if re.match(r"^https?://", ref_url, re.IGNORECASE):
                external_urls.setdefault(ref_url, []).append(lineno)

    # Second pass: inspect wikilinks, inline markdown links, reference uses, autolinks, bare URLs
    for lineno, orig_line, clean_line in iter_non_code_lines(body, body_start_line):
        # Skip reference definition lines (already processed)
        if re.match(r"^\s*\[([^\^\]]+)\]:\s*", clean_line):
            continue

        # 1. Obsidian wikilinks & embeds: [[target|alias]] or ![[target]]
        for m in re.finditer(r"(!?)\[\[([^\[\]\n]+)\]\]", clean_line):
            is_embed = bool(m.group(1))
            inner = m.group(2)
            # Split display alias on unescaped or table-escaped pipe (| or \|)
            target_part = re.split(r"\\?\|", inner, maxsplit=1)[0].strip()
            res = resolve_internal_target(target_part, current_page, current_anchors, index)
            internal_results.append({
                "line": lineno,
                "syntax": m.group(0),
                "kind": "embed" if is_embed else "wikilink",
                "target": target_part,
                **res,
            })

        # 2. Inline Markdown links/images: [text](url "optional title")
        # Support one level of balanced parentheses inside URLs
        md_link_re = re.compile(
            r"(!?)\[([^\]]*)\]\(([^()\s]*(?:\([^()\s]*\)[^()\s]*)*)(?:\s+[\"'][^\"']*[\"'])?\)"
        )
        matched_spans: list[tuple[int, int]] = []
        for m in md_link_re.finditer(clean_line):
            matched_spans.append((m.start(), m.end()))
            is_img = bool(m.group(1))
            url = m.group(3).strip()
            if url.startswith("<") and url.endswith(">"):
                url = url[1:-1].strip()

            if not url:
                syntax_issues.append({
                    "line": lineno,
                    "syntax": m.group(0),
                    "reason": "Empty Markdown link target",
                })
                continue

            if re.match(r"^https?://", url, re.IGNORECASE):
                external_urls.setdefault(url, []).append(lineno)
            elif re.match(r"^(?:mailto|tel|javascript):", url, re.IGNORECASE):
                continue
            else:
                res = resolve_internal_target(url, current_page, current_anchors, index)
                internal_results.append({
                    "line": lineno,
                    "syntax": m.group(0),
                    "kind": "markdown_image" if is_img else "markdown_link",
                    "target": url,
                    **res,
                })

        # 3. Reference-style link usage: [text][ref]
        for m in re.finditer(r"(?<!!)\[([^\^\]]+)\]\[([^\]]+)\]", clean_line):
            ref_id = m.group(2).strip().lower()
            if ref_id not in ref_defs:
                syntax_issues.append({
                    "line": lineno,
                    "syntax": m.group(0),
                    "reason": f"Reference link '[{m.group(2)}]' has no matching definition",
                })
            else:
                ref_url, _ = ref_defs[ref_id]
                if not re.match(r"^(?:https?|mailto|tel|javascript):", ref_url, re.IGNORECASE):
                    res = resolve_internal_target(ref_url, current_page, current_anchors, index)
                    internal_results.append({
                        "line": lineno,
                        "syntax": m.group(0),
                        "kind": "reference_link",
                        "target": ref_url,
                        **res,
                    })

        # 4. Autolinks <https://...> and bare URLs not already captured in inline links
        # Mask inline link spans so we don't double-count
        masked = list(clean_line)
        for start, end in matched_spans:
            for i in range(start, end):
                masked[i] = " "
        masked_line = "".join(masked)

        # Exclude placeholder angle-bracket instructions from external URL validation?
        # Still extract bare/autolinked URLs so broken URLs anywhere in prose are caught.
        for m in re.finditer(r"<(https?://[^<>\s]+)>", masked_line, re.IGNORECASE):
            url = m.group(1)
            external_urls.setdefault(url, []).append(lineno)
            for i in range(m.start(), m.end()):
                masked[i] = " "

        masked_line2 = "".join(masked)
        for m in re.finditer(r"(https?://[^\s<>)\"']+)", masked_line2, re.IGNORECASE):
            url = m.group(1).rstrip(".,;:!?")
            external_urls.setdefault(url, []).append(lineno)

    return internal_results, external_urls, syntax_issues


def check_single_url(url: str, timeout: float = 12.0) -> dict[str, Any]:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    ctx = ssl.create_default_context()

    def _try(method: str) -> tuple[int | None, str | None, str | None]:
        req = urllib.request.Request(url, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                status = getattr(resp, "status", resp.getcode())
                final_url = resp.geturl()
                return int(status), final_url, None
        except urllib.error.HTTPError as e:
            return int(e.code), e.geturl(), str(e.reason)
        except Exception as e:
            return None, None, str(e)

    status, final_url, err = _try("HEAD")
    # Many sites block or reject HEAD; retry with GET when HEAD fails or returns error
    if status is None or status in (400, 403, 404, 405, 429, 500, 501, 503, 999):
        g_status, g_final, g_err = _try("GET")
        if g_status is not None or status is None:
            status, final_url, err = g_status, g_final, g_err

    if status is not None and 200 <= status < 400:
        redirected = bool(final_url and final_url.rstrip("/") != url.rstrip("/"))
        result: dict[str, Any] = {
            "url": url,
            "status": "OK",
            "http_code": status,
        }
        if redirected:
            result["final_url"] = final_url
        return result

    if status in (401, 403, 429, 999):
        return {
            "url": url,
            "status": "UNVERIFIED",
            "http_code": status,
            "reason": f"HTTP {status} (bot protection, auth wall, or rate limit — verify manually)",
        }

    return {
        "url": url,
        "status": "BROKEN",
        "http_code": status,
        "reason": f"HTTP {status}: {err}" if status else (err or "Request failed"),
    }


def validate_external_urls(external_urls: dict[str, list[int]], timeout: float) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    if not external_urls:
        return results

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(external_urls))) as pool:
        future_map = {
            pool.submit(check_single_url, url, timeout): (url, sorted(set(lines)))
            for url, lines in external_urls.items()
        }
        for future in concurrent.futures.as_completed(future_map):
            url, lines = future_map[future]
            res = future.result()
            res["lines"] = lines
            results.append(res)

    order = {"BROKEN": 0, "UNVERIFIED": 1, "OK": 2}
    results.sort(key=lambda r: (order.get(r["status"], 9), r["lines"][0], r["url"]))
    return results


def print_human_report(report: dict[str, Any], list_pages: bool) -> None:
    print(f"POST: {report['post_path']}")
    fm = report["frontmatter"]
    desc = fm.get("description")
    desc_len = len(desc) if isinstance(desc, str) else 0
    print("\n== FRONTMATTER ==")
    print(f"  title:       {fm.get('title')}")
    print(f"  description: {desc!r} ({desc_len} chars; target 70-110)")
    print(f"  created:     {fm.get('created')}")
    print(f"  draft:       {fm.get('draft')}")
    print(f"  promoted:    {fm.get('promoted')}")
    print(f"  tags:        {fm.get('tags')}")

    print(f"\n== PLACEHOLDERS ({len(report['placeholders'])}) ==")
    if not report["placeholders"]:
        print("  None detected.")
    for item in report["placeholders"]:
        print(f"  L{item['line']} [{item['kind']}]: {item['match']}")
        print(f"       context: {item['context']}")

    fn = report["footnotes"]
    if fn["undefined_refs"] or fn["unused_defs"]:
        print("\n== FOOTNOTE ISSUES ==")
        for u in fn["undefined_refs"]:
            print(f"  BROKEN: [^{u['id']}] referenced on line(s) {u['lines']} has no definition")
        for u in fn["unused_defs"]:
            print(f"  WARN:   [^{u['id']}] defined on line {u['line']} is never referenced")

    internal = report["internal_links"]
    bad_internal = [r for r in internal if r["status"] != "OK"]
    print(f"\n== INTERNAL LINKS ({len(internal)} total, {len(bad_internal)} issue(s)) ==")
    if not internal:
        print("  None found.")
    for r in internal:
        extra = ""
        if r.get("resolved_to"):
            extra += f" -> {r['resolved_to']}"
        if r.get("stub"):
            extra += " [stub]"
        if r.get("reason"):
            extra += f" | {r['reason']}"
        if r.get("suggestions"):
            extra += f" | close matches: {', '.join(r['suggestions'])}"
        print(f"  L{r['line']} [{r['status']}] {r['syntax']}{extra}")

    if report["syntax_issues"]:
        print(f"\n== LINK SYNTAX ISSUES ({len(report['syntax_issues'])}) ==")
        for s in report["syntax_issues"]:
            print(f"  L{s['line']} [BROKEN] {s['syntax']} | {s['reason']}")

    ext = report["external_links"]
    if report["external_skipped"]:
        print(f"\n== EXTERNAL LINKS ({len(ext)} unique; HTTP check skipped) ==")
        for r in ext:
            print(f"  L{r['lines']} {r['url']}")
    else:
        bad_ext = [r for r in ext if r["status"] != "OK"]
        print(f"\n== EXTERNAL LINKS ({len(ext)} unique, {len(bad_ext)} issue(s)/unverified) ==")
        if not ext:
            print("  None found.")
        for r in ext:
            code = f"HTTP {r['http_code']}" if r.get("http_code") else "ERR"
            line_str = ",".join(str(x) for x in r["lines"])
            extra = ""
            if r.get("final_url"):
                extra += f" -> redirected to {r['final_url']}"
            if r.get("reason"):
                extra += f" | {r['reason']}"
            print(f"  L{line_str} [{r['status']} {code}] {r['url']}{extra}")

    if list_pages:
        pages = report["vault_pages"]
        print(f"\n== VAULT PAGES ({len(pages)}) ==")
        for p in pages:
            flags = []
            if p["draft"]:
                flags.append("draft")
            if p["stub"]:
                flags.append("stub")
            if p["aliases"]:
                flags.append("aliases: " + ", ".join(p["aliases"]))
            flag_str = f" ({'; '.join(flags)})" if flags else ""
            print(f"  - {p['stem']} [{p['rel_path']}]{flag_str}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a Thriving Defense post before publication.")
    parser.add_argument("post", help="Path to post .md file or bare filename")
    parser.add_argument("--content-dir", default="content", help="Path to Quartz content directory (default: content)")
    parser.add_argument("--skip-external", action="store_true", help="Skip live HTTP checks for external URLs")
    parser.add_argument("--list-pages", action="store_true", help="Include list of all vault pages for link suggestions")
    parser.add_argument("--timeout", type=float, default=12.0, help="HTTP timeout per external URL in seconds")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Output machine-readable JSON")
    args = parser.parse_args()

    repo_root = Path.cwd().resolve()
    content_root = (repo_root / args.content_dir).resolve()
    if not content_root.is_dir():
        print(f"Error: content directory not found at {content_root}", file=sys.stderr)
        return 2

    post_path, multiple = resolve_post_argument(args.post, repo_root, content_root)
    if post_path is None:
        if multiple:
            print(f"Ambiguous filename '{args.post}'. Matches:")
            for m in multiple:
                print(f"  - {m}")
            return 2
        print(f"Error: post not found for '{args.post}'", file=sys.stderr)
        return 2

    raw_text = post_path.read_text(encoding="utf-8", errors="replace")
    fm, body, body_start_line = parse_frontmatter(raw_text)
    _, current_anchors = extract_headings(body)

    index = build_vault_index(content_root)
    current_page = next((p for p in index.pages if p.abs_path == post_path), None)

    placeholders = detect_placeholders(raw_text, fm, body, body_start_line)
    footnotes = check_footnotes(body, body_start_line)
    internal_links, external_urls, syntax_issues = extract_and_validate_links(
        body, body_start_line, current_page, current_anchors, index
    )

    if args.skip_external:
        external_results = [
            {"url": url, "lines": sorted(set(lines)), "status": "SKIPPED"}
            for url, lines in sorted(external_urls.items())
        ]
    else:
        external_results = validate_external_urls(external_urls, args.timeout)

    try:
        rel_post = post_path.relative_to(repo_root).as_posix()
    except ValueError:
        rel_post = str(post_path)

    report = {
        "post_path": rel_post,
        "frontmatter": {
            "title": fm.get("title"),
            "description": fm.get("description"),
            "description_length": len(fm["description"]) if isinstance(fm.get("description"), str) else 0,
            "created": fm.get("created"),
            "draft": fm.get("draft"),
            "promoted": fm.get("promoted"),
            "tags": fm.get("tags"),
            "aliases": fm.get("aliases"),
        },
        "placeholders": placeholders,
        "footnotes": footnotes,
        "internal_links": internal_links,
        "syntax_issues": syntax_issues,
        "external_skipped": args.skip_external,
        "external_links": external_results,
        "vault_pages": [
            {
                "stem": p.stem,
                "rel_path": p.rel_path,
                "aliases": p.aliases,
                "draft": p.draft,
                "stub": p.is_stub,
            }
            for p in index.pages
        ],
    }

    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        print_human_report(report, list_pages=args.list_pages)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
