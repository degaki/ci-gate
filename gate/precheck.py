#!/usr/bin/env python3
"""Deterministic pre-check for the CIO verdict. Runs from the base branch (trusted),
reads the PR checkout as data. Never executes PR code.
Shared by every app through degaki/ci-gate (one copy).

usage: precheck.py <pr_dir> <base_sha> <head_sha> <labels_csv> <out_json>
Result: {"status": "clean"|"needs-request"|"block", "findings": [{"level", "file", "why"}]}
"""
import json, re, subprocess, sys

pr_dir, base, head, labels, out = sys.argv[1:6]
labels = {l.strip() for l in labels.split(",") if l.strip()}
findings = []

def git(*args):
    return subprocess.run(["git", "-C", pr_dir, *args], check=True, capture_output=True, text=True).stdout

def add(level, f, why):
    findings.append({"level": level, "file": f, "why": why})

files = [l for l in git("diff", "--name-only", f"{base}...{head}").splitlines() if l]

for f in files:
    if f.startswith(".github/") or f.startswith(".claude/"):
        if "cio-gate-change" in labels:
            add("note", f, "muda o portão; liberado pela etiqueta cio-gate-change")
        else:
            add("block", f, "muda o portão (.github/ ou .claude/); precisa da etiqueta cio-gate-change, posta pelo Diogo")

def added_lines(f):
    d = git("diff", "--unified=0", f"{base}...{head}", "--", f)
    return [l[1:] for l in d.splitlines() if l.startswith("+") and not l.startswith("+++")], \
           [l[1:] for l in d.splitlines() if l.startswith("-") and not l.startswith("---")]

image_re = re.compile(r'^\s*image:\s*["\']?([^"\'\s#]+)')
def image_repo(ref):
    ref = ref.split("@", 1)[0]
    i = ref.find(":", ref.rfind("/") + 1)
    return ref if i < 0 else ref[:i]
def image_only(plus, minus):
    """Só linhas image: (ou comentário/vazio) mudaram, e o repositório de imagem é o mesmo antes e depois."""
    repos = {"+": [], "-": []}
    for sign, lines in (("+", plus), ("-", minus)):
        for l in lines:
            if not l.strip() or l.strip().startswith("#"):
                continue
            m = image_re.match(l)
            if not m:
                return False
            repos[sign].append(image_repo(m.group(1)))
    return bool(repos["+"]) and sorted(repos["+"]) == sorted(repos["-"])

port_re = re.compile(r'^\s*-\s*["\']?([^"\'#]+)["\']?\s*$')
for f in files:
    if re.search(r'(^|/)(compose|docker-compose)\.ya?ml$', f):
        plus, minus = added_lines(f)
        in_block = False
        for l in plus:
            m = port_re.match(l)
            if m and re.match(r'^[\d.:]*\d+:\d+', m.group(1).strip()) and not m.group(1).strip().startswith("127.0.0.1:"):
                add("block", f, f"publica porta fora de 127.0.0.1: {m.group(1).strip()}")
        if plus or minus:
            if image_only(plus, minus):
                add("note", f, "troca só a versão da imagem (mesmo repositório de imagem)")
            else:
                add("needs-request", f, "muda o compose (serviço, rede, variável, imagem ou porta)")
    if f.endswith((".env.example", ".env.exemplo")):
        plus, minus = added_lines(f)
        if not [l for l in plus if l.strip()] and [l for l in minus if l.strip()]:
            add("note", f, "só remove variáveis do servidor (.env)")
        else:
            add("needs-request", f, "muda as variáveis do servidor (.env)")
    if f in ("Dockerfile",) or f.endswith("/Dockerfile"):
        plus, _ = added_lines(f)
        if any(l.strip().upper().startswith("FROM ") for l in plus):
            add("note", f, "troca a imagem base")

# Variáveis de ambiente lidas pelo código (Node e Python). Testes e o portão ficam de fora.
env_res = [
    (( ".ts", ".js", ".mjs", ".cjs"), re.compile(r'process\.env\.([A-Z0-9_]+)|process\.env\[["\']([A-Z0-9_]+)["\']\]')),
    ((".py",), re.compile(r'os\.environ\[["\']([A-Z0-9_]+)["\']\]|os\.(?:environ\.get|getenv)\(\s*["\']([A-Z0-9_]+)["\']')),
]
skip_dirs = ("test/", "tests/", "node_modules/", ".github/", "dist/")
def env_names(ref):
    names = set()
    for f in git("ls-tree", "-r", "--name-only", ref).splitlines():
        if f.startswith(skip_dirs) or "/test/" in f or "/tests/" in f:
            continue
        for exts, rx in env_res:
            if f.endswith(exts):
                for m in rx.finditer(git("show", f"{ref}:{f}")):
                    names.add(m.group(1) or m.group(2))
    return names
new_env = sorted(env_names(head) - env_names(base) - {"GIT_SHA"})
for n in new_env:
    add("needs-request", "(código)", f"variável de ambiente nova: {n}")

if "cio-pedido-ok" in labels:
    for x in findings:
        if x["level"] == "needs-request":
            x["level"] = "note"; x["why"] += " (pedido aprovado: etiqueta cio-pedido-ok)"

levels = {x["level"] for x in findings}
status = "block" if "block" in levels else "needs-request" if "needs-request" in levels else "clean"
json.dump({"status": status, "files": files, "findings": findings}, open(out, "w"), ensure_ascii=False, indent=1)
print(status)
