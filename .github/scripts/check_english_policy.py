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

# Require several distinct signals from a single language. Short snippets,
# identifiers and shared vocabulary alone are poor evidence of language.
LANGUAGES = {
    "French": "le la les des une un du de dans pour avec est cette ce ces sur et qui ne pas fichier exemple fonction commentaire retourne donnees utilisateur verifier contient ceci".split(),
    "Spanish": "el la los las del una un de para con es esta este que en por se como archivo ejemplo funcion comentario devuelve datos usuario verificar contiene esto".split(),
    "German": "der die das den dem ein eine eines und ist mit auf im zum nicht wird diese dieser dieses datei beispiel funktion kommentar gibt daten benutzer bitte zuruck".split(),
    "Portuguese": "uma um os as para com este esta que em por nao arquivo exemplo funcao comentario retorna dados usuario verificar contem isso".split(),
    "Italian": "il gli della una per con questo questa che nel non file esempio funzione commento restituisce dati utente contiene".split(),
}


def language_hint(text: str) -> str | None:
    words = re.findall(r"\b[a-z]+\b", text.lower(), flags=re.ASCII)
    if len(words) < 4:
        return None
    distinct = set(words)
    scores = [(len(distinct.intersection(vocab)), name)
              for name, vocab in LANGUAGES.items()]
    best, second = sorted(scores, reverse=True)[:2]
    if best[0] >= 3 and best[0] * 4 >= len(words):
        return best[1] if best[0] > second[0] else "non-English"
    return None


# Match reviewed literals within their specific file. Never suppress the
# surrounding sentence, a whole line, or arbitrary quoted text.
SEARCH_TERMS = ("`محرك البحث`", "`محرك بحث`", "`تطبيع النص العربي`",
                "`محرك jav`", "**محرك بحث عربي**")
EXAMPLES = {
    "README.md": ("Masroof · مصروف",),
    "docs/CASE_STUDY.md": ("Masroof (مصروف,",),
    "docs/GLOSSARY.md": ("Masroof (مصروف)",),
    "docs/branding.md": ("**مصروف**",),
    "docs/PORTFOLIO_DEMO.md": ("**العربية**",),
    "docs/PORTFOLIO_EVIDENCE.md": ('"متبقٍ 10 يوم"', '"قبل 11 أشهر"'),
    "docs/receipts-ocr.md": (
        "`الإجمالي`", "`المجموع`", "`المطلوب`", "`شيكل`", "`دينار`",
        '"فاتورة"', "مطعم → Restaurants",
    ),
    "docs/OFFLINE_DEMO.md": (
        '"الفخذ الأيسر"', '"شريحة واحدة (٤٠ غ)"', "→ كجم", "→ تمارين",
        '"3 مجموعات"', '"3 × 45ث"', '"حجم التدريب"',
    ),
    "docs/benchmarking.md": SEARCH_TERMS,
    "docs/evidence/README.md": SEARCH_TERMS,
    "docs/playground-demo.md": SEARCH_TERMS,
    "docs/portfolio-baseline.md": SEARCH_TERMS,
}


def technical_prose(text: str, path: str) -> str:
    for literal in EXAMPLES.get(path, ()):
        text = text.replace(literal, " ")
    if path == "backend/app/Support/Money.php":
        text = re.sub(r'"[0-9,]+\.\d+ د\.أ"', ' ', text)
    if PurePosixPath(path).suffix.lower() in DOCS:
        text = re.sub(r'(?<=[+−] )Σ(?= [a-z])', ' ', text)
    return text


def review(path: str, source: str, changed: set[int] | None) -> tuple[list[int], list[tuple[int, str]]]:
    if exempt_path(path):
        return [], []
    ext = PurePosixPath(path).suffix.lower()
    document = ext in DOCS
    if document:
        lines = source.splitlines()
        skip = markdown_exempt(lines)
        fragments = {n: [line] for n, line in enumerate(lines, 1) if n not in skip}
    else:
        fragments = python_comments(source) if ext == ".py" else generic_comments(path, source)
    violations, warnings = [], []
    for n, parts in sorted(fragments.items()):
        if changed is not None and n not in changed:
            continue
        prose = " ".join(technical_prose(part, path) for part in parts)
        if non_ascii_letters(prose):
            violations.append(n)
        elif hint := language_hint(prose):
            warnings.append((n, hint))
    return violations, warnings


def scan(path: str, source: str, changed: set[int]) -> list[int]:
    return review(path, source, changed)[0]

def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True, encoding="utf-8", errors="replace")

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__); p.add_argument("--base-sha", default=""); p.add_argument("--head-sha", default="HEAD"); a = p.parse_args()
    try:
        if a.base_sha and set(a.base_sha) != {"0"}:
            changed = parse_diff(git("diff", "--no-ext-diff", "--unified=0", "--no-color", a.base_sha, a.head_sha, "--"))
        else:
            changed = dict.fromkeys(git("ls-tree", "-rz", "--name-only", a.head_sha).split("\0")[:-1])
        violations = []
        for path, numbers in changed.items():
            source = git("show", f"{a.head_sha}:{path}")
            errors, warnings = review(path, source, numbers)
            violations.extend((path, n) for n in errors)
            for n, language in warnings:
                print(f"Advisory: {path}:{n}: possible {language} prose. Review manually.")
    except subprocess.CalledProcessError as exc:
        print(f"English policy check could not inspect Git revisions: {exc}", file=sys.stderr); return 2
    if violations:
        print("English policy check failed. Added documentation or source comments contain non-ASCII alphabetic text:")
        for path, n in sorted(violations): print(f"  - {path}:{n}")
        print("Keep technical prose and comments in English. Store translations and multilingual fixtures in dedicated localization or fixture paths.")
        print(f"For an intentional Markdown example, use '{START}' and '{END}' markers."); return 1
    print("English policy check passed."); return 0

if __name__ == "__main__": raise SystemExit(main())
