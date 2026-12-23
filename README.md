# Lupa do Asfalto

Plataforma de zeladoria urbana que transforma imagens georreferenciadas de rotas de veículos em ocorrências de manutenção, com privacidade desde a captura, detecção de problemas de pavimento e descarte irregular, revisão humana, ordens de serviço e acompanhamento de reparos.

## Documentação de engenharia

- [Plano de engenharia R1](docs/superpowers/plans/lupa-do-asfalto-r1.md) — escopo, arquitetura, contratos, segurança, cronograma e quality gates.
- [Integração das referências R1.1](docs/superpowers/plans/lupa-do-asfalto-integracao-referencias-r1.md) — RoadDamageDetector, Road-infrastructure-detection, KartaView, EgoBlur e dois modelos Hugging Face, decisões de integração e bancada.
- [Handoff dos agentes R1](docs/superpowers/plans/lupa-do-asfalto-handoff-r1.md) — checkpoint e prompts para começar a engenharia.

- [Base de avaliação R1.2](benchmarks/reference/README.md) — métricas originais, gráficos, pares visuais e fixtures sintéticas para T01/T04.

- [Contrato da API](docs/protocols/openapi.yaml) — OpenAPI v1; as rotas congeladas estão marcadas.
- [Decisões](docs/adr/) e [checkpoints](docs/checkpoints/) — o que foi decidido, provado e o que está pendente.

## Estado atual

Prova técnica com dados sintéticos, autorizada pelo Theo em 2026-12-22. A aprovação comercial (Gate 0) está pendente. Não há aplicativo, detector, painel nem dado de rua.

Existe hoje a fundação do T01:

- `api/`: banco com isolamento por município e as rotas de saúde, sessão, secretarias e gestão de aparelhos.
- `pipeline/evaluation/`: contagem de acertos do detector, validada com casos sintéticos.
- `docs/protocols/`: contrato e fixtures compartilhadas.

Dados de campo, imagens de pessoas e placas, credenciais e artefatos de origem ou licença pendente ficam fora do repositório.

## Rodar localmente

Requisitos: [uv](https://docs.astral.sh/uv/) e Docker. Comandos na raiz do repositório.

1. Copie `.env.example` para `.env` e preencha as senhas. Senha com caractere especial precisa ser codificada nas URLs.
2. Suba o banco: `docker compose up -d --wait`
3. Instale as dependências: `uv sync --project api --locked`
4. Rode os testes: `uv run --project api --env-file .env pytest`

A suíte cria e apaga bancos `lupa_test_*` e redefine as senhas dos papéis `lupa_*` do servidor. Use só servidor de teste. Depois dela, repita o `lupa.bootstrap` se for subir a API no mesmo servidor.

Para subir a API, em ordem, dentro de `api/`:

```
uv run --env-file ../.env python -m lupa.bootstrap
uv run --env-file ../.env alembic upgrade head
uv run --env-file ../.env python -m lupa.provision municipio.json
uv run --env-file ../.env uvicorn lupa.main:app
```
