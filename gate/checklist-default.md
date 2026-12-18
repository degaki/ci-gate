# Checklist do CIO (padrão do ci-gate; cópia de `infra/cio/cargo.md`, "O veredito")

Vale para o app que não tem `.github/cio/checklist.md` próprio. O app que tem usa o dele.

Para cada item, diga o que leu no diff e no código e conclua.

1. **O que muda e quem usa.** Rotas, ferramentas MCP (nomes, parâmetros, se leem ou escrevem), tokens, portas, redes, conectores.
2. **Dados.** O que sai de casa, para onde, em que classe. Dado pessoal (saúde, dinheiro, mensagens, documentos) nunca vai para log, push, git nem resposta de erro.
3. **Exposição.** Nenhuma porta nova fora do portal MCP; porta publicada só em `127.0.0.1`; nenhuma rota nova sem autenticação; nenhuma ferramenta nova de escrita.
4. **Falha.** Se a fonte de dados cair, a ferramenta devolve erro explícito, nunca resposta vazia ou dado velho apresentado como atual.
5. **Volta atrás.** A mudança se desfaz com `git revert` do squash, sem migração de banco irreversível.
6. **Nomes.** Slug técnico em inglês, igual em todo lugar; ferramentas com prefixo do servidor; textos para o Diogo em português.
7. **Documentação.** README/DEPLOY atualizados se o comportamento ou a operação mudam; testes cobrindo o que mudou.

Veredito:
- **ok**: nada a mudar.
- **ajuste**: algo pequeno e concreto a corrigir no código; dê a correção pronta (arquivo, o que trocar). Só use "ajuste" se a correção cabe no próprio PR, sem segredo, porta ou Cloudflare.
- **bloqueio**: risco que o PR não resolve sozinho, ou que precisa de pedido ao CIO (Cloudflare, token, porta, rede, escrita nova). Diga o motivo e a alternativa.
