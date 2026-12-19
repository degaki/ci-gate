#!/usr/bin/env bash
# Testes do precheck.py: monta um repositório de brinquedo e confere o status de cada caso.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
pre="$here/../gate/precheck.py"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
cd "$t"; git init -q -b main r; cd r
git config user.email t@t; git config user.name t
mkdir -p src app test
echo 'const a = process.env.WHOOP_TOKEN;' > src/a.ts
echo 'import os; X = os.environ["OLD"]' > app/m.py
printf 'services:\n  app:\n    image: ghcr.io/x/app:${V:-release}\n    ports:\n      - "127.0.0.1:8080:8080"\n' > compose.yaml
echo 'OLD_VAR=' > .env.example
git add -A; git commit -qm base; base=$(git rev-parse HEAD)
pass=0; fail=0
check() { # nome, labels, status esperado, [texto esperado no json]
  local got; got=$(python3 "$pre" . "$base" HEAD "$2" "$t/out.json")
  if [ "$got" = "$3" ] && { [ -z "${4:-}" ] || grep -q "$4" "$t/out.json"; }; then pass=$((pass+1)); echo "ok   $1"
  else fail=$((fail+1)); echo "FALHA $1: esperado $3, veio $got"; cat "$t/out.json"; fi
}
case_() { git checkout -q "$base"; git checkout -q -B "c$RANDOM"; }

case_; echo 'const b = 1;' >> src/a.ts; git commit -qam x;                       check "código sem novidade" "" clean
case_; echo 'const c = process.env.NEW_ONE;' >> src/a.ts; git commit -qam x;     check "env nova em Node" "" needs-request NEW_ONE
case_; echo 'Y = os.getenv("PY_NEW")' >> app/m.py; git commit -qam x;           check "env nova em Python (getenv)" "" needs-request PY_NEW
case_; echo 'Z = os.environ.get("PY_GET", "")' >> app/m.py; git commit -qam x;  check "env nova em Python (environ.get)" "" needs-request PY_GET
case_; echo 'process.env.ONLY_TEST' > test/x.test.mjs; git add -A; git commit -qm x; check "env só em teste" "" clean
case_; echo 'const c = process.env.NEW_ONE;' >> src/a.ts; git commit -qam x;     check "env nova com cio-pedido-ok" "cio-pedido-ok" clean
case_; mkdir -p .github/workflows; echo x > .github/workflows/w.yml; git add -A; git commit -qm x; check "muda o portão" "" block
case_; mkdir -p .github/workflows; echo x > .github/workflows/w.yml; git add -A; git commit -qm x; check "portão com cio-gate-change" "cio-gate-change" clean
case_; mkdir -p .claude; echo x > .claude/s.json; git add -A; git commit -qm x;   check "muda .claude" "" block
case_; printf '      - "9000:9000"\n' >> compose.yaml; git commit -qam x;          check "porta em todas as interfaces" "cio-pedido-ok" block 9000
case_; printf '      - "127.0.0.1:9001:9001"\n' >> compose.yaml; git commit -qam x; check "porta local pede pedido" "" needs-request
case_; echo 'NEW_VAR=' >> .env.example; git add -A; git commit -qm x;             check ".env.example pede pedido" "" needs-request
case_; echo 'FROM node:22' > Dockerfile; git add -A; git commit -qm x;           check "Dockerfile novo é nota" "" clean "imagem base"
case_; sed -i 's#ghcr.io/x/app:${V:-release}#ghcr.io/x/app:1.2@sha256:abc  \# v1.2#' compose.yaml; git commit -qam x; check "troca só a versão da imagem" "" clean "versão da imagem"
case_; sed -i 's#ghcr.io/x/app:${V:-release}#evil.io/y/app:1@sha256:abc#' compose.yaml; git commit -qam x; check "troca para outra imagem" "" needs-request
case_; sed -i 's#ghcr.io/x/app:${V:-release}#ghcr.io/x/app:2#' compose.yaml; printf '      - "127.0.0.1:9002:9002"\n' >> compose.yaml; git commit -qam x; check "imagem + porta" "" needs-request
case_; : > .env.example; git commit -qam x;                                        check ".env.example só removendo" "" clean "só remove"
case_; echo 'OTHER=' > .env.example; git commit -qam x;                            check ".env.example trocando" "" needs-request
case_; mkdir -p deploy; echo 'NEW_VAR=' > deploy/servidor.env.exemplo; git add -A; git commit -qm x; check "servidor.env.exemplo pede pedido" "" needs-request "servidor.env.exemplo"
echo "passaram $pass, falharam $fail"; [ "$fail" -eq 0 ]
