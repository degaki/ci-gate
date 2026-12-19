# ci-gate

O portão de PR comum aos apps da casa: o **veredito do CIO** em um lugar só.
Piloto: `whoop-mcp` (desde 14/12/2026).

## O que tem aqui

| Caminho | O que é |
|---|---|
| `.github/workflows/cio-verdict.yml` | Workflow reutilizável do veredito (pré-checagem fixa + Claude só leitura + comentário no PR) |
| `gate/precheck.py` | Pré-checagem determinística: portão (`.github/`, `.claude/`), porta fora de `127.0.0.1`, compose, `.env.example` (ou `.env.exemplo`), variável de ambiente nova (Node e Python) |
| `gate/checklist-default.md` | Checklist padrão, para o app que não tem `.github/cio/checklist.md` |
| `gate/action.yml` | Ação que entrega esses arquivos ao workflow chamado |
| `templates/` | O que um app copia: `cio-verdict.yml` (chamador) e `test-node.yml` ou `test-python.yml` |
| `test/run-tests.sh` | Testes do precheck |

## Como um app entra

1. Copiar `templates/cio-verdict.yml` para `.github/workflows/` e o `test-*.yml` da linguagem como `test.yml`.
2. Opcional: `.github/cio/checklist.md` com os itens próprios do app (dados de saúde, dinheiro…).
3. Diogo: as variáveis `ANTHROPIC_FEDERATION_RULE_ID` (o `fdrl_` é o mesmo para todos os apps) e
   `ANTHROPIC_ORGANIZATION_ID`; `ANTHROPIC_SERVICE_ACCOUNT_ID` pode ficar sem criar (o Finanças e o Whoop
   funcionam sem ela). E o ruleset
   `main-gate` exigindo os checks `test` e `cio-verdict`. Só squash merge.

## Decisões de desenho

- **O teste fica no app.** O comando muda por linguagem e o check precisa se chamar `test`; um workflow
  reutilizável mudaria o nome do check para `test / test` e quebraria os rulesets. O modelo está em `templates/`.
- **O gate fica no chamador**, pelo mesmo motivo: o check obrigatório continua `cio-verdict`.
- **Uma regra OIDC para todos os repositórios `degaki`** (decisão do Diogo, 18/12). O token OIDC do job carrega o
  sujeito do app chamador; a regra casa com o dono (`repo:degaki/…`), só dá inferência no workspace `ci` (teto
  mensal) e PR de fork não recebe token. Um app novo só precisa das duas variáveis.
- **`@main`** (decisão do Diogo, 18/12): os apps chamam a main daqui, protegida por ruleset (só PR, merge do Diogo).
  Mudar o portão é um PR aqui e vale para todos.
- **Público** (decisão do Diogo, 18/12): um repositório público, como o `whoop-mcp`, não consegue usar workflow
  de um privado. Aqui só há regras e workflow; o checklist próprio de cada app fica no repositório do app.
- A correção automática do "ajuste" saiu (estava desligada desde 14/12; claude-code-action #713 e #1886).
