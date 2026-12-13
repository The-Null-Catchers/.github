#!/usr/bin/env python3
"""Check added technical documentation and source comments for non-English text."""
from __future__ import annotations
import argparse, ast, re, subprocess, sys, tokenize, unicodedata
from pathlib import PurePosixPath

DOCS = {".md", ".mdx", ".rst", ".adoc", ".txt"}
LOCALIZED_EXTS = {".arb", ".po", ".pot", ".strings", ".stringsdict", ".xlf", ".xliff", ".resx"}
LOCALIZED_DIRS = {"l10n", "locales", "locale", "i18n", "translations", "localization", "fixtures", "__fixtures__", "testdata", "test-data", "snapshots", "goldens"}
HASH_EXTS = {".sh", ".bash", ".zsh", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".rb", ".pl", ".ps1", ".r", ".jl", ".mk"}
SLASH_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java", ".go", ".rs", ".dart", ".swift", ".kt", ".kts", ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".php", ".scala", ".scss", ".css", ".less", ".vue", ".svelte"}
START, END = "english-policy: allow-non-english", "english-policy: end-allow-non-english"

def non_ascii_letters(text: str) -> bool:
    """Conservative non-English signal; not a full natural-language detector."""
    return any(ord(c) > 127 and unicodedata.category(c).startswith("L") for c in text)

def exempt_path(path: str) -> bool:
    p = PurePosixPath(path)
    return p.suffix.lower() in LOCALIZED_EXTS or any(x.casefold() in LOCALIZED_DIRS for x in p.parts[:-1])

def parse_diff(diff: str) -> dict[str, set[int]]:
    out, path, line_no = {}, None, 0
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            path = line[6:]
            out.setdefault(path, set())
        elif line.startswith("@@"):
            m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
            if m: line_no = int(m.group(1))
        elif path and line.startswith("+") and not line.startswith("+++"):
            out[path].add(line_no); line_no += 1
        elif path and line.startswith(" "):
            line_no += 1
    return {p: ns for p, ns in out.items() if ns}

def markdown_exempt(lines: list[str]) -> set[int]:
    skip, fence, allow = set(), None, False
    for n, line in enumerate(lines, 1):
        m = re.match(r"(\x60{3,}|~{3,})", line.lstrip())
        if m:
            token = m.group(1)
            if fence is None: fence = (token[0], len(token))
            elif token[0] == fence[0] and len(token) >= fence[1]: fence = None
            skip.add(n); continue
        if fence: skip.add(n)
        elif START in line: allow = True; skip.add(n)
        elif END in line: allow = False; skip.add(n)
        elif allow: skip.add(n)
    return skip

def python_comments(source: str) -> dict[int, list[str]]:
    out = {}
    try:
        for tok in tokenize.generate_tokens(iter(source.splitlines(keepends=True)).__next__):
            if tok.type == tokenize.COMMENT: out.setdefault(tok.start[0], []).append(tok.string)
    except (tokenize.TokenError, IndentationError, SyntaxError, StopIteration): pass
    try:
        tree, src = ast.parse(source), source.splitlines()
        nodes = [tree] + [n for n in ast.walk(tree) if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))]
        for node in nodes:
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                value = body[0].value
                for n in range(value.lineno, getattr(value, "end_lineno", value.lineno) + 1):
                    if n <= len(src): out.setdefault(n, []).append(src[n - 1])
    except (SyntaxError, ValueError): pass
    return out

def generic_comments(path: str, source: str) -> dict[int, list[str]]:
    ext = PurePosixPath(path).suffix.lower()
    if ext in HASH_EXTS: markers = ["#"]
    elif ext == ".sql" or ext == ".lua": markers = ["--"]
    elif ext in SLASH_EXTS: markers = ["//", "/*"]
    elif ext in {".html", ".htm", ".xml", ".svg"}: markers = ["<!--"]
    else: return {}
    out, in_block = {}, False
    for n, line in enumerate(source.splitlines(), 1):
        if in_block:
            out.setdefault(n, []).append(line.split("*/", 1)[0])
            if "*/" in line: in_block = False
            continue
        for marker in markers:
            i = line.find(marker)
            if i >= 0 and (i == 0 or line[i - 1].isspace()):
                if marker == "/*":
                    tail = line[i + 2:]
                    if "*/" in tail: out.setdefault(n, []).append(tail.split("*/", 1)[0])
                    else: out.setdefault(n, []).append(tail); in_block = True
                elif marker == "<!--": out.setdefault(n, []).append(line[i + 4:].split("-->", 1)[0])
                else: out.setdefault(n, []).append(line[i + len(marker):])
                break
    return out

def scan(path: str, source: str, changed: set[int]) -> list[int]:
    if exempt_path(path): return []
    lines, ext = source.splitlines(), PurePosixPath(path).suffix.lower()
    if ext in DOCS:
        skip = markdown_exempt(lines)
        return [n for n in sorted(changed) if 1 <= n <= len(lines) and n not in skip and non_ascii_letters(lines[n - 1])]
    comments = python_comments(source) if ext == ".py" else generic_comments(path, source)
    return [n for n in sorted(changed) if any(non_ascii_letters(x) for x in comments.get(n, []))]

def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True, encoding="utf-8", errors="replace")

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__); p.add_argument("--base-sha", default=""); p.add_argument("--head-sha", default="HEAD"); a = p.parse_args()
    try:
        if a.base_sha and set(a.base_sha) != {"0"}:
            changed = parse_diff(git("diff", "--no-ext-diff", "--unified=0", "--no-color", a.base_sha, a.head_sha, "--"))
        else:
            changed = {path: set(range(1, len(git("show", f"{a.head_sha}:{path}").splitlines()) + 1)) for path in git("ls-tree", "-r", "--name-only", a.head_sha).splitlines()}
        violations = []
        for path, numbers in changed.items():
            try: source = git("show", f"{a.head_sha}:{path}")
            except subprocess.CalledProcessError: continue
            violations.extend((path, n) for n in scan(path, source, numbers))
    except subprocess.CalledProcessError as exc:
        print(f"English policy check could not inspect Git revisions: {exc}", file=sys.stderr); return 2
    if violations:
        print("English policy check failed. Added documentation or source comments contain non-ASCII alphabetic text:")
        for path, n in sorted(violations): print(f"  - {path}:{n}")
        print("Keep technical prose and comments in English. Store translations and multilingual fixtures in dedicated localization or fixture paths.")
        print(f"For an intentional Markdown example, use '{START}' and '{END}' markers."); return 1
    print("English policy check passed."); return 0

if __name__ == "__main__": raise SystemExit(main())
