# Regras para agentes

Leia antes de mexer: `docs/adr/`, o checkpoint mais recente em `docs/checkpoints/` e, para a tarefa em curso, o plano R1 em `docs/superpowers/plans/`. Em conflito, vale o ADR; entre seções do ADR-0002, a de número maior.

## Limites do projeto

- O Gate 0 (aprovação comercial) está **pendente**. A autorização vigente do Theo é para prova técnica só com dados sintéticos: sem imagem de rua, peso de terceiros ou deploy.
- Nunca versione imagem de rua, peso de modelo, credencial, dado pessoal ou log real.
- `docs/` é publicada na internet pelo GitHub Pages. Só `interactive/` e `assets/` podem aparecer; as demais pastas ficam em `exclude`, no `docs/_config.yml`.
- Não apresente meta, ensaio ou caso sintético como resultado do produto.
- Modelos da família Ultralytics estão bloqueados até decisão de licença.

## Ferramentas

- **Graphify:** consulte `graphify-out/` antes de varrer arquivos; atualize com `graphify update .`. A pasta não é versionada.
- **Ponytail:** o mínimo que resolve. Sem abstração, dependência ou opção que a tarefa não pede.
- **RTK:** use para comprimir a saída dos comandos, quando instalado.

## Código

- `docs/protocols/openapi.yaml` é a fonte do contrato. Rota com `x-estado: congelado` só muda com ADR, nova versão e novo `openapi.sha256`.
- Toda tabela nova: `tenant_id`, chave e FKs compostas, `isolate()` e privilégios na mesma migration, downgrade e teste de isolamento.
- Função `SECURITY DEFINER` nova: só com ADR, dono dedicado e inclusão na lista fechada do teste.
- Nenhum teste pode ser pulado por falta de banco.

Antes de entregar, na raiz: `ruff check . && ruff format --check . && pytest`.

## Entrega

Uma branch por tarefa, revisão por quem não escreveu, checkpoint em `docs/checkpoints/fase-N/`. O integrador faz o merge.
