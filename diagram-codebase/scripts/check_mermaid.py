#!/usr/bin/env python3
"""Validate Mermaid diagrams for syntax hazards, reserved IDs, and sprawl.

Standard library only. Checks raw .mmd files or fenced ```mermaid blocks in Markdown.
Optionally runs `mmdc` if installed on PATH and --render-check is passed.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MERMAID_BLOCK = re.compile(r"```mermaid\s*\r?\n(.*?)\r?\n```", re.DOTALL | re.I)
RESERVED_IDS = {"end", "class", "style", "subgraph", "click", "direction"}
NODE_DEF = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_-]*)\s*(\[|\(|\{)")
UNQUOTED_SPECIAL = re.compile(r"""\[[^\]"\n]*[():/][^\]"\n]*\]""")
RAW_HTML = re.compile(r"</?[a-zA-Z][^>]*>")


def extract_blocks(path):
    text = Path(path).read_text(encoding="utf-8")
    if Path(path).suffix.lower() in (".mmd", ".mermaid"):
        return [text]
    return MERMAID_BLOCK.findall(text)


def check_block(block, index=1, max_nodes=15):
    findings = []
    nodes = set()
    for lineno, line in enumerate(block.splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("%%"):
            continue
        m = NODE_DEF.match(line)
        if m:
            nid = m.group(1)
            nodes.add(nid)
            if nid.lower() in RESERVED_IDS:
                findings.append({"level": "error", "block": index, "line": lineno, "message": f"reserved Mermaid node ID '{nid}' (rename it)"})
        if UNQUOTED_SPECIAL.search(stripped) and not re.search(r'\["', stripped):
            findings.append({"level": "warn", "block": index, "line": lineno, "message": "label has punctuation/parens without double quotes (e.g. id[\"Label (info)\"])"})
        if RAW_HTML.search(stripped) and not stripped.startswith("%%"):
            findings.append({"level": "warn", "block": index, "line": lineno, "message": "raw HTML tag in Mermaid label (breaks in strict renderers)"})
    if len(nodes) > max_nodes:
        findings.append({"level": "warn", "block": index, "line": 1, "message": f"{len(nodes)} nodes exceeds ~{max_nodes} cap; split into overview + zoomed diagram"})
    return len(nodes), findings


def render_check(block):
    mmdc = shutil.which("mmdc")
    if not mmdc:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        inp = Path(tmp) / "diagram.mmd"
        out = Path(tmp) / "diagram.svg"
        inp.write_text(block, encoding="utf-8")
        proc = subprocess.run([mmdc, "-i", str(inp), "-o", str(out)], capture_output=True, text=True, timeout=30)
        if proc.returncode != 0:
            return proc.stderr.strip() or proc.stdout.strip() or "mmdc failed"
    return ""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="path to .md or .mmd file")
    parser.add_argument("--max-nodes", type=int, default=15)
    parser.add_argument("--render-check", action="store_true", help="also validate via mmdc if installed")
    parser.add_argument("--json", dest="as_json", action="store_true")
    args = parser.parse_args(argv)

    blocks = extract_blocks(args.path)
    if not blocks:
        print("No Mermaid diagrams found.", file=sys.stderr)
        return 2
    all_findings = []
    node_counts = []
    for idx, blk in enumerate(blocks, 1):
        nc, fs = check_block(blk, index=idx, max_nodes=args.max_nodes)
        node_counts.append(nc)
        all_findings.extend(fs)
        if args.render_check:
            err = render_check(blk)
            if err:
                all_findings.append({"level": "error", "block": idx, "line": 1, "message": f"mmdc render failed: {err}"})
    errors = sum(1 for f in all_findings if f["level"] == "error")
    warnings = sum(1 for f in all_findings if f["level"] == "warn")
    if args.as_json:
        print(json.dumps({"blocks": len(blocks), "node_counts": node_counts, "findings": all_findings, "errors": errors, "warnings": warnings}, indent=2))
    else:
        print(f"Checked {len(blocks)} Mermaid block(s), nodes={node_counts}")
        for f in all_findings:
            print(f"  {f['level'].upper():5} block {f['block']}:{f['line']}: {f['message']}")
        print(f"\n{errors} errors, {warnings} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
